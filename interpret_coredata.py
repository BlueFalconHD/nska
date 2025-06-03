#!/usr/bin/env python3
"""
Core Data Model Interpretation Tool

This tool analyzes decoded NSKeyedArchiver Core Data model files (.mom)
and provides human-readable summaries of the data model structure.
"""

import json
import sys
from typing import Dict, List, Any, Optional
from pathlib import Path

# Core Data attribute type mappings
ATTRIBUTE_TYPES = {
    100: "Undefined",
    200: "Integer 16",
    300: "Integer 32", 
    400: "Integer 64",
    500: "Decimal",
    600: "Double",
    700: "String",
    800: "Boolean",
    900: "Date",
    1000: "Binary Data"
}

# Common NSAttributeValueClassName mappings
VALUE_CLASS_TYPES = {
    "NSString": "String",
    "NSNumber": "Number", 
    "NSDate": "Date",
    "NSData": "Binary Data",
    "NSURL": "URL"
}

class CoreDataModelInterpreter:
    """Interprets and summarizes Core Data model structures."""
    
    def __init__(self, debug: bool = False):
        self.debug = debug
        self.entities = {}
        self.model_info = {}
        
    def log(self, message: str):
        if self.debug:
            print(f"[DEBUG] {message}")
    
    def analyze_model(self, model_data: Dict) -> Dict:
        """Analyze a decoded Core Data model and extract meaningful information."""
        
        # Extract model metadata
        self.model_info = {
            'compiler_tool_version': model_data.get('CDMCompilerToolVersion'),
            'xcode_version': model_data.get('CDMCompilerXcodeVersion'),
            'has_fetch_templates': model_data.get('NSFetchRequestTemplates') is not None,
            'version_identifiers': model_data.get('NSVersionIdentifiers', {})
        }
        
        # Extract entities
        ns_entities = model_data.get('NSEntities', {})
        if isinstance(ns_entities, dict):
            entity_keys = ns_entities.get('NS.keys', [])
            entity_objects = ns_entities.get('NS.objects', [])
            
            for i, entity_name in enumerate(entity_keys):
                if i < len(entity_objects):
                    entity_data = entity_objects[i]
                    self.entities[entity_name] = self._analyze_entity(entity_name, entity_data)
        
        return {
            'model_info': self.model_info,
            'entities': self.entities
        }
    
    def _analyze_entity(self, entity_name: str, entity_data: Dict) -> Dict:
        """Analyze a single entity definition."""
        
        entity_info = {
            'name': entity_name,
            'class_name': entity_data.get('NSClassNameForEntity'),
            'properties': {},
            'relationships': {},
            'user_info': entity_data.get('NSUserInfo', {}),
            'super_entity': entity_data.get('NSSuperentity'),
            'sub_entities': entity_data.get('NSSubentities', {}),
            'renaming_id': entity_data.get('NSRenamingIdentifier')
        }
        
        # Analyze properties
        properties = entity_data.get('NSProperties', {})
        if isinstance(properties, dict):
            prop_keys = properties.get('NS.keys', [])
            prop_objects = properties.get('NS.objects', [])
            
            for i, prop_name in enumerate(prop_keys):
                if i < len(prop_objects):
                    prop_data = prop_objects[i]
                    entity_info['properties'][prop_name] = self._analyze_property(prop_name, prop_data)
        
        return entity_info
    
    def _analyze_property(self, prop_name: str, prop_data: Dict) -> Dict:
        """Analyze a single property definition."""
        
        # Determine if this is an attribute or relationship
        if 'NSAttributeType' in prop_data:
            return self._analyze_attribute(prop_name, prop_data)
        elif 'NSDestinationEntity' in prop_data:
            return self._analyze_relationship(prop_name, prop_data)
        else:
            return {
                'name': prop_name,
                'type': 'Unknown',
                'raw_data': prop_data
            }
    
    def _analyze_attribute(self, attr_name: str, attr_data: Dict) -> Dict:
        """Analyze an attribute property."""
        
        attr_type = attr_data.get('NSAttributeType', 100)
        value_class = attr_data.get('NSAttributeValueClassName', 'Unknown')
        
        return {
            'name': attr_name,
            'type': 'Attribute',
            'data_type': ATTRIBUTE_TYPES.get(attr_type, f"Unknown({attr_type})"),
            'value_class': VALUE_CLASS_TYPES.get(value_class, value_class),
            'is_optional': attr_data.get('NSIsOptional', False),
            'default_value': attr_data.get('NSDefaultValue'),
            'is_indexed': bool(attr_data.get('NSIsIndexed', False)),
            'allows_external_binary_storage': bool(attr_data.get('NSAllowsExternalBinaryDataStorage', False)),
            'renaming_id': attr_data.get('NSRenamingIdentifier'),
            'flags': attr_data.get('NSFlagsKey', 0),
            'validation_predicates': attr_data.get('NSValidationPredicates', [])
        }
    
    def _analyze_relationship(self, rel_name: str, rel_data: Dict) -> Dict:
        """Analyze a relationship property."""
        
        return {
            'name': rel_name,
            'type': 'Relationship',
            'destination_entity': rel_data.get('NSDestinationEntity'),
            'inverse_relationship': rel_data.get('NSInverseRelationship'),
            'is_to_many': bool(rel_data.get('NSIsToMany', False)),
            'is_optional': rel_data.get('NSIsOptional', False),
            'delete_rule': rel_data.get('NSDeleteRule', 0),
            'max_count': rel_data.get('NSMaxCount'),
            'min_count': rel_data.get('NSMinCount'),
            'renaming_id': rel_data.get('NSRenamingIdentifier')
        }
    
    def print_summary(self, analysis: Dict):
        """Print a human-readable summary of the Core Data model."""
        
        model_info = analysis['model_info']
        entities = analysis['entities']
        
        print("=" * 80)
        print("🗄️  CORE DATA MODEL SUMMARY")
        print("=" * 80)
        
        # Model Information
        print(f"\n📋 Model Information:")
        if model_info.get('xcode_version'):
            version_str = str(model_info['xcode_version'])
            formatted_version = f"{version_str[0:2]}.{version_str[2]}.{version_str[3:]}" if len(version_str) >= 4 else version_str
            print(f"   • Xcode Version: {formatted_version}")
        if model_info.get('compiler_tool_version'):
            print(f"   • Compiler Tool Version: {model_info['compiler_tool_version']}")
        print(f"   • Has Fetch Templates: {'Yes' if model_info.get('has_fetch_templates') else 'No'}")
        print(f"   • Number of Entities: {len(entities)}")
        
        # Entity Details
        for entity_name, entity in entities.items():
            print(f"\n🏗️  Entity: {entity_name}")
            print(f"   Class: {entity['class_name'] or 'NSManagedObject (default)'}")
            
            if entity['properties']:
                print(f"   \n   📊 Attributes ({len(entity['properties'])}):")
                for prop_name, prop in entity['properties'].items():
                    if prop['type'] == 'Attribute':
                        optional_str = " (optional)" if prop['is_optional'] else " (required)"
                        default_str = f" = {prop['default_value']}" if prop['default_value'] is not None else ""
                        print(f"      • {prop_name}: {prop['value_class']}{optional_str}{default_str}")
                        
                        # Add technical details for complex attributes
                        details = []
                        if prop.get('is_indexed'):
                            details.append("indexed")
                        if prop.get('allows_external_binary_storage'):
                            details.append("external storage")
                        if details:
                            print(f"        ({', '.join(details)})")
            
            # Relationships (if any)
            relationships = {k: v for k, v in entity['properties'].items() if v['type'] == 'Relationship'}
            if relationships:
                print(f"   \n   🔗 Relationships ({len(relationships)}):")
                for rel_name, rel in relationships.items():
                    rel_type = "to-many" if rel['is_to_many'] else "to-one"
                    optional_str = " (optional)" if rel['is_optional'] else " (required)"
                    print(f"      • {rel_name} → {rel['destination_entity']} ({rel_type}){optional_str}")
        
        # Business Logic Analysis
        print(f"\n💡 Business Logic Analysis:")
        self._analyze_business_logic(entities)
        
        # Technical Notes
        print(f"\n🔧 Technical Notes:")
        self._print_technical_notes(analysis)
    
    def _analyze_business_logic(self, entities: Dict):
        """Analyze and explain the business purpose of the model."""
        
        for entity_name, entity in entities.items():
            properties = entity['properties']
            
            print(f"\n   {entity_name} Entity Purpose:")
            
            # Look for common patterns
            has_id = any('id' in name.lower() or 'guid' in name.lower() for name in properties.keys())
            has_timestamp = any(prop['value_class'] == 'Date' for prop in properties.values() if prop['type'] == 'Attribute')
            has_size_info = any('size' in name.lower() or 'byte' in name.lower() for name in properties.keys())
            has_checksum = any('checksum' in name.lower() or 'hash' in name.lower() for name in properties.keys())
            has_uri = any('uri' in name.lower() or 'url' in name.lower() for name in properties.keys())
            
            purpose_indicators = []
            
            if has_id:
                purpose_indicators.append("Uniquely identifiable records")
            if has_timestamp:
                purpose_indicators.append("Time-based tracking")
            if has_size_info:
                purpose_indicators.append("Storage/size management")
            if has_checksum:
                purpose_indicators.append("Data integrity verification")
            if has_uri:
                purpose_indicators.append("External resource references")
            
            if 'cache' in entity_name.lower() or 'asset' in entity_name.lower():
                purpose_indicators.append("Content caching system")
            
            if purpose_indicators:
                for indicator in purpose_indicators:
                    print(f"     • {indicator}")
            else:
                print(f"     • General data storage entity")
            
            # Suggest common use cases
            if has_timestamp and has_size_info:
                print(f"     • Likely used for cache eviction policies")
            if has_checksum and has_uri:
                print(f"     • Supports data integrity and cache validation")
    
    def _print_technical_notes(self, analysis: Dict):
        """Print technical implementation notes."""
        
        entities = analysis['entities']
        
        # Check for circular references
        circular_refs = 0
        for entity in entities.values():
            for prop in entity['properties'].values():
                if isinstance(prop.get('raw_data'), dict):
                    raw_str = str(prop['raw_data'])
                    circular_refs += raw_str.count('Circular reference')
        
        if circular_refs > 0:
            print(f"   • {circular_refs} circular references detected (normal for Core Data)")
        
        # Check for indexing
        indexed_attrs = []
        for entity_name, entity in entities.items():
            for prop_name, prop in entity['properties'].items():
                if prop.get('is_indexed'):
                    indexed_attrs.append(f"{entity_name}.{prop_name}")
        
        if indexed_attrs:
            print(f"   • Indexed attributes: {', '.join(indexed_attrs)}")
        else:
            print(f"   • No explicit indexes defined")
        
        # Model complexity
        total_properties = sum(len(entity['properties']) for entity in entities.values())
        print(f"   • Model complexity: {len(entities)} entities, {total_properties} total properties")
    
    def export_summary(self, analysis: Dict, output_file: str):
        """Export summary to a JSON file."""
        
        with open(output_file, 'w') as f:
            json.dump(analysis, f, indent=2, default=str)
        print(f"\n📄 Detailed analysis exported to: {output_file}")


def main():
    """Main CLI interface."""
    
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Interpret Core Data model files from NSKeyedArchiver output",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python interpret_coredata.py model.json
  python interpret_coredata.py --debug model.json
  python interpret_coredata.py --export summary.json model.json
        """
    )
    
    parser.add_argument("input", help="JSON file containing decoded Core Data model")
    parser.add_argument("--debug", action="store_true", help="Enable debug output")
    parser.add_argument("--export", help="Export detailed analysis to JSON file")
    
    args = parser.parse_args()
    
    # Load the model data
    try:
        with open(args.input, 'r') as f:
            model_data = json.load(f)
    except FileNotFoundError:
        print(f"❌ Error: File '{args.input}' not found")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ Error: Invalid JSON in '{args.input}': {e}")
        sys.exit(1)
    
    # Analyze the model
    interpreter = CoreDataModelInterpreter(debug=args.debug)
    analysis = interpreter.analyze_model(model_data)
    
    # Print summary
    interpreter.print_summary(analysis)
    
    # Export if requested
    if args.export:
        interpreter.export_summary(analysis, args.export)
    
    print(f"\n✅ Analysis complete!")


if __name__ == "__main__":
    main()