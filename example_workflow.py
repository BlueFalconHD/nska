#!/usr/bin/env python3
"""
Example Workflow: Complete Core Data Analysis Pipeline

This script demonstrates how to use all three nska tools together:
1. nska - Decode .mom files to JSON schema
2. coredata_visualizer - Visualize the Core Data schema
3. coredata_dumper - Dump SQLite database using schema

Example workflow for analyzing iOS/macOS app data stores.
"""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional, Tuple

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.progress import Progress, SpinnerColumn, TextColumn
    from rich.text import Text
    from rich import print as rich_print
except ImportError:
    print("Error: rich library not found. Install with: pip install rich")
    sys.exit(1)


class CoreDataWorkflow:
    """Complete workflow for Core Data analysis."""
    
    def __init__(self, console: Optional[Console] = None):
        self.console = console or Console()
        self.temp_files = []
    
    def cleanup(self):
        """Clean up temporary files."""
        for temp_file in self.temp_files:
            try:
                if temp_file.exists():
                    temp_file.unlink()
            except Exception:
                pass
    
    def run_command(self, cmd: list, description: str) -> Tuple[bool, str]:
        """Run a command and return success status and output."""
        try:
            self.console.print(f"[blue]🔄 {description}...[/blue]")
            result = subprocess.run(
                cmd, 
                capture_output=True, 
                text=True, 
                cwd=Path(__file__).parent
            )
            
            if result.returncode == 0:
                self.console.print(f"[green]✅ {description} completed[/green]")
                return True, result.stdout
            else:
                self.console.print(f"[red]❌ {description} failed[/red]")
                self.console.print(f"[red]Error: {result.stderr}[/red]")
                return False, result.stderr
                
        except Exception as e:
            self.console.print(f"[red]❌ {description} failed: {e}[/red]")
            return False, str(e)
    
    def step1_decode_schema(self, mom_file: Path, output_file: Optional[Path] = None) -> Optional[Path]:
        """
        Step 1: Decode .mom file to JSON schema using nska.
        
        Args:
            mom_file: Path to the .mom or .momd file
            output_file: Optional output file path
            
        Returns:
            Path to the generated JSON schema file
        """
        self.console.print(Panel(
            "[bold blue]Step 1: Decode Core Data Schema[/bold blue]\n"
            f"Input: {mom_file}\n"
            "Tool: nska (main.py)",
            title="🔧 Schema Decoding"
        ))
        
        if not mom_file.exists():
            self.console.print(f"[red]Error: {mom_file} not found[/red]")
            return None
        
        # Determine output file
        if output_file is None:
            output_file = mom_file.parent / f"{mom_file.stem}_schema.json"
        
        # Run nska to decode the schema
        cmd = [
            sys.executable, "main.py",
            str(mom_file),
            "--format", "json",
            "--output", str(output_file)
        ]
        
        success, output = self.run_command(cmd, "Decoding Core Data schema")
        
        if success and output_file.exists():
            # Verify it's valid JSON
            try:
                with open(output_file, 'r') as f:
                    schema_data = json.load(f)
                
                if 'NSEntities' in schema_data:
                    entities = schema_data['NSEntities'].get('NS.keys', [])
                    self.console.print(f"[green]📊 Found {len(entities)} entities: {', '.join(entities[:5])}{'...' if len(entities) > 5 else ''}[/green]")
                    return output_file
                else:
                    self.console.print("[yellow]⚠️ Schema decoded but doesn't appear to be Core Data format[/yellow]")
                    return output_file
                    
            except json.JSONDecodeError as e:
                self.console.print(f"[red]❌ Generated file is not valid JSON: {e}[/red]")
                return None
        else:
            return None
    
    def step2_visualize_schema(self, schema_file: Path, output_file: Optional[Path] = None) -> Optional[Path]:
        """
        Step 2: Visualize the Core Data schema using coredata_visualizer.
        
        Args:
            schema_file: Path to the JSON schema file
            output_file: Optional output file for visualization
            
        Returns:
            Path to the visualization file (if saved)
        """
        self.console.print(Panel(
            "[bold blue]Step 2: Visualize Schema[/bold blue]\n"
            f"Input: {schema_file}\n"
            "Tool: coredata_visualizer.py",
            title="📊 Schema Visualization"
        ))
        
        if not schema_file.exists():
            self.console.print(f"[red]Error: {schema_file} not found[/red]")
            return None
        
        # Show visualization in console first
        cmd = [
            sys.executable, "coredata_visualizer.py",
            str(schema_file),
            "--summary"
        ]
        
        success, output = self.run_command(cmd, "Generating schema visualization")
        
        if success:
            self.console.print("[cyan]📋 Schema Visualization:[/cyan]")
            print(output)  # Print the actual visualization output
        
        # Save to file if requested
        if output_file:
            cmd_save = [
                sys.executable, "coredata_visualizer.py",
                str(schema_file),
                "--summary",
                "--output", str(output_file)
            ]
            
            success_save, _ = self.run_command(cmd_save, f"Saving visualization to {output_file}")
            if success_save:
                return output_file
        
        return None
    
    def step3_find_database(self, search_paths: list) -> Optional[Path]:
        """
        Step 3: Find the SQLite database file.
        
        Args:
            search_paths: List of paths to search for database files
            
        Returns:
            Path to the found database file
        """
        self.console.print(Panel(
            "[bold blue]Step 3: Locate Database[/bold blue]\n"
            "Searching for SQLite database files...",
            title="🗄️ Database Discovery"
        ))
        
        # Common SQLite file extensions
        extensions = ['.sqlite', '.db', '.sqlite3', '.coredata']
        
        found_databases = []
        
        for search_path in search_paths:
            search_path = Path(search_path)
            if not search_path.exists():
                continue
                
            self.console.print(f"[blue]🔍 Searching in: {search_path}[/blue]")
            
            if search_path.is_file() and any(search_path.suffix.lower().endswith(ext) for ext in extensions):
                found_databases.append(search_path)
            elif search_path.is_dir():
                for ext in extensions:
                    for db_file in search_path.rglob(f"*{ext}"):
                        if db_file.is_file():
                            found_databases.append(db_file)
        
        if not found_databases:
            self.console.print("[yellow]⚠️ No SQLite database files found[/yellow]")
            self.console.print("[dim]Tip: Try searching in ~/Library/Application Support/ or app bundle directories[/dim]")
            return None
        
        # Show found databases
        self.console.print(f"[green]📁 Found {len(found_databases)} database file(s):[/green]")
        for i, db in enumerate(found_databases, 1):
            size = db.stat().st_size if db.exists() else 0
            self.console.print(f"  {i}. {db} ({size:,} bytes)")
        
        # Return the first one for now (in a real scenario, you might want to let user choose)
        return found_databases[0] if found_databases else None
    
    def step4_dump_database(self, schema_file: Path, database_file: Path, 
                           output_format: str = "tree", limit: int = 20) -> bool:
        """
        Step 4: Dump database contents using the schema.
        
        Args:
            schema_file: Path to the JSON schema file
            database_file: Path to the SQLite database
            output_format: Output format (tree, table, json)
            limit: Maximum records per entity
            
        Returns:
            Success status
        """
        self.console.print(Panel(
            "[bold blue]Step 4: Dump Database Contents[/bold blue]\n"
            f"Schema: {schema_file}\n"
            f"Database: {database_file}\n"
            f"Format: {output_format}\n"
            f"Limit: {limit} records per entity",
            title="💾 Database Analysis"
        ))
        
        if not schema_file.exists():
            self.console.print(f"[red]Error: Schema file {schema_file} not found[/red]")
            return False
        
        if not database_file.exists():
            self.console.print(f"[red]Error: Database file {database_file} not found[/red]")
            return False
        
        # First show summary
        cmd_summary = [
            sys.executable, "coredata_dumper.py",
            str(schema_file),
            str(database_file),
            "--summary-only"
        ]
        
        success, output = self.run_command(cmd_summary, "Analyzing database structure")
        if success:
            print(output)
        
        # Then dump the data
        cmd_dump = [
            sys.executable, "coredata_dumper.py",
            str(schema_file),
            str(database_file),
            "--format", output_format,
            "--limit", str(limit)
        ]
        
        success, output = self.run_command(cmd_dump, f"Dumping database contents ({output_format} format)")
        
        if success:
            self.console.print("[cyan]🗄️ Database Contents:[/cyan]")
            print(output)
            return True
        else:
            return False
    
    def run_full_workflow(self, mom_file: Path, database_paths: list, 
                         output_dir: Optional[Path] = None,
                         save_outputs: bool = False) -> bool:
        """
        Run the complete workflow.
        
        Args:
            mom_file: Path to .mom/.momd file
            database_paths: Paths to search for database files
            output_dir: Directory to save outputs
            save_outputs: Whether to save intermediate files
            
        Returns:
            Success status
        """
        self.console.print(Panel(
            "[bold green]🚀 Core Data Analysis Workflow[/bold green]\n"
            "Complete pipeline: Schema → Visualization → Database Dump",
            title="🔄 Full Workflow"
        ))
        
        # Prepare output directory
        if save_outputs and output_dir:
            output_dir = Path(output_dir)
            output_dir.mkdir(exist_ok=True)
        
        try:
            # Step 1: Decode schema
            schema_file = None
            if save_outputs and output_dir:
                schema_file = output_dir / f"{mom_file.stem}_schema.json"
            
            schema_file = self.step1_decode_schema(mom_file, schema_file)
            if not schema_file:
                return False
            
            if not save_outputs:
                self.temp_files.append(schema_file)
            
            # Step 2: Visualize schema
            viz_file = None
            if save_outputs and output_dir:
                viz_file = output_dir / f"{mom_file.stem}_visualization.txt"
            
            self.step2_visualize_schema(schema_file, viz_file)
            
            # Step 3: Find database
            database_file = self.step3_find_database(database_paths)
            if not database_file:
                self.console.print("[yellow]⚠️ Skipping database analysis - no database found[/yellow]")
                return True  # Schema analysis was successful
            
            # Step 4: Dump database
            success = self.step4_dump_database(schema_file, database_file)
            
            if success:
                self.console.print(Panel(
                    "[bold green]🎉 Workflow Completed Successfully![/bold green]\n"
                    f"✅ Schema decoded from: {mom_file}\n"
                    f"✅ Schema visualized\n"
                    f"✅ Database analyzed: {database_file}",
                    title="✨ Success"
                ))
            
            return success
            
        except Exception as e:
            self.console.print(f"[red]❌ Workflow failed: {e}[/red]")
            return False


