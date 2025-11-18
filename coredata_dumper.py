#!/usr/bin/env python3
"""
Core Data SQLite Dumper

Dumps SQLite database contents using Core Data schema information from nska JSON output.
Intelligently maps Core Data entities to SQLite tables and resolves relationships.
"""

import argparse
import json
import sqlite3
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple, Union

try:
    from rich.console import Console
    from rich.tree import Tree
    from rich.table import Table
    from rich.text import Text
    from rich import print as rich_print
    from rich.panel import Panel
    from rich.syntax import Syntax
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


class CoreDataSQLiteDumper:
    """Dumps SQLite database contents using Core Data schema information."""
    
    def __init__(self, console: Optional[Console] = None):
        self.console = console or Console()
        self.entities = {}
        self.schema_info = {}
        self.db_connection = None
        self.table_mappings = {}
        
    def load_schema(self, schema_data: Dict) -> bool:
        """Load Core Data schema from JSON data."""
        try:
            # Check if this looks like Core Data model data
            if 'NSEntities' not in schema_data:
                self.console.print("[red]❌ Invalid schema: Missing NSEntities[/red]")
                return False
                
            self.schema_info = {
                'compiler_tool_version': schema_data.get('CDMCompilerToolVersion'),
                'xcode_version': schema_data.get('CDMCompilerXcodeVersion'),
                'has_fetch_templates': schema_data.get('NSFetchRequestTemplates') is not None,
                'version_identifiers': schema_data.get('NSVersionIdentifiers', {})
            }
            
            # Extract entities
            ns_entities = schema_data.get('NSEntities', {})
            if isinstance(ns_entities, dict):
                entity_keys = ns_entities.get('NS.keys', [])
                entity_objects = ns_entities.get('NS.objects', [])
                
                for i, entity_name in enumerate(entity_keys):
                    if i < len(entity_objects):
                        entity_data = entity_objects[i]
                        self.entities[entity_name] = self._parse_entity(entity_name, entity_data)
            
            return True
            
        except Exception as e:
            self.console.print(f"[red]❌ Error parsing schema: {e}[/red]")
            return False
    
    def _parse_entity(self, entity_name: str, entity_data: Dict) -> Dict:
        """Parse a single entity definition."""
        entity = {
            'name': entity_name,
            'class_name': entity_data.get('NSClassNameForEntity', entity_name),
            'attributes': {},
            'relationships': {}
        }
        
        # Parse properties
        properties = entity_data.get('NSProperties', {})
        if isinstance(properties, dict):
            prop_keys = properties.get('NS.keys', [])
            prop_objects = properties.get('NS.objects', [])
            
            for i, prop_name in enumerate(prop_keys):
                if i < len(prop_objects):
                    prop_data = prop_objects[i]
                    
                    if '_NSDestinationEntityName' in prop_data:
                        # This is a relationship
                        entity['relationships'][prop_name] = {
                            'name': prop_name,
                            'destination': prop_data.get('_NSDestinationEntityName'),
                            'inverse': prop_data.get('_NSInverseRelationshipName'),
                            'max_count': prop_data.get('NSMaxCount', 1),
                            'delete_rule': prop_data.get('NSDeleteRule', 0),
                            'optional': prop_data.get('NSIsOptional', True)
                        }
                    else:
                        # This is an attribute
                        entity['attributes'][prop_name] = {
                            'name': prop_name,
                            'type': prop_data.get('NSAttributeType', 100),
                            'type_name': ATTRIBUTE_TYPES.get(prop_data.get('NSAttributeType', 100), 'Unknown'),
                            'value_class': prop_data.get('NSAttributeValueClassName'),
                            'optional': prop_data.get('NSIsOptional', True),
                            'default_value': prop_data.get('NSDefaultValue')
                        }
        
        return entity
    
    def connect_database(self, db_path: Path) -> bool:
        """Connect to the SQLite database."""
        try:
            if not db_path.exists():
                self.console.print(f"[red]❌ Database file not found: {db_path}[/red]")
                return False
            
            self.db_connection = sqlite3.connect(db_path)
            self.db_connection.row_factory = sqlite3.Row  # Enable column access by name
            
            # Discover table mappings
            self._discover_table_mappings()
            
            return True
            
        except Exception as e:
            self.console.print(f"[red]❌ Database connection failed: {e}[/red]")
            return False
    
    def _discover_table_mappings(self):
        """Discover how Core Data entities map to SQLite tables."""
        cursor = self.db_connection.cursor()
        
        # Get all table names
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        
        # Core Data typically uses Z-prefixed table names
        for entity_name in self.entities.keys():
            # Common patterns: ZENTITY, ZENTITY_NAME, etc.
            possible_names = [
                f'Z{entity_name.upper()}',
                f'Z{entity_name}',
                entity_name.upper(),
                entity_name
            ]
            
            for table_name in tables:
                if table_name in possible_names:
                    self.table_mappings[entity_name] = table_name
                    break
            
            # If no exact match, try fuzzy matching
            if entity_name not in self.table_mappings:
                for table_name in tables:
                    if entity_name.lower() in table_name.lower() or table_name.lower() in entity_name.lower():
                        self.table_mappings[entity_name] = table_name
                        break
    
    def get_database_info(self) -> Dict:
        """Get information about the database."""
        if not self.db_connection:
            return {}
        
        cursor = self.db_connection.cursor()
        info = {}
        
        # Get database size
        cursor.execute("PRAGMA page_count")
        page_count = cursor.fetchone()[0]
        cursor.execute("PRAGMA page_size")
        page_size = cursor.fetchone()[0]
        info['size_bytes'] = page_count * page_size
        
        # Get table information
        info['tables'] = {}
        for entity_name, table_name in self.table_mappings.items():
            try:
                cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                count = cursor.fetchone()[0]
                info['tables'][entity_name] = {
                    'table_name': table_name,
                    'record_count': count
                }
            except Exception:
                info['tables'][entity_name] = {
                    'table_name': table_name,
                    'record_count': 0,
                    'error': True
                }
        
        return info
    
    def dump_entity_data(self, entity_name: str, limit: int = 20, show_relationships: bool = True) -> Optional[List[Dict]]:
        """Dump data for a specific entity."""
        if not self.db_connection:
            self.console.print("[red]❌ No database connection[/red]")
            return None
        
        if entity_name not in self.entities:
            self.console.print(f"[red]❌ Entity '{entity_name}' not found in schema[/red]")
            return None
        
        table_name = self.table_mappings.get(entity_name)
        if not table_name:
            self.console.print(f"[red]❌ No table mapping found for entity '{entity_name}'[/red]")
            return None
        
        try:
            cursor = self.db_connection.cursor()
            
            # Get table columns
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = [row[1] for row in cursor.fetchall()]
            
            # Query data
            limit_clause = f"LIMIT {limit}" if limit > 0 else ""
            cursor.execute(f"SELECT * FROM {table_name} {limit_clause}")
            rows = cursor.fetchall()
            
            # Convert to dictionaries and format
            results = []
            entity_def = self.entities[entity_name]
            
            for row in rows:
                record = {}
                row_dict = dict(row)
                
                # Map Core Data columns to attribute names
                for attr_name, attr_def in entity_def['attributes'].items():
                    # Try different column name patterns
                    possible_columns = [
                        f'Z{attr_name.upper()}',
                        f'Z{attr_name}',
                        attr_name.upper(),
                        attr_name
                    ]
                    
                    for col_name in possible_columns:
                        if col_name in row_dict:
                            value = row_dict[col_name]
                            record[attr_name] = self._format_attribute_value(value, attr_def, attr_name)
                            break
                
                # Add Core Data metadata
                if 'Z_PK' in row_dict:
                    record['_pk'] = row_dict['Z_PK']
                if 'Z_ENT' in row_dict:
                    record['_entity_id'] = row_dict['Z_ENT']
                if 'Z_OPT' in row_dict:
                    record['_opt_lock'] = row_dict['Z_OPT']
                
                # Resolve relationships if requested
                if show_relationships:
                    for rel_name, rel_def in entity_def['relationships'].items():
                        rel_value = self._resolve_relationship(row_dict, rel_name, rel_def)
                        if rel_value is not None:
                            record[rel_name] = rel_value
                
                results.append(record)
            
            return results
            
        except Exception as e:
            self.console.print(f"[red]❌ Error dumping entity '{entity_name}': {e}[/red]")
            return None
    
    def _format_attribute_value(self, value: Any, attr_def: Dict, attr_name: str = None) -> Any:
        """Format an attribute value based on its type."""
        if value is None:
            return None
        
        attr_type = attr_def.get('type', 100)
        
        # Handle different Core Data types
        if attr_type == 800:  # Boolean
            return bool(value)
        elif attr_type in [200, 300, 400]:  # Integer types
            return int(value)
        elif attr_type in [500, 600]:  # Decimal/Double
            return float(value)
        elif attr_type == 900:  # Date
            # Core Data stores dates as seconds since 2001-01-01
            if isinstance(value, (int, float)):
                from datetime import datetime, timedelta
                epoch = datetime(2001, 1, 1)
                return (epoch + timedelta(seconds=value)).isoformat()
            return str(value)
        elif attr_type == 1000:  # Binary Data
            if isinstance(value, bytes):
                # Special handling for CloudKit record metadata
                if attr_name == 'cloudKitRecordMetadata':
                    try:
                        import plistlib
                        parsed_data = plistlib.loads(value)
                        if isinstance(parsed_data, dict) and 'recordID' in parsed_data:
                            record_name = parsed_data.get('recordID', {}).get('recordName', 'Unknown')
                            record_type = parsed_data.get('recordType', 'Unknown')
                            return f"📦 CloudKit Record: {record_type} ({record_name})"
                    except Exception:
                        pass
                return f"<Binary data: {len(value)} bytes>"
            return str(value)
        else:  # String and others
            return str(value)
    
    def _resolve_relationship(self, row_dict: Dict, rel_name: str, rel_def: Dict) -> Any:
        """Resolve a relationship reference."""
        # This is a simplified implementation
        # In a full implementation, you'd need to query the related table
        
        # Look for foreign key columns
        possible_fk_columns = [
            f'Z{rel_name.upper()}',
            f'Z{rel_name}',
            f'{rel_name.upper()}_ID',
            f'{rel_name}_id'
        ]
        
        for fk_col in possible_fk_columns:
            if fk_col in row_dict and row_dict[fk_col] is not None:
                return {"_referenced_id": row_dict[fk_col], "_entity": rel_def['destination']}
        
        return None
    
    def create_summary_table(self, db_info: Dict) -> Table:
        """Create a summary table of the database."""
        table = Table(title="📊 Core Data Database Summary")
        table.add_column("Entity", style="cyan")
        table.add_column("Table Name", style="yellow")
        table.add_column("Records", justify="right", style="green")
        table.add_column("Status", style="blue")
        
        total_records = 0
        for entity_name, table_info in db_info.get('tables', {}).items():
            record_count = table_info.get('record_count', 0)
            total_records += record_count
            
            status = "✅ OK" if not table_info.get('error') else "❌ Error"
            
            table.add_row(
                entity_name,
                table_info.get('table_name', 'Unknown'),
                str(record_count),
                status
            )
        
        # Add footer
        size_mb = db_info.get('size_bytes', 0) / (1024 * 1024)
        table.add_section()
        table.add_row(
            f"[bold]Total: {len(db_info.get('tables', {}))} entities[/bold]",
            "",
            f"[bold]{total_records}[/bold]",
            f"[bold]{size_mb:.1f} MB[/bold]"
        )
        
        return table
    
    def create_entity_tree(self, entity_name: str, data: List[Dict], max_records: int = 10) -> Tree:
        """Create a tree view of entity data."""
        tree = Tree(f"[bold blue]📁 {entity_name}[/bold blue] ([green]{len(data)} records[/green])")
        
        for i, record in enumerate(data[:max_records]):
            record_tree = tree.add(f"[yellow]Record {i+1}[/yellow]")
            
            for key, value in record.items():
                if key.startswith('_'):
                    # Metadata
                    record_tree.add(f"[dim]{key}[/dim]: [white]{value}[/white]")
                elif isinstance(value, dict):
                    # Relationship
                    rel_tree = record_tree.add(f"[cyan]{key}[/cyan] (relationship)")
                    for rel_key, rel_value in value.items():
                        rel_tree.add(f"[dim]{rel_key}[/dim]: [white]{rel_value}[/white]")
                else:
                    # Attribute
                    if isinstance(value, str) and len(value) > 50:
                        display_value = value[:47] + "..."
                    else:
                        display_value = value
                    record_tree.add(f"[cyan]{key}[/cyan]: [white]{display_value}[/white]")
        
        if len(data) > max_records:
            tree.add(f"[dim]... and {len(data) - max_records} more records[/dim]")
        
        return tree
    
    def export_to_json(self, entity_name: Optional[str] = None, limit: int = 20) -> Dict:
        """Export data to JSON format."""
        result = {
            'schema_info': self.schema_info,
            'export_info': {
                'timestamp': str(__import__('datetime').datetime.now()),
                'entity_filter': entity_name,
                'record_limit': limit
            },
            'data': {}
        }
        
        entities_to_export = [entity_name] if entity_name else list(self.entities.keys())
        
        for ent_name in entities_to_export:
            data = self.dump_entity_data(ent_name, limit=limit, show_relationships=True)
            if data is not None:
                result['data'][ent_name] = data
        
        return result


