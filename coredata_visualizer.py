#!/usr/bin/env python3
"""
Core Data Model Visualizer

A beautiful tree-based visualizer for Core Data models decoded from NSKeyedArchiver.
Takes JSON output from nska and creates a friendly, colorful tree representation.
"""

import json
import sys
import argparse
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple

try:
    from rich.console import Console
    from rich.tree import Tree
    from rich.text import Text
    from rich import print as rich_print
    from rich.panel import Panel
    from rich.columns import Columns
except ImportError:
    print("Error: rich library not found. Install with: pip install rich")
    sys.exit(1)


# Core Data attribute type mappings
ATTRIBUTE_TYPES = {
    100: "Undefined",
    200: "Integer16", 
    300: "Integer32",
    400: "Integer64",
    500: "Decimal",
    600: "Double",
    700: "String",
    800: "Boolean",
    900: "Date",
    1000: "Binary Data"
}

# Delete rule mappings
DELETE_RULES = {
    0: "No Action",
    1: "Nullify", 
    2: "Cascade",
    3: "Deny"
}

# Common NSAttributeValueClassName mappings  
VALUE_CLASS_TYPES = {
    "NSString": "String",
    "NSNumber": "Number",
    "NSDate": "Date", 
    "NSData": "Binary Data",
    "NSURL": "URL",
    "NSUUID": "UUID"
}


