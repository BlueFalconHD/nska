#!/usr/bin/env python3
"""
Test script for Core Data SQLite Dumper

This script demonstrates the functionality of the coredata_dumper tool
and can be used to test various scenarios and edge cases.
"""

import json
import sqlite3
import tempfile
import sys
from pathlib import Path
from typing import Dict, Any
from datetime import datetime

# Import the dumper
try:
    from coredata_dumper import CoreDataSQLiteDumper
    from rich.console import Console
    from rich import print as rich_print
except ImportError as e:
    print(f"Error importing modules: {e}")
    print("Make sure coredata_dumper.py and rich are available")
    sys.exit(1)


class CoreDataDumperTester:
    """Test class for the Core Data SQLite dumper."""
    
    def __init__(self):
        self.console = Console()
        self.temp_files = []
    
    def cleanup(self):
        """Clean up temporary files."""
        for temp_file in self.temp_files:
            try:
                temp_file.unlink()
            except Exception:
                pass
    
    def create_test_schema(self) -> Dict:
        """Create a test Core Data schema."""
        return {
            "CDMCompilerToolVersion": 23744.0,
            "CDMCompilerXcodeVersion": 160300,
            "NSEntities": {
                "NS.keys": [
                    "User",
                    "Post", 
                    "Comment",
                    "Tag"
                ],
                "NS.objects": [
                    {
                        "NSEntityName": "User",
                        "NSClassNameForEntity": "User",
                        "NSProperties": {
                            "NS.keys": [
                                "name",
                                "email", 
                                "createdAt",
                                "isActive",
                                "cloudKitRecordMetadata",
                                "posts"
                            ],
                            "NS.objects": [
                                {
                                    "NSAttributeType": 700,
                                    "NSAttributeValueClassName": "NSString",
                                    "NSPropertyName": "name",
                                    "NSIsOptional": False
                                },
                                {
                                    "NSAttributeType": 700,
                                    "NSAttributeValueClassName": "NSString", 
                                    "NSPropertyName": "email",
                                    "NSIsOptional": True
                                },
                                {
                                    "NSAttributeType": 900,
                                    "NSAttributeValueClassName": "NSDate",
                                    "NSPropertyName": "createdAt",
                                    "NSIsOptional": False
                                },
                                {
                                    "NSAttributeType": 800,
                                    "NSAttributeValueClassName": "NSNumber",
                                    "NSPropertyName": "isActive",
                                    "NSIsOptional": False,
                                    "NSDefaultValue": True
                                },
                                {
                                    "NSAttributeType": 1000,
                                    "NSAttributeValueClassName": "NSData",
                                    "NSPropertyName": "cloudKitRecordMetadata",
                                    "NSIsOptional": True
                                },
                                {
                                    "_NSDestinationEntityName": "Post",
                                    "NSPropertyName": "posts",
                                    "NSMaxCount": 0,
                                    "NSIsOptional": True,
                                    "NSDeleteRule": 2,
                                    "_NSInverseRelationshipName": "author"
                                }
                            ]
                        }
                    },
                    {
                        "NSEntityName": "Post",
                        "NSClassNameForEntity": "Post",
                        "NSProperties": {
                            "NS.keys": [
                                "title",
                                "content",
                                "publishedAt",
                                "viewCount",
                                "author",
                                "comments",
                                "tags"
                            ],
                            "NS.objects": [
                                {
                                    "NSAttributeType": 700,
                                    "NSAttributeValueClassName": "NSString",
                                    "NSPropertyName": "title",
                                    "NSIsOptional": False
                                },
                                {
                                    "NSAttributeType": 700,
                                    "NSAttributeValueClassName": "NSString",
                                    "NSPropertyName": "content", 
                                    "NSIsOptional": True
                                },
                                {
                                    "NSAttributeType": 900,
                                    "NSAttributeValueClassName": "NSDate",
                                    "NSPropertyName": "publishedAt",
                                    "NSIsOptional": True
                                },
                                {
                                    "NSAttributeType": 300,
                                    "NSAttributeValueClassName": "NSNumber",
                                    "NSPropertyName": "viewCount",
                                    "NSIsOptional": False,
                                    "NSDefaultValue": 0
                                },
                                {
                                    "_NSDestinationEntityName": "User",
                                    "NSPropertyName": "author",
                                    "NSMaxCount": 1,
                                    "NSIsOptional": False,
                                    "NSDeleteRule": 1,
                                    "_NSInverseRelationshipName": "posts"
                                },
                                {
                                    "_NSDestinationEntityName": "Comment",
                                    "NSPropertyName": "comments",
                                    "NSMaxCount": 0,
                                    "NSIsOptional": True,
                                    "NSDeleteRule": 2,
                                    "_NSInverseRelationshipName": "post"
                                },
                                {
                                    "_NSDestinationEntityName": "Tag",
                                    "NSPropertyName": "tags",
                                    "NSMaxCount": 0,
                                    "NSIsOptional": True,
                                    "NSDeleteRule": 1
                                }
                            ]
                        }
                    },
                    {
                        "NSEntityName": "Comment",
                        "NSClassNameForEntity": "Comment", 
                        "NSProperties": {
                            "NS.keys": [
                                "text",
                                "createdAt",
                                "post",
                                "author"
                            ],
                            "NS.objects": [
                                {
                                    "NSAttributeType": 700,
                                    "NSAttributeValueClassName": "NSString",
                                    "NSPropertyName": "text",
                                    "NSIsOptional": False
                                },
                                {
                                    "NSAttributeType": 900,
                                    "NSAttributeValueClassName": "NSDate",
                                    "NSPropertyName": "createdAt",
                                    "NSIsOptional": False
                                },
                                {
                                    "_NSDestinationEntityName": "Post",
                                    "NSPropertyName": "post",
                                    "NSMaxCount": 1,
                                    "NSIsOptional": False,
                                    "NSDeleteRule": 1,
                                    "_NSInverseRelationshipName": "comments"
                                },
                                {
                                    "_NSDestinationEntityName": "User",
                                    "NSPropertyName": "author",
                                    "NSMaxCount": 1,
                                    "NSIsOptional": True,
                                    "NSDeleteRule": 1
                                }
                            ]
                        }
                    },
                    {
                        "NSEntityName": "Tag",
                        "NSClassNameForEntity": "Tag",
                        "NSProperties": {
                            "NS.keys": [
                                "name",
                                "color",
                                "posts"
                            ],
                            "NS.objects": [
                                {
                                    "NSAttributeType": 700,
                                    "NSAttributeValueClassName": "NSString",
                                    "NSPropertyName": "name",
                                    "NSIsOptional": False
                                },
                                {
                                    "NSAttributeType": 700,
                                    "NSAttributeValueClassName": "NSString",
                                    "NSPropertyName": "color",
                                    "NSIsOptional": True,
                                    "NSDefaultValue": "#blue"
                                },
                                {
                                    "_NSDestinationEntityName": "Post",
                                    "NSPropertyName": "posts",
                                    "NSMaxCount": 0,
                                    "NSIsOptional": True,
                                    "NSDeleteRule": 1
                                }
                            ]
                        }
                    }
                ]
            }
        }
    
    def create_test_database(self) -> Path:
        """Create a test SQLite database with Core Data structure."""
        temp_db = tempfile.NamedTemporaryFile(suffix='.sqlite', delete=False)
        db_path = Path(temp_db.name)
        temp_db.close()
        self.temp_files.append(db_path)
        
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # Create Core Data metadata tables
        cursor.execute('''
            CREATE TABLE Z_METADATA (
                Z_VERSION INTEGER,
                Z_UUID VARCHAR(255),
                Z_PLIST BLOB
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE Z_PRIMARYKEY (
                Z_ENT INTEGER,
                Z_NAME VARCHAR(255),
                Z_SUPER INTEGER,
                Z_MAX INTEGER
            )
        ''')
        
        # Create entity tables (Core Data style with Z prefix)
        cursor.execute('''
            CREATE TABLE ZUSER (
                Z_PK INTEGER PRIMARY KEY,
                Z_ENT INTEGER,
                Z_OPT INTEGER,
                ZNAME VARCHAR(255),
                ZEMAIL VARCHAR(255),
                ZCREATEDAT REAL,
                ZISACTIVE INTEGER,
                ZCLOUDKITRECORDMETADATA BLOB
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE ZPOST (
                Z_PK INTEGER PRIMARY KEY,
                Z_ENT INTEGER,
                Z_OPT INTEGER,
                ZTITLE VARCHAR(255),
                ZCONTENT TEXT,
                ZPUBLISHEDAT REAL,
                ZVIEWCOUNT INTEGER,
                ZAUTHOR INTEGER,
                FOREIGN KEY (ZAUTHOR) REFERENCES ZUSER(Z_PK)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE ZCOMMENT (
                Z_PK INTEGER PRIMARY KEY,
                Z_ENT INTEGER,
                Z_OPT INTEGER,
                ZTEXT TEXT,
                ZCREATEDAT REAL,
                ZPOST INTEGER,
                ZAUTHOR INTEGER,
                FOREIGN KEY (ZPOST) REFERENCES ZPOST(Z_PK),
                FOREIGN KEY (ZAUTHOR) REFERENCES ZUSER(Z_PK)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE ZTAG (
                Z_PK INTEGER PRIMARY KEY,
                Z_ENT INTEGER,
                Z_OPT INTEGER,
                ZNAME VARCHAR(255),
                ZCOLOR VARCHAR(255)
            )
        ''')
        
        # Insert metadata
        cursor.execute('INSERT INTO Z_METADATA VALUES (1, "TEST-UUID", NULL)')
        cursor.execute('INSERT INTO Z_PRIMARYKEY VALUES (1, "User", 0, 3)')
        cursor.execute('INSERT INTO Z_PRIMARYKEY VALUES (2, "Post", 0, 2)')
        cursor.execute('INSERT INTO Z_PRIMARYKEY VALUES (3, "Comment", 0, 5)')
        cursor.execute('INSERT INTO Z_PRIMARYKEY VALUES (4, "Tag", 0, 3)')
        
        # Insert test data with some binary plist data
        import plistlib
        
        # Create sample CloudKit metadata
        cloudkit_metadata = {
            'recordID': {
                'recordName': 'user-001',
                'zoneID': {'zoneName': 'UserZone', 'ownerName': '_defaultOwner'}
            },
            'recordType': 'User',
            'etag': 'sample-etag-123'
        }
        metadata_binary = plistlib.dumps(cloudkit_metadata)
        
        # Users
        cursor.execute('''
            INSERT INTO ZUSER (Z_PK, Z_ENT, Z_OPT, ZNAME, ZEMAIL, ZCREATEDAT, ZISACTIVE, ZCLOUDKITRECORDMETADATA)
            VALUES (1, 1, 1, "John Doe", "john@example.com", 694224000.0, 1, ?)
        ''', (metadata_binary,))
        cursor.execute('''
            INSERT INTO ZUSER (Z_PK, Z_ENT, Z_OPT, ZNAME, ZEMAIL, ZCREATEDAT, ZISACTIVE, ZCLOUDKITRECORDMETADATA)
            VALUES (2, 1, 1, "Jane Smith", "jane@example.com", 694310400.0, 1, NULL)
        ''')
        cursor.execute('''
            INSERT INTO ZUSER (Z_PK, Z_ENT, Z_OPT, ZNAME, ZEMAIL, ZCREATEDAT, ZISACTIVE, ZCLOUDKITRECORDMETADATA)
            VALUES (3, 1, 1, "Bob Johnson", "bob@example.com", 694396800.0, 0, NULL)
        ''')
        
        # Posts
        cursor.execute('''
            INSERT INTO ZPOST (Z_PK, Z_ENT, Z_OPT, ZTITLE, ZCONTENT, ZPUBLISHEDAT, ZVIEWCOUNT, ZAUTHOR)
            VALUES (1, 2, 1, "First Post", "This is the content of the first post.", 694483200.0, 42, 1)
        ''')
        cursor.execute('''
            INSERT INTO ZPOST (Z_PK, Z_ENT, Z_OPT, ZTITLE, ZCONTENT, ZPUBLISHEDAT, ZVIEWCOUNT, ZAUTHOR)
            VALUES (2, 2, 1, "Another Post", "More interesting content here.", 694569600.0, 15, 2)
        ''')
        
        # Comments
        cursor.execute('''
            INSERT INTO ZCOMMENT (Z_PK, Z_ENT, Z_OPT, ZTEXT, ZCREATEDAT, ZPOST, ZAUTHOR)
            VALUES (1, 3, 1, "Great post!", 694656000.0, 1, 2)
        ''')
        cursor.execute('''
            INSERT INTO ZCOMMENT (Z_PK, Z_ENT, Z_OPT, ZTEXT, ZCREATEDAT, ZPOST, ZAUTHOR)
            VALUES (2, 3, 1, "I disagree with this.", 694742400.0, 1, 3)
        ''')
        cursor.execute('''
            INSERT INTO ZCOMMENT (Z_PK, Z_ENT, Z_OPT, ZTEXT, ZCREATEDAT, ZPOST, ZAUTHOR)
            VALUES (3, 3, 1, "Thanks for sharing!", 694828800.0, 2, 1)
        ''')
        cursor.execute('''
            INSERT INTO ZCOMMENT (Z_PK, Z_ENT, Z_OPT, ZTEXT, ZCREATEDAT, ZPOST, ZAUTHOR)
            VALUES (4, 3, 1, "Very informative.", 694915200.0, 2, NULL)
        ''')
        cursor.execute('''
            INSERT INTO ZCOMMENT (Z_PK, Z_ENT, Z_OPT, ZTEXT, ZCREATEDAT, ZPOST, ZAUTHOR)
            VALUES (5, 3, 1, "Could use more examples.", 695001600.0, 1, 1)
        ''')
        
        # Tags
        cursor.execute('''
            INSERT INTO ZTAG (Z_PK, Z_ENT, Z_OPT, ZNAME, ZCOLOR)
            VALUES (1, 4, 1, "Technology", "#blue")
        ''')
        cursor.execute('''
            INSERT INTO ZTAG (Z_PK, Z_ENT, Z_OPT, ZNAME, ZCOLOR)
            VALUES (2, 4, 1, "Programming", "#green")
        ''')
        cursor.execute('''
            INSERT INTO ZTAG (Z_PK, Z_ENT, Z_OPT, ZNAME, ZCOLOR)
            VALUES (3, 4, 1, "Tutorial", "#orange")
        ''')
        
        conn.commit()
        conn.close()
        
        return db_path
    
    def test_schema_loading(self) -> bool:
        """Test loading the Core Data schema."""
        self.console.print("[bold blue]🧪 Testing Schema Loading[/bold blue]")
        
        dumper = CoreDataSQLiteDumper(self.console)
        schema = self.create_test_schema()
        
        success = dumper.load_schema(schema)
        if success:
            self.console.print(f"[green]✅ Schema loaded successfully ({len(dumper.entities)} entities)[/green]")
            
            # Verify entities
            expected_entities = {"User", "Post", "Comment", "Tag"}
            actual_entities = set(dumper.entities.keys())
            
            if expected_entities == actual_entities:
                self.console.print("[green]✅ All expected entities found[/green]")
                return True
            else:
                self.console.print(f"[red]❌ Entity mismatch. Expected: {expected_entities}, Got: {actual_entities}[/red]")
                return False
        else:
            self.console.print("[red]❌ Schema loading failed[/red]")
            return False
    
    def test_database_connection(self, db_path: Path) -> bool:
        """Test connecting to the SQLite database."""
        self.console.print("[bold blue]🧪 Testing Database Connection[/bold blue]")
        
        dumper = CoreDataSQLiteDumper(self.console)
        schema = self.create_test_schema()
        dumper.load_schema(schema)
        
        success = dumper.connect_database(db_path)
        if success:
            self.console.print("[green]✅ Database connection successful[/green]")
            
            # Test table mappings
            mappings = dumper.table_mappings
            self.console.print(f"[blue]📊 Table mappings: {mappings}[/blue]")
            
            return True
        else:
            self.console.print("[red]❌ Database connection failed[/red]")
            return False
    
    def test_entity_dumping(self, db_path: Path) -> bool:
        """Test dumping entity data."""
        self.console.print("[bold blue]🧪 Testing Entity Dumping[/bold blue]")
        
        dumper = CoreDataSQLiteDumper(self.console)
        schema = self.create_test_schema()
        dumper.load_schema(schema)
        dumper.connect_database(db_path)
        
        # Test dumping each entity
        entities_to_test = ["User", "Post", "Comment", "Tag"]
        all_success = True
        
        for entity_name in entities_to_test:
            self.console.print(f"[cyan]🔄 Testing {entity_name}...[/cyan]")
            
            data = dumper.dump_entity_data(entity_name, limit=10, show_relationships=True)
            if data is not None:
                self.console.print(f"[green]✅ {entity_name}: {len(data)} records[/green]")
                
                # Show sample record
                if data:
                    sample = data[0]
                    self.console.print(f"[dim]Sample record keys: {list(sample.keys())}[/dim]")
            else:
                self.console.print(f"[red]❌ {entity_name}: Failed to dump[/red]")
                all_success = False
        
        return all_success
    
    def test_output_formats(self, db_path: Path) -> bool:
        """Test different output formats."""
        self.console.print("[bold blue]🧪 Testing Output Formats[/bold blue]")
        
        dumper = CoreDataSQLiteDumper(self.console)
        schema = self.create_test_schema()
        dumper.load_schema(schema)
        dumper.connect_database(db_path)
        
        # Test tree format
        self.console.print("[cyan]🌳 Testing Tree Format[/cyan]")
        data = dumper.dump_entity_data("User", limit=5)
        if data:
            tree = dumper.create_entity_tree("User", data, max_records=3)
            self.console.print(tree)
        
        # Test summary
        self.console.print("[cyan]📊 Testing Summary Table[/cyan]")
        db_info = dumper.get_database_info()
        summary = dumper.create_summary_table(db_info)
        self.console.print(summary)
        
        return True
    
    def test_relationship_resolution(self, db_path: Path) -> bool:
        """Test relationship resolution."""
        self.console.print("[bold blue]🧪 Testing Relationship Resolution[/bold blue]")
        
        dumper = CoreDataSQLiteDumper(self.console)
        schema = self.create_test_schema()
        dumper.load_schema(schema)
        dumper.connect_database(db_path)
        
        # Test posts with author relationships
        data = dumper.dump_entity_data("Post", limit=5, show_relationships=True)
        if data:
            self.console.print(f"[green]✅ Retrieved {len(data)} posts with relationships[/green]")
            
            for post in data:
                relationships = post.get('_relationships', {})
                if 'author' in relationships:
                    author_info = relationships['author']
                    if isinstance(author_info, dict):
                        self.console.print(f"[blue]📝 Post '{post.get('title', 'Unknown')}' by {author_info.get('name', 'Unknown')}[/blue]")
                    else:
                        self.console.print(f"[yellow]⚠️ Post '{post.get('title', 'Unknown')}' - relationship: {author_info}[/yellow]")
            
            return True
        else:
            self.console.print("[red]❌ Failed to retrieve posts[/red]")
            return False
    
    def test_binary_plist_parsing(self, db_path: Path) -> bool:
        """Test binary plist parsing functionality."""
        self.console.print("[bold blue]🧪 Testing Binary Plist Parsing[/bold blue]")
        
        dumper = CoreDataSQLiteDumper(self.console)
        schema = self.create_test_schema()
        dumper.load_schema(schema)
        dumper.connect_database(db_path)
        
        # Create test binary plist data
        import plistlib
        test_data = {
            'recordID': {
                'recordName': 'test-record-123',
                'zoneID': {
                    'zoneName': 'TestZone',
                    'ownerName': '_defaultOwner'
                }
            },
            'recordType': 'TestEntity',
            'modificationDate': datetime.now(),
            'etag': 'abc123def456',
            'fields': {
                'name': 'Test Record',
                'count': 42
            }
        }
        
        binary_plist = plistlib.dumps(test_data)
        
        # Test the formatting function directly
        try:
            attr_info = {'type': 1000, 'value_class': 'NSData'}
            formatted = dumper._format_attribute_value(binary_plist, attr_info, 'cloudKitRecordMetadata')
            
            self.console.print(f"[cyan]📦 Binary plist formatted as: {formatted}[/cyan]")
            
            # Check that it was parsed (should contain the 📦 emoji)
            if '📦' in str(formatted) and 'CloudKit Record' in str(formatted):
                self.console.print("[green]✅ Binary plist parsed and formatted correctly[/green]")
                return True
            else:
                self.console.print(f"[red]❌ Binary plist not parsed correctly: {formatted}[/red]")
                return False
                
        except Exception as e:
            self.console.print(f"[red]❌ Binary plist parsing failed: {e}[/red]")
            return False
    
    def test_error_handling(self) -> bool:
        """Test error handling scenarios."""
        self.console.print("[bold blue]🧪 Testing Error Handling[/bold blue]")
        
        dumper = CoreDataSQLiteDumper(self.console)
        
        # Test with invalid schema
        self.console.print("[cyan]📋 Testing invalid schema...[/cyan]")
        invalid_schema = {"invalid": "schema"}
        success = dumper.load_schema(invalid_schema)
        if not success:
            self.console.print("[green]✅ Invalid schema properly rejected[/green]")
        else:
            self.console.print("[red]❌ Invalid schema was accepted[/red]")
            return False
        
        # Test with non-existent database
        self.console.print("[cyan]🗄️ Testing non-existent database...[/cyan]")
        fake_db = Path("/nonexistent/database.sqlite")
        success = dumper.connect_database(fake_db)
        if not success:
            self.console.print("[green]✅ Non-existent database properly rejected[/green]")
        else:
            self.console.print("[red]❌ Non-existent database was accepted[/red]")
            return False
        
        return True
    
    def run_all_tests(self) -> bool:
        """Run all tests."""
        self.console.print("[bold green]🚀 Starting Core Data Dumper Tests[/bold green]")
        self.console.print("=" * 60)
        
        tests = [
            ("Schema Loading", self.test_schema_loading),
            ("Error Handling", self.test_error_handling),
        ]
        
        # Create test database for database-dependent tests
        db_path = self.create_test_database()
        self.console.print(f"[blue]📂 Created test database: {db_path}[/blue]")
        
        db_tests = [
            ("Database Connection", lambda: self.test_database_connection(db_path)),
            ("Entity Dumping", lambda: self.test_entity_dumping(db_path)),
            ("Output Formats", lambda: self.test_output_formats(db_path)),
            ("Relationship Resolution", lambda: self.test_relationship_resolution(db_path)),
            ("Binary Plist Parsing", lambda: self.test_binary_plist_parsing(db_path)),
        ]
        
        all_tests = tests + db_tests
        
        passed = 0
        total = len(all_tests)
        
        for test_name, test_func in all_tests:
            self.console.print(f"\n[bold yellow]🧪 Running: {test_name}[/bold yellow]")
            try:
                if test_func():
                    self.console.print(f"[bold green]✅ {test_name}: PASSED[/bold green]")
                    passed += 1
                else:
                    self.console.print(f"[bold red]❌ {test_name}: FAILED[/bold red]")
            except Exception as e:
                self.console.print(f"[bold red]❌ {test_name}: ERROR - {e}[/bold red]")
        
        self.console.print("\n" + "=" * 60)
        self.console.print(f"[bold blue]📊 Test Results: {passed}/{total} passed[/bold blue]")
        
        if passed == total:
            self.console.print("[bold green]🎉 All tests passed![/bold green]")
            return True
        else:
            self.console.print("[bold red]⚠️ Some tests failed![/bold red]")
            return False


