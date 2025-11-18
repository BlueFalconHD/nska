# NSKeyedArchiver Decoder (nska)

A modern Python tool for decoding NSKeyedArchiver plist files with beautiful colored output and multiple display formats.

## Features

- 🎨 **Colored output** with rich syntax highlighting
- 🌳 **Tree view** for hierarchical data visualization
- 📄 **JSON output** with syntax highlighting
- 🚀 **Modern CLI** with comprehensive argument parsing
- 🔧 **Flexible formatting** options
- 📦 **Easy installation** with pip
- 🔄 **Dual format support** - handles both NSKeyedArchiver and standard plist files
- 🛡️ **Robust error handling** with fallback options
- 🔄 **Improved NSKeyedUnarchiver** - built-in implementation with recursion protection
- 🕵️ **Cycle detection** - prevents infinite loops from circular references
- 🎛️ **Debug mode** - detailed logging and error diagnostics
- ⚡ **Configurable limits** - adjustable recursion depth and safety controls
- 🗄️ **Core Data SQLite dumper** - intelligent database dumping using schema information
- 🔗 **Relationship resolution** - automatically resolves foreign key relationships
- 🔄 **Complete workflow** - end-to-end analysis pipeline from .mom files to database dumps
- 🎯 **Multiple tools** - three specialized tools that work together seamlessly

## Installation

1. Install the required dependencies:
```bash
pip install -r requirements.txt
```

Or install individually:
```bash
pip install NSKeyedUnArchiver rich
```

**Note:** This tool includes an improved NSKeyedUnarchiver implementation that handles complex files with circular references and deep nesting. It falls back to the external `investorzilla` module if needed, but the built-in version is recommended for better reliability.

2. Make the script executable (optional):
```bash
chmod +x main.py
```

## Usage

### Basic Usage

Decode a plist file and display it as a colored tree:
```bash
python main.py file.plist
```

### Output Formats

Display as JSON with syntax highlighting:
```bash
python main.py file.plist --format json
```

Display as tree structure (default):
```bash
python main.py file.plist --format tree
```

### Options

- `--format, -f`: Choose output format (`tree` or `json`)
- `--no-color`: Disable colored output
- `--indent`: Set JSON indentation level (default: 2)
- `--debug`: Enable debug output and verbose error messages
- `--max-depth`: Set maximum recursion depth for NSKeyedArchiver (default: 2000)

### Core Data SQLite Dumper

Dump SQLite database contents using Core Data schema information:

```bash
python coredata_dumper.py schema.json database.sqlite
```

#### Options

- `--entity, -e`: Dump specific entity only
- `--format, -f`: Output format (`tree`, `table`, or `json`)
- `--limit, -l`: Maximum records per entity (default: 20)
- `--output, -o`: Save output to file
- `--summary-only, -s`: Show only database summary
- `--no-relationships, -n`: Don't resolve relationships (faster)
- `--no-color`: Disable colored output

### Examples

```bash
# Basic tree view with colors
python main.py data.plist

# JSON output with custom indentation
python main.py data.plist --format json --indent 4

# Plain output without colors
python main.py data.plist --no-color

# Works with both NSKeyedArchiver and standard plist files
python main.py regular_plist.plist
python main.py nskeyed_archive.plist

# Enable debug mode for troubleshooting
python main.py complex_file.plist --debug

# Increase recursion limit for very deep structures
python main.py deep_nested.plist --max-depth 5000

# Get help
python main.py --help

# Core Data SQLite Database Dumping
# First, get the schema from a .mom file
python main.py MyApp.momd/MyApp.mom --format json --output schema.json

# Then dump the SQLite database using the schema
python coredata_dumper.py schema.json MyApp.sqlite

# Dump specific entity
python coredata_dumper.py schema.json MyApp.sqlite --entity User

# Export to JSON
python coredata_dumper.py schema.json MyApp.sqlite --format json --output dump.json

# Show only summary
python coredata_dumper.py schema.json MyApp.sqlite --summary-only

# Dump with more records and relationships
python coredata_dumper.py schema.json MyApp.sqlite --limit 50
```

## Complete Workflow

For a complete analysis pipeline, use the example workflow script that combines all tools:

```bash
# Complete analysis of an app's Core Data store
python example_workflow.py MyApp.momd/MyApp.mom --database ~/Library/Application\ Support/MyApp/

# Analyze with custom paths and save all outputs
python example_workflow.py MyApp.momd/MyApp.mom --database ./data/ --output-dir ./analysis/ --save-outputs

# Just schema analysis (no database)
python example_workflow.py MyApp.mom --no-database

# Analyze macOS Shortcuts app
python example_workflow.py /System/Applications/Shortcuts.app/Contents/Resources/Database.momd/Database.mom \
  --database ~/Library/Application\ Support/Shortcuts/
```

