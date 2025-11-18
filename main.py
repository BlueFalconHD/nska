#!/usr/bin/env python3
"""
NSKeyedArchiver decoder with colored output.
Decodes plist files and displays them with syntax highlighting.
"""

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import nskeyedunarchiver
except ImportError:
    print("Error: Local NSKeyedUnArchiver module not found. Falling back to investorzilla.")
    try:
        import investorzilla as nskeyedunarchiver
    except ImportError:
        print("Error: NSKeyedUnArchiver library not found. Install with: pip install NSKeyedUnArchiver")
        sys.exit(1)

try:
    from rich.console import Console
    from rich.syntax import Syntax
    from rich.tree import Tree
    from rich.text import Text
    from rich import print as rich_print
except ImportError:
    print("Error: rich library not found. Install with: pip install rich")
    sys.exit(1)

import json
import plistlib
import os
import tempfile
import uuid


def create_tree_from_dict(data: Any, name: str = "Root") -> Tree:
    """Create a rich Tree representation of nested data structures."""
    tree = Tree(f"[bold blue]{name}[/bold blue]")

    def add_to_tree(node: Tree, obj: Any, key: str = ""):
        if isinstance(obj, dict):
            dict_node = node.add(f"[bold yellow]{key}[/bold yellow] (dict)")
            for k, v in obj.items():
                add_to_tree(dict_node, v, str(k))
        elif isinstance(obj, list):
            list_node = node.add(f"[bold green]{key}[/bold green] (list, {len(obj)} items)")
            for i, item in enumerate(obj):
                add_to_tree(list_node, item, f"[{i}]")
        elif isinstance(obj, str):
            if len(obj) > 100:
                preview = obj[:97] + "..."
                node.add(f"[cyan]{key}[/cyan]: [white]\"{preview}\"[/white]")
            else:
                node.add(f"[cyan]{key}[/cyan]: [white]\"{obj}\"[/white]")
        elif isinstance(obj, (int, float)):
            node.add(f"[cyan]{key}[/cyan]: [magenta]{obj}[/magenta]")
        elif isinstance(obj, bool):
            node.add(f"[cyan]{key}[/cyan]: [red]{obj}[/red]")
        elif obj is None:
            node.add(f"[cyan]{key}[/cyan]: [dim]None[/dim]")
        else:
            node.add(f"[cyan]{key}[/cyan]: [white]{repr(obj)}[/white]")

    if isinstance(data, dict):
        for key, value in data.items():
            add_to_tree(tree, value, str(key))
    else:
        add_to_tree(tree, data)

    return tree


def _save_bytes_to_temp(data: bytes) -> str:
    """Save raw bytes to a temporary .bin file and return the path."""
    temp_dir = tempfile.gettempdir()
    file_path = os.path.join(temp_dir, f"{uuid.uuid4().hex}.bin")
    with open(file_path, "wb") as f:
        f.write(data)
    return file_path


def _save_text_to_temp(text: str) -> str:
    """Save text to a temporary .txt file and return the path."""
    temp_dir = tempfile.gettempdir()
    file_path = os.path.join(temp_dir, f"{uuid.uuid4().hex}.txt")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)
    return file_path