class CoreDataVisualizer:
    """Creates beautiful tree visualizations of Core Data models."""
    
    def __init__(self, console: Optional[Console] = None):
        self.console = console or Console()
        self.entities = {}
        self.model_info = {}
        
    def load_from_json(self, json_data: Dict) -> bool:
        """Load Core Data model from JSON data."""
        try:
            # Check if this looks like Core Data model data
            if 'NSEntities' not in json_data:
                return False
                
            self.model_info = {
                'compiler_tool_version': json_data.get('CDMCompilerToolVersion'),
                'xcode_version': json_data.get('CDMCompilerXcodeVersion'),
                'has_fetch_templates': json_data.get('NSFetchRequestTemplates') is not None,
                'version_identifiers': json_data.get('NSVersionIdentifiers', {})
            }
            
            # Extract entities
            ns_entities = json_data.get('NSEntities', {})
            if isinstance(ns_entities, dict):
                entity_keys = ns_entities.get('NS.keys', [])
                entity_objects = ns_entities.get('NS.objects', [])
                
                for i, entity_name in enumerate(entity_keys):
                    if i < len(entity_objects):
                        entity_data = entity_objects[i]
                        self.entities[entity_name] = self._parse_entity(entity_name, entity_data)
            
            return True
            
        except Exception as e:
            self.console.print(f"[red]Error parsing JSON data: {e}[/red]")
            return False
    
    def _parse_entity(self, entity_name: str, entity_data: Dict) -> Dict:
        """Parse a single entity definition."""
        entity_info = {
            'name': entity_name,
            'class_name': entity_data.get('NSClassNameForEntity'),
            'attributes': {},
            'relationships': {},
            'user_info': entity_data.get('NSUserInfo', {}),
            'super_entity': entity_data.get('NSSuperentity'),
            'sub_entities': entity_data.get('NSSubentities', {}),
            'renaming_id': entity_data.get('NSRenamingIdentifier')
        }
        
        # Parse properties (attributes and relationships)
        properties = entity_data.get('NSProperties', {})
        if isinstance(properties, dict):
            prop_keys = properties.get('NS.keys', [])
            prop_objects = properties.get('NS.objects', [])
            
            for i, prop_name in enumerate(prop_keys):
                if i < len(prop_objects):
                    prop_data = prop_objects[i]
                    parsed_prop = self._parse_property(prop_name, prop_data)
                    
                    if parsed_prop['type'] == 'attribute':
                        entity_info['attributes'][prop_name] = parsed_prop
                    elif parsed_prop['type'] == 'relationship':
                        entity_info['relationships'][prop_name] = parsed_prop
        
        return entity_info
    
    def _parse_property(self, prop_name: str, prop_data: Dict) -> Dict:
        """Parse a property (attribute or relationship)."""
        # Check if it's an attribute
        if 'NSAttributeType' in prop_data:
            return self._parse_attribute(prop_name, prop_data)
        # Check if it's a relationship
        elif 'NSDestinationEntity' in prop_data or '_NSDestinationEntityName' in prop_data:
            return self._parse_relationship(prop_name, prop_data)
        else:
            return {
                'type': 'unknown',
                'name': prop_name,
                'raw_data': prop_data
            }
    
    def _parse_attribute(self, attr_name: str, attr_data: Dict) -> Dict:
        """Parse an attribute property."""
        attr_type = attr_data.get('NSAttributeType', 100)
        value_class = attr_data.get('NSAttributeValueClassName', 'Unknown')
        
        return {
            'type': 'attribute',
            'name': attr_name,
            'data_type': ATTRIBUTE_TYPES.get(attr_type, f"Unknown({attr_type})"),
            'value_class': VALUE_CLASS_TYPES.get(value_class, value_class),
            'is_optional': attr_data.get('NSIsOptional', False),
            'default_value': attr_data.get('NSDefaultValue'),
            'is_indexed': bool(attr_data.get('NSIsIndexed', False)),
            'allows_external_storage': bool(attr_data.get('NSAllowsExternalBinaryDataStorage', False)),
            'renaming_id': attr_data.get('NSRenamingIdentifier'),
            'flags': attr_data.get('NSFlagsKey', 0)
        }
    
    def _parse_relationship(self, rel_name: str, rel_data: Dict) -> Dict:
        """Parse a relationship property."""
        # Extract destination entity name
        dest_entity_name = rel_data.get('_NSDestinationEntityName')
        if not dest_entity_name:
            dest_entity = rel_data.get('NSDestinationEntity', {})
            if isinstance(dest_entity, dict):
                dest_entity_name = dest_entity.get('NSEntityName')
            elif isinstance(dest_entity, str) and 'Circular reference' in dest_entity:
                dest_entity_name = "CircularReference"
        
        # Determine cardinality
        max_count = rel_data.get('NSMaxCount', 1)
        is_to_many = max_count == 0 or max_count > 1  # 0 means unlimited
        
        # Get inverse relationship info
        inverse_rel = rel_data.get('NSInverseRelationship', {})
        inverse_name = rel_data.get('_NSInverseRelationshipName')
        
        return {
            'type': 'relationship',
            'name': rel_name,
            'destination_entity': dest_entity_name,
            'is_to_many': is_to_many,
            'is_optional': rel_data.get('NSIsOptional', False),
            'delete_rule': rel_data.get('NSDeleteRule', 0),
            'max_count': max_count,
            'min_count': rel_data.get('NSMinCount', 0),
            'inverse_relationship': inverse_name,
            'inverse_data': inverse_rel,
            'renaming_id': rel_data.get('NSRenamingIdentifier')
        }
    
    def _format_attribute_type(self, attr: Dict) -> str:
        """Format attribute type with optional/required and default value."""
        type_str = attr['value_class']
        
        if attr['is_optional']:
            type_str = f"Optional<{type_str}>"
        else:
            type_str = f"Required<{type_str}>"
            
        if attr['default_value'] is not None:
            type_str += f" = {attr['default_value']}"
            
        return type_str
    
    def _format_relationship(self, rel: Dict) -> Tuple[str, str]:
        """Format relationship description and return (short, detailed) versions."""
        dest = rel['destination_entity'] or "Unknown"
        cardinality = "to-many" if rel['is_to_many'] else "to-one"
        optional_str = "optional" if rel['is_optional'] else "required"
        
        # Short format for tree display
        short = f"→ {dest} ({cardinality}, {optional_str})"
        
        # Detailed format with delete rule and inverse
        delete_rule = DELETE_RULES.get(rel['delete_rule'], f"Rule {rel['delete_rule']}")
        detailed = f"→ {dest}\n"
        detailed += f"   Type: {cardinality} ({optional_str})\n"
        detailed += f"   Delete Rule: {delete_rule}"
        
        if rel['inverse_relationship']:
            detailed += f"\n   Inverse: {rel['inverse_relationship']}"
            
        if rel['min_count'] > 0 or (rel['max_count'] > 0 and not rel['is_to_many']):
            detailed += f"\n   Count: {rel['min_count']}-{rel['max_count'] if rel['max_count'] > 0 else '∞'}"
            
        return short, detailed
    
    def create_model_tree(self, filename: str = "Core Data Model") -> Tree:
        """Create a rich Tree representation of the Core Data model."""
        # Root tree
        root = Tree(f"[bold blue]📄 {filename}[/bold blue]")
        
        # Add model info if available
        if self.model_info.get('xcode_version') or self.model_info.get('compiler_tool_version'):
            info_node = root.add("[dim]ℹ️ Model Info[/dim]")
            
            if self.model_info.get('xcode_version'):
                version_str = str(self.model_info['xcode_version'])
                if len(version_str) >= 4:
                    formatted_version = f"{version_str[0:2]}.{version_str[2]}.{version_str[3:]}"
                else:
                    formatted_version = version_str
                info_node.add(f"[dim]Xcode: {formatted_version}[/dim]")
                
            if self.model_info.get('compiler_tool_version'):
                info_node.add(f"[dim]Compiler: {self.model_info['compiler_tool_version']}[/dim]")
        
        # Add entities
        for entity_name, entity_data in self.entities.items():
            entity_node = root.add(f"[bold yellow]🏭 {entity_name}[/bold yellow]")
            
            # Add class info if different from entity name
            if entity_data['class_name'] and entity_data['class_name'] != entity_name:
                entity_node.add(f"[dim]Class: {entity_data['class_name']}[/dim]")
            
            # Add attributes section
            if entity_data['attributes']:
                attr_node = entity_node.add(f"[bold green]📊 Attributes ({len(entity_data['attributes'])})[/bold green]")
                
                for attr_name, attr_data in entity_data['attributes'].items():
                    type_str = self._format_attribute_type(attr_data)
                    attr_color = "cyan" if not attr_data['is_optional'] else "bright_cyan"
                    attr_node.add(f"[{attr_color}]{attr_name}[/{attr_color}]: [white]{type_str}[/white]")
            
            # Add relationships section  
            if entity_data['relationships']:
                rel_node = entity_node.add(f"[bold magenta]🔗 Relationships ({len(entity_data['relationships'])})[/bold magenta]")
                
                for rel_name, rel_data in entity_data['relationships'].items():
                    short_desc, detailed_desc = self._format_relationship(rel_data)
                    rel_color = "magenta" if not rel_data['is_optional'] else "bright_magenta"
                    
                    # Use short description for tree, but could add detailed as tooltip/expandable
                    rel_item = rel_node.add(f"[{rel_color}]{rel_name}[/{rel_color}]: [white]{short_desc}[/white]")
                    
                    # Add additional details for complex relationships
                    if rel_data['delete_rule'] != 1:  # Not just "Nullify"
                        delete_rule = DELETE_RULES.get(rel_data['delete_rule'], f"Rule {rel_data['delete_rule']}")
                        rel_item.add(f"[dim]Delete: {delete_rule}[/dim]")
                        
                    if rel_data['inverse_relationship']:
                        rel_item.add(f"[dim]↔ {rel_data['inverse_relationship']}[/dim]")
            
            # Show if entity has no properties
            if not entity_data['attributes'] and not entity_data['relationships']:
                entity_node.add("[dim]No properties defined[/dim]")
        
        return root
    
    def create_summary_panel(self) -> Panel:
        """Create a summary panel with model statistics."""
        total_entities = len(self.entities)
        total_attributes = sum(len(entity['attributes']) for entity in self.entities.values())
        total_relationships = sum(len(entity['relationships']) for entity in self.entities.values())
        
        # Count relationship types
        to_one_rels = 0
        to_many_rels = 0
        optional_rels = 0
        required_rels = 0
        
        for entity in self.entities.values():
            for rel in entity['relationships'].values():
                if rel['is_to_many']:
                    to_many_rels += 1
                else:
                    to_one_rels += 1
                    
                if rel['is_optional']:
                    optional_rels += 1
                else:
                    required_rels += 1
        
        summary_text = f"""[bold]Entities:[/bold] {total_entities}
[bold]Attributes:[/bold] {total_attributes}
[bold]Relationships:[/bold] {total_relationships}
  • To-One: {to_one_rels}
  • To-Many: {to_many_rels}
  • Optional: {optional_rels}
  • Required: {required_rels}"""
        
        return Panel(summary_text, title="[bold blue]📊 Model Summary[/bold blue]", border_style="blue")