### Workflow Steps

The complete workflow performs these steps automatically:

1. **Schema Decoding** - Converts .mom/.momd files to JSON using nska
2. **Schema Visualization** - Creates beautiful tree views of the data model
3. **Database Discovery** - Finds SQLite database files in specified locations
4. **Database Analysis** - Dumps database contents with relationship resolution

### Workflow Options

- `--database, -d`: Path(s) to search for database files (can be used multiple times)
- `--output-dir, -o`: Directory to save all analysis outputs
- `--save-outputs, -s`: Save intermediate files (schema JSON, visualization)
- `--no-database`: Skip database analysis, only do schema work
- `--format, -f`: Database output format (tree, table, json)
- `--limit, -l`: Maximum records per entity to display

## Sample Output

### Tree Format
```
📄 data.plist
├── 🔹 $version (dict)
│   ├── $archiver: "NSKeyedArchiver"
│   ├── $objects: (list, 15 items)
│   └── $top: (dict)
└── 🔹 rootObject (dict)
    ├── name: "Example"
    ├── count: 42
    └── enabled: True
```

### JSON Format
```json
{
  "$version": {
    "$archiver": "NSKeyedArchiver",
    "$objects": [...],
    "$top": {...}
  },
  "rootObject": {
    "name": "Example",
    "count": 42,
    "enabled": true
  }
}
```

## Error Handling

The tool provides clear error messages for common issues:
- Missing files
- Invalid plist format
- Decoding errors
- Missing dependencies
- **Smart fallback**: If NSKeyedArchiver decoding fails, automatically tries standard plist format
- **Recursion protection**: Prevents infinite loops from circular references
- **Cycle detection**: Identifies and handles circular object references gracefully
- **Debug mode**: Provides detailed error diagnostics and stack traces

## Supported File Types

- **NSKeyedArchiver files** - Primary target format with improved handling
  - Complex nested structures
  - Circular references and cycles
  - Deep object hierarchies
  - Core Data model files (.mom)
- **Standard plist files** - Automatic fallback support
- Both binary and XML plist formats are supported

## Requirements

- Python 3.7+
- NSKeyedUnArchiver library (installs as `investorzilla` module)
- Rich library for colored output

### For Core Data SQLite Dumper
- All above requirements
- SQLite support (built into Python)
- Core Data schema JSON (generated by nska from .mom files)

### For Complete Workflow
- All above requirements
- All three tools (nska, coredata_visualizer, coredata_dumper)
- Write access to output directory (if saving outputs)

## Troubleshooting

### Import Errors
1. Ensure NSKeyedUnArchiver is properly installed: `pip install NSKeyedUnArchiver`
2. The package installs as `investorzilla` but this is handled automatically
3. For standard plist files, the tool will automatically fall back to built-in plist support

### Recursion Issues
1. Use the built-in improved NSKeyedUnarchiver (automatically used when available)
2. Increase recursion limit with `--max-depth` if needed
3. Enable debug mode with `--debug` to see detailed error information
4. Look for circular reference indicators in the output

### Complex Files
1. Enable debug mode: `--debug`
2. Increase recursion limit: `--max-depth 3000`
3. Check for circular references in the tree output
4. Use JSON format for easier analysis of structure

### Performance
- Large files may take time to process due to safety checks
- Debug mode adds overhead but provides valuable diagnostics
- Circular reference detection prevents infinite loops but adds processing time

### Core Data SQLite Dumper Issues
1. **Schema not matching database**: Ensure the schema JSON was generated from the correct .mom file
2. **Missing tables**: Check table name mappings with `--summary-only` first
3. **Relationship resolution errors**: Use `--no-relationships` for faster dumping
4. **Large databases**: Use `--limit` to restrict number of records processed
5. **Entity not found**: Check available entities in the schema with summary view

### Complete Workflow Issues
1. **Command not found**: Ensure all Python files are in the same directory
2. **Database not found**: Check search paths and permissions
3. **Permission errors**: Ensure read access to .mom files and database files
4. **Large output**: Use `--limit` to reduce output size, or redirect to file
5. **Path issues**: Use absolute paths for better reliability

### Common Use Cases

**iOS App Analysis:**
```bash
# Extract .mom from iOS app bundle, then:
python example_workflow.py MyApp.mom --database ~/Library/Developer/CoreSimulator/
```

**macOS App Analysis:**
```bash
# For apps in /Applications:
python example_workflow.py /Applications/MyApp.app/Contents/Resources/DataModel.momd/DataModel.mom \
  --database ~/Library/Application\ Support/MyApp/
```

**Development/Testing:**
```bash
# Quick test with demo data:
python test_coredata_dumper.py --demo
```

## Contributing

Feel free to submit issues and enhancement requests!

## License

This project is open source. Feel free to use and modify as needed.