def main():
    """Main function with command-line interface."""
    parser = argparse.ArgumentParser(
        description="Dump SQLite database contents using Core Data schema",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s schema.json database.sqlite                    # Dump all entities
  %(prog)s schema.json database.sqlite --entity User      # Dump specific entity
  %(prog)s schema.json database.sqlite --format json      # Export as JSON
  %(prog)s schema.json database.sqlite --summary-only     # Show only summary
  %(prog)s schema.json database.sqlite --limit 50         # Limit records per entity
  %(prog)s schema.json database.sqlite -o dump.json       # Save to file
        """
    )
    
    parser.add_argument(
        "schema",
        type=Path,
        help="Path to the JSON schema file (from nska output)"
    )
    
    parser.add_argument(
        "database",
        type=Path,
        help="Path to the SQLite database file"
    )
    
    parser.add_argument(
        "--entity", "-e",
        help="Dump specific entity only"
    )
    
    parser.add_argument(
        "--format", "-f",
        choices=["tree", "table", "json"],
        default="tree",
        help="Output format (default: tree)"
    )
    
    parser.add_argument(
        "--limit", "-l",
        type=int,
        default=20,
        help="Maximum records per entity (default: 20, 0 = no limit)"
    )
    
    parser.add_argument(
        "--output", "-o",
        type=Path,
        help="Save output to file"
    )
    
    parser.add_argument(
        "--summary-only", "-s",
        action="store_true",
        help="Show only database summary"
    )
    
    parser.add_argument(
        "--no-relationships", "-n",
        action="store_true",
        help="Don't resolve relationships (faster)"
    )
    
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored output"
    )
    
    args = parser.parse_args()
    
    # Initialize console
    console = Console(force_terminal=not args.no_color)
    
    # Validate inputs
    if not args.schema.exists():
        console.print(f"[red]❌ Schema file not found: {args.schema}[/red]")
        sys.exit(1)
    
    if not args.database.exists():
        console.print(f"[red]❌ Database file not found: {args.database}[/red]")
        sys.exit(1)
    
    # Load schema
    try:
        with open(args.schema, 'r') as f:
            schema_data = json.load(f)
    except Exception as e:
        console.print(f"[red]❌ Error reading schema file: {e}[/red]")
        sys.exit(1)
    
    # Initialize dumper
    dumper = CoreDataSQLiteDumper(console)
    
    if not dumper.load_schema(schema_data):
        console.print("[red]❌ Failed to load schema[/red]")
        sys.exit(1)
    
    if not dumper.connect_database(args.database):
        console.print("[red]❌ Failed to connect to database[/red]")
        sys.exit(1)
    
    console.print(f"[green]✅ Connected to database with {len(dumper.entities)} entities[/green]")
    
    # Get database info
    db_info = dumper.get_database_info()
    
    # Show summary if requested or if no specific entity
    if args.summary_only:
        summary_table = dumper.create_summary_table(db_info)
        console.print(summary_table)
        return
    
    # Handle output
    if args.format == "json" or args.output:
        # Export to JSON
        json_data = dumper.export_to_json(
            entity_name=args.entity,
            limit=args.limit
        )
        
        json_str = json.dumps(json_data, indent=2, ensure_ascii=False, default=str)
        
        if args.output:
            try:
                with open(args.output, 'w', encoding='utf-8') as f:
                    f.write(json_str)
                console.print(f"[green]✅ Output saved to: {args.output}[/green]")
            except Exception as e:
                console.print(f"[red]❌ Error saving output: {e}[/red]")
                sys.exit(1)
        else:
            # Display JSON
            if args.no_color:
                print(json_str)
            else:
                syntax = Syntax(json_str, "json", theme="monokai", line_numbers=True)
                console.print(syntax)
    
    else:
        # Show summary first
        summary_table = dumper.create_summary_table(db_info)
        console.print(summary_table)
        console.print()
        
        # Dump entity data
        entities_to_dump = [args.entity] if args.entity else list(dumper.entities.keys())
        
        for entity_name in entities_to_dump:
            console.print(f"[bold blue]📋 Dumping {entity_name}...[/bold blue]")
            
            data = dumper.dump_entity_data(
                entity_name,
                limit=args.limit,
                show_relationships=not args.no_relationships
            )
            
            if data:
                if args.format == "table":
                    # Create table format (simplified)
                    table = Table(title=f"🗂️ {entity_name}")
                    if data:
                        # Add columns from first record
                        for key in data[0].keys():
                            table.add_column(key, overflow="fold")
                        
                        # Add rows
                        for record in data[:10]:  # Limit for display
                            row = [str(record.get(key, "")) for key in data[0].keys()]
                            table.add_row(*row)
                    
                    console.print(table)
                else:
                    # Tree format
                    tree = dumper.create_entity_tree(entity_name, data, max_records=10)
                    console.print(tree)
            else:
                console.print(f"[yellow]⚠️ No data found for {entity_name}[/yellow]")
            
            console.print()


if __name__ == "__main__":
    main()