def main():
    """Main CLI interface."""
    parser = argparse.ArgumentParser(
        description="Visualize Core Data models with beautiful tree output",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process nska output directly
  nska model.mom --format json | python coredata_visualizer.py
  
  # Process saved JSON file
  python coredata_visualizer.py model.json
  
  # Save output to file
  python coredata_visualizer.py model.json --output visualization.txt
  
  # Show summary panel
  python coredata_visualizer.py model.json --summary
        """
    )
    
    parser.add_argument(
        "input",
        nargs="?",
        help="JSON file containing Core Data model (use '-' or omit for stdin)"
    )
    
    parser.add_argument(
        "--output", "-o",
        type=Path,
        help="Save output to specified file"
    )
    
    parser.add_argument(
        "--summary", "-s",
        action="store_true",
        help="Show model summary panel"
    )
    
    parser.add_argument(
        "--no-color",
        action="store_true", 
        help="Disable colored output"
    )
    
    args = parser.parse_args()
    
    # Initialize console
    console = Console(force_terminal=not args.no_color, file=sys.stdout)
    
    # Load input data
    try:
        if not args.input or args.input == "-":
            # Read from stdin
            json_data = json.load(sys.stdin)
            filename = "stdin"
        else:
            # Read from file
            input_path = Path(args.input)
            if not input_path.exists():
                console.print(f"[red]Error: File '{input_path}' not found[/red]")
                sys.exit(1)
                
            with open(input_path, 'r') as f:
                json_data = json.load(f)
            filename = input_path.stem
            
    except json.JSONDecodeError as e:
        console.print(f"[red]Error: Invalid JSON - {e}[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]Error reading input: {e}[/red]")
        sys.exit(1)
    
    # Create visualizer and load data
    visualizer = CoreDataVisualizer(console)
    
    if not visualizer.load_from_json(json_data):
        console.print("[red]Error: Input does not appear to be a Core Data model[/red]")
        console.print("[dim]Expected NSEntities key in JSON data[/dim]")
        sys.exit(1)
    
    # Generate output
    if args.output:
        # Redirect console to file for output
        with open(args.output, 'w') as f:
            file_console = Console(file=f, force_terminal=False)
            visualizer.console = file_console
            
            if args.summary:
                file_console.print(visualizer.create_summary_panel())
                file_console.print()
            
            tree = visualizer.create_model_tree(filename)
            file_console.print(tree)
            
        console.print(f"[green]✅ Visualization saved to: {args.output}[/green]")
    else:
        # Print to stdout
        if args.summary:
            console.print(visualizer.create_summary_panel())
            console.print()
            
        tree = visualizer.create_model_tree(filename)
        console.print(tree)


if __name__ == "__main__":
    main()