def demo_usage():
    """Demonstrate usage of the dumper with the test data."""
    console = Console()
    console.print("[bold blue]🎬 Core Data Dumper Demo[/bold blue]")
    console.print("=" * 50)
    
    tester = CoreDataDumperTester()
    
    try:
        # Create test data
        schema = tester.create_test_schema()
        db_path = tester.create_test_database()
        
        console.print(f"[green]📁 Created demo database: {db_path}[/green]")
        console.print(f"[green]📋 Created demo schema with {len(schema['NSEntities']['NS.keys'])} entities[/green]")
        
        # Save schema to file for command-line demo
        schema_file = Path(db_path.parent) / "demo_schema.json"
        with open(schema_file, 'w') as f:
            json.dump(schema, f, indent=2)
        tester.temp_files.append(schema_file)
        
        console.print(f"\n[blue]💡 Demo files created![/blue]")
        console.print(f"Schema: {schema_file}")
        console.print(f"Database: {db_path}")
        console.print("\n[yellow]🔧 Try these commands:[/yellow]")
        console.print(f"python coredata_dumper.py {schema_file} {db_path}")
        console.print(f"python coredata_dumper.py {schema_file} {db_path} --entity User")
        console.print(f"python coredata_dumper.py {schema_file} {db_path} --format json")
        console.print(f"python coredata_dumper.py {schema_file} {db_path} --summary-only")
        
        # Quick demo
        console.print("\n[cyan]🚀 Quick Demo:[/cyan]")
        dumper = CoreDataSQLiteDumper(console)
        dumper.load_schema(schema)
        dumper.connect_database(db_path)
        
        # Show summary
        db_info = dumper.get_database_info()
        summary = dumper.create_summary_table(db_info)
        console.print(summary)
        
        # Show sample data
        console.print("\n[cyan]👥 Sample User Data:[/cyan]")
        user_data = dumper.dump_entity_data("User", limit=3)
        if user_data:
            tree = dumper.create_entity_tree("User", user_data, max_records=2)
            console.print(tree)
        
        return schema_file, db_path
        
    except Exception as e:
        console.print(f"[red]Error in demo: {e}[/red]")
        return None, None
    finally:
        # Don't cleanup for demo - let user play with files
        pass


def main():
    """Main test runner."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Test the Core Data SQLite dumper")
    parser.add_argument("--demo", action="store_true", help="Run demo instead of tests")
    parser.add_argument("--keep-files", action="store_true", help="Keep temporary files after testing")
    
    args = parser.parse_args()
    
    if args.demo:
        schema_file, db_path = demo_usage()
        if schema_file and db_path:
            print(f"\nDemo files available at:")
            print(f"  Schema: {schema_file}")
            print(f"  Database: {db_path}")
    else:
        tester = CoreDataDumperTester()
        try:
            success = tester.run_all_tests()
            sys.exit(0 if success else 1)
        finally:
            if not args.keep_files:
                tester.cleanup()
            else:
                print(f"\nTemporary files kept:")
                for temp_file in tester.temp_files:
                    if temp_file.exists():
                        print(f"  {temp_file}")


if __name__ == "__main__":
    main()