def _sanitize_for_output(
    obj: Any,
    *,
    dump_nonascii_strings: bool,
    path: str = "root",
    saved: Optional[List[Dict[str, Any]]] = None
) -> Tuple[Any, List[Dict[str, Any]]]:
    """
    Recursively transform the object for output:
    - Save bytes to temp files and replace with placeholder strings
    - Optionally save non-ASCII strings to temp files and replace with placeholders
    Returns (sanitized_obj, saved_items_list)
    """
    if saved is None:
        saved = []

    # Bytes → save to file
    if isinstance(obj, (bytes, bytearray)):
        data_bytes = bytes(obj)
        file_path = _save_bytes_to_temp(data_bytes)
        saved.append({
            "kind": "bytes",
            "path": file_path,
            "size": len(data_bytes),
            "key_path": path,
        })
        return f"(Data of size {len(data_bytes)} bytes saved to {file_path})", saved

    # String → optionally save if contains non-ASCII
    if isinstance(obj, str):
        if dump_nonascii_strings and not obj.isascii():
            file_path = _save_text_to_temp(obj)
            saved.append({
                "kind": "text",
                "path": file_path,
                "size": len(obj),
                "key_path": path,
            })
            return f"(Text (non-ASCII) length {len(obj)} saved to {file_path})", saved
        return obj, saved

    # Dict → recurse
    if isinstance(obj, dict):
        result: dict[Any, Any] = {}
        for k, v in obj.items():
            key_str = str(k)
            new_v, saved = _sanitize_for_output(
                v,
                dump_nonascii_strings=dump_nonascii_strings,
                path=f"{path}.{key_str}",
                saved=saved,
            )
            result[k] = new_v
        return result, saved

    # List/Tuple → recurse
    if isinstance(obj, (list, tuple)):
        new_list = []
        for idx, item in enumerate(obj):
            new_item, saved = _sanitize_for_output(
                item,
                dump_nonascii_strings=dump_nonascii_strings,
                path=f"{path}[{idx}]",
                saved=saved,
            )
            new_list.append(new_item)
        # Preserve tuple type
        if isinstance(obj, tuple):
            return tuple(new_list), saved
        return new_list, saved

    # Other primitives unchanged
    return obj, saved


def decode_plist(file_path: Path, debug: bool = False, max_depth: int = 2000) -> Dict[str, Any]:
    """Decode a plist file using NSKeyedUnArchiver or standard plist format."""
    try:
        with open(file_path, 'rb') as f:
            data = f.read()

        # First try NSKeyedArchiver format
        try:
            if hasattr(nskeyedunarchiver, 'NSKeyedUnarchiver'):
                # Using improved local implementation
                unarchiver = nskeyedunarchiver.NSKeyedUnarchiver(max_depth=max_depth, debug=debug)
                result = unarchiver.unarchive(data)
                if debug:
                    rich_print(f"[green]Success:[/green] Decoded using improved NSKeyedUnarchiver")
            else:
                # Using fallback investorzilla implementation
                result = nskeyedunarchiver.unserializeNSKeyedArchiver(data)
                if debug:
                    rich_print(f"[yellow]Warning:[/yellow] Using fallback investorzilla implementation")
            return result
        except Exception as keyed_error:
            # Enhanced error handling for different error types
            if isinstance(keyed_error, RecursionError):
                rich_print(f"[bold red]Error:[/bold red] Maximum recursion depth exceeded while decoding NSKeyedArchiver.")
                if debug:
                    import traceback
                    traceback.print_exc()
            elif hasattr(nskeyedunarchiver, 'RecursionLimitError') and isinstance(keyed_error, nskeyedunarchiver.RecursionLimitError):
                rich_print(f"[bold red]Error:[/bold red] Recursion limit exceeded: {keyed_error}")
            elif hasattr(nskeyedunarchiver, 'CircularReferenceError') and isinstance(keyed_error, nskeyedunarchiver.CircularReferenceError):
                rich_print(f"[bold red]Error:[/bold red] Circular reference detected: {keyed_error}")
            else:
                rich_print(f"[bold red]Error:[/bold red] NSKeyedArchiver decoding failed: {keyed_error}")
                if debug:
                    import traceback
                    traceback.print_exc()

            # If NSKeyedArchiver fails, try standard plist format
            try:
                with open(file_path, 'rb') as f:
                    result = plistlib.load(f)
                rich_print(f"[yellow]Note:[/yellow] Decoded as standard plist (not NSKeyedArchiver format)")
                return result
            except Exception as plist_error:
                # Both formats failed
                rich_print(f"[bold red]Error:[/bold red] Could not decode as NSKeyedArchiver: {keyed_error}")
                rich_print(f"[bold red]Error:[/bold red] Could not decode as standard plist: {plist_error}")
                rich_print(f"[dim]File may be corrupted or in an unsupported format[/dim]")
                sys.exit(1)

    except FileNotFoundError:
        rich_print(f"[bold red]Error:[/bold red] File '{file_path}' not found.")
        sys.exit(1)
    except Exception as e:
        rich_print(f"[bold red]Unexpected error reading file:[/bold red] {e}")
        sys.exit(1)