def main():
    """Main CLI interface."""
    parser = argparse.ArgumentParser(
        description="Complete Core Data analysis workflow",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze Shortcuts app (macOS)
  python example_workflow.py /System/Applications/Shortcuts.app/Contents/Resources/Database.momd/Database.mom \\
    --database ~/Library/Application\\ Support/Shortcuts/

  # Analyze with custom paths
  python example_workflow.py MyApp.momd/MyApp.mom --database ./data/ --save-outputs

  # Just schema analysis
  python example_workflow.py MyApp.mom --no-database

  # Save all outputs to directory
  python example_workflow.py MyApp.mom --database ./db/ --output-dir ./analysis/ --save-outputs
        """
    )
    
    parser.add_argument(
        "mom_file",
        type=Path,
        help="Path to .mom or .momd Core Data model file"
    )
    
    parser.add_argument(
        "--database", "-d",
        action="append",
        default=[],
        help="Path(s) to search for SQLite database files (can be used multiple times)"
    )
    
    parser.add_argument(
        "--output-dir", "-o",
        type=Path,
        help="Directory to save analysis outputs"
    )
    
    parser.add_argument(
        "--save-outputs", "-s",
        action="store_true",
        help="Save intermediate files (schema JSON, visualization)"
    )
    
    parser.add_argument(
        "--no-database",
        action="store_true",
        help="Skip database analysis, only do schema work"
    )
    
    parser.add_argument(
        "--format", "-f",
        choices=["tree", "table", "json"],
        default="tree",
        help="Database output format (default: tree)"
    )
    
    parser.add_argument(
        "--limit", "-l",
        type=int,
        default=10,
        help="Maximum records per entity to display (default: 10)"
    )
    
    args = parser.parse_args()
    
    # Initialize workflow
    console = Console()
    workflow = CoreDataWorkflow(console)
    
    # Validate inputs
    if not args.mom_file.exists():
        console.print(f"[red]Error: Model file '{args.mom_file}' not found[/red]")
        sys.exit(1)
    
    if not args.database and not args.no_database:
        # Default database search paths for common apps
        default_paths = [
            "~/Library/Application Support/",
            "./",
            args.mom_file.parent,
        ]
        args.database = [str(Path(p).expanduser()) for p in default_paths]
        console.print(f"[blue]💡 No database paths specified, searching default locations...[/blue]")
    
    database_paths = args.database if not args.no_database else []
    
    try:
        # Run workflow
        success = workflow.run_full_workflow(
            args.mom_file,
            database_paths,
            args.output_dir,
            args.save_outputs
        )
        
        if args.save_outputs and args.output_dir:
            console.print(f"\n[blue]📁 Output files saved to: {args.output_dir}[/blue]")
        
        sys.exit(0 if success else 1)
        
    except KeyboardInterrupt:
        console.print("\n[yellow]⚠️ Workflow interrupted by user[/yellow]")
        sys.exit(130)
    except Exception as e:
        console.print(f"[red]❌ Unexpected error: {e}[/red]")
        sys.exit(1)
    finally:
        workflow.cleanup()


if __name__ == "__main__":
    main()