def main():
    """Main function with argument parsing and execution."""
    parser = argparse.ArgumentParser(
        description="Decode NSKeyedArchiver plist files with colored output",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s file.plist                    # Decode and display as tree
  %(prog)s file.plist --format json      # Output as JSON
  %(prog)s file.plist --format tree      # Output as tree (default)
  %(prog)s file.plist --no-color         # Disable colored output
  %(prog)s file.plist --debug            # Enable debug output
  %(prog)s file.plist --max-depth 3000   # Set custom recursion limit
  %(prog)s file.plist -o output.json     # Save JSON to file and display tree
  %(prog)s file.plist --output data.json --format json  # Save and display JSON
        """
    )

    parser.add_argument(
        "file",
        type=Path,
        help="Path to the plist file to decode"
    )

    parser.add_argument(
        "--format", "-f",
        choices=["tree", "json"],
        default="tree",
        help="Output format (default: tree)"
    )

    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored output"
    )

    parser.add_argument(
        "--indent",
        type=int,
        default=2,
        help="JSON indentation level (default: 2)"
    )
    
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug output and verbose error messages"
    )
    
    parser.add_argument(
        "--max-depth",
        type=int,
        default=2000,
        help="Maximum recursion depth for NSKeyedArchiver (default: 2000)"
    )
    
    parser.add_argument(
        "--output", "-o",
        type=Path,
        help="Save JSON output to specified file (always saves as JSON regardless of --format)"
    )
    parser.add_argument(
        "--dump-nonascii-strings",
        action="store_true",
        help="Save strings containing non-ASCII characters to temp files and replace with placeholders"
    )

    args = parser.parse_args()

    # Initialize console
    console = Console(force_terminal=not args.no_color)

    if not args.file.exists():
        console.print(f"[bold red]Error:[/bold red] File '{args.file}' does not exist.")
        sys.exit(1)

    if not args.file.is_file():
        console.print(f"[bold red]Error:[/bold red] '{args.file}' is not a file.")
        sys.exit(1)

    # Decode the plist file
    console.print(f"[dim]Decoding:[/dim] {args.file}")
    console.print()

    try:
        result = decode_plist(args.file, debug=args.debug, max_depth=args.max_depth)

        # Sanitize output: dump bytes (and optionally non-ASCII strings) to temp files
        sanitized_result, saved_items = _sanitize_for_output(
            result,
            dump_nonascii_strings=args.dump_nonascii_strings
        )

        # Save to output file if specified
        if args.output:
            json_str = json.dumps(sanitized_result, indent=args.indent, ensure_ascii=False, default=str)
            try:
                with open(args.output, 'w', encoding='utf-8') as f:
                    f.write(json_str)
                console.print(f"[green]✅ JSON output saved to:[/green] {args.output}")
                return  # Exit after saving when output file is specified
            except Exception as e:
                console.print(f"[bold red]Error writing to file:[/bold red] {e}")
                sys.exit(1)

        # Display output in requested format (only when no output file specified)
        if args.format == "json":
            # Output as JSON with syntax highlighting
            json_str = json.dumps(sanitized_result, indent=args.indent, ensure_ascii=False, default=str)
            if args.no_color:
                print(json_str)
            else:
                syntax = Syntax(json_str, "json", theme="monokai", line_numbers=True)
                console.print(syntax)
        else:
            # Output as tree structure
            if args.no_color:
                # Fallback to simple print for no-color mode
                import pprint
                pprint.pprint(sanitized_result)
            else:
                tree = create_tree_from_dict(sanitized_result, f"📄 {args.file.name}")
                console.print(tree)

        # Log saved file outputs, if any
        if saved_items:
            console.print()
            console.print(f"[cyan]Saved {len(saved_items)} item(s) to temporary files:[/cyan]")
            for item in saved_items:
                kind = item.get("kind", "data")
                key_path = item.get("key_path", "root")
                size = item.get("size", "?")
                file_path = item.get("path", "")
                units = "bytes" if kind == "bytes" else "chars"
                console.print(f" - {kind} at {key_path} -> {file_path} ({size} {units})")

    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        sys.exit(130)
    except Exception as e:
        console.print(f"[bold red]Unexpected error:[/bold red] {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
