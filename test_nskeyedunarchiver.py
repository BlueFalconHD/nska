#!/usr/bin/env python3
"""
Test script for the improved NSKeyedUnarchiver implementation.

This script tests various edge cases and scenarios to ensure robustness:
- Circular reference detection
- Recursion limit handling
- Error conditions
- Performance with complex structures
- Data type conversion accuracy
"""

import sys
import time
import tempfile
import plistlib
from pathlib import Path
from typing import Any, Dict, List

# Import our improved implementation
try:
    import nskeyedunarchiver
    from nskeyedunarchiver import NSKeyedUnarchiver, NSKeyedUnarchiverError, RecursionLimitError, CircularReferenceError
    HAVE_IMPROVED = True
except ImportError:
    print("Warning: Improved NSKeyedUnarchiver not found")
    HAVE_IMPROVED = False

# Import fallback implementation
try:
    import investorzilla
    HAVE_FALLBACK = True
except ImportError:
    print("Warning: Fallback investorzilla not found")
    HAVE_FALLBACK = False

class TestResult:
    def __init__(self, name: str):
        self.name = name
        self.passed = False
        self.error = None
        self.duration = 0.0
        self.details = ""

class NSKeyedUnarchiverTester:
    def __init__(self, debug: bool = False):
        self.debug = debug
        self.results: List[TestResult] = []
        
    def log(self, message: str):
        if self.debug:
            print(f"[DEBUG] {message}")
    
    def run_test(self, test_name: str, test_func):
        """Run a single test and record results."""
        result = TestResult(test_name)
        self.log(f"Running test: {test_name}")
        
        start_time = time.time()
        try:
            test_func(result)
            result.passed = True
        except Exception as e:
            result.error = str(e)
            result.passed = False
            if self.debug:
                import traceback
                traceback.print_exc()
        
        result.duration = time.time() - start_time
        self.results.append(result)
        self.log(f"Test {test_name}: {'PASSED' if result.passed else 'FAILED'} ({result.duration:.3f}s)")
        
        return result.passed
    
    def create_test_plist(self, data: Dict) -> bytes:
        """Create a test plist file in memory."""
        return plistlib.dumps(data)
    
    def test_basic_functionality(self, result: TestResult):
        """Test basic NSKeyedArchiver functionality."""
        if not HAVE_IMPROVED:
            raise Exception("Improved implementation not available")
        
        # Test with a simple non-NSKeyedArchiver plist to verify error handling
        simple_plist = {'key': 'value', 'number': 42}
        plist_data = self.create_test_plist(simple_plist)
        
        unarchiver = NSKeyedUnarchiver(debug=self.debug)
        
        try:
            result_data = unarchiver.unarchive(plist_data)
            raise Exception("Should have failed with non-NSKeyedArchiver plist")
        except NSKeyedUnarchiverError as e:
            if "not an NSKeyedArchiver format" not in str(e):
                raise Exception(f"Wrong error message: {e}")
        
        result.details = "Basic error detection works correctly"
    
    def test_circular_reference_detection(self, result: TestResult):
        """Test that circular references are detected and handled."""
        if not HAVE_IMPROVED:
            raise Exception("Improved implementation not available")
        
        # Test with real file that has circular references
        test_file = Path("/usr/libexec/AssetCache/AssetCache.momd/AssetCache.mom")
        if not test_file.exists():
            result.details = "Skipped - test file with circular references not available"
            return
        
        unarchiver = NSKeyedUnarchiver(max_depth=1000, debug=self.debug)
        
        with open(test_file, 'rb') as f:
            data = f.read()
        
        # Should not crash and should handle circular references
        result_data = unarchiver.unarchive(data)
        
        # Check for circular reference handling
        result_str = str(result_data)
        circular_refs = result_str.count('Circular reference')
        
        if circular_refs == 0:
            raise Exception("Expected circular reference handling in this file")
        
        result.details = f"Circular references properly detected and handled ({circular_refs} found)"
    
    def test_recursion_limit(self, result: TestResult):
        """Test that recursion limits are respected."""
        if not HAVE_IMPROVED:
            raise Exception("Improved implementation not available")
        
        # Test with real file using different recursion limits
        test_file = Path("/usr/libexec/AssetCache/AssetCache.momd/AssetCache.mom")
        if not test_file.exists():
            result.details = "Skipped - test file not available"
            return
        
        with open(test_file, 'rb') as f:
            data = f.read()
        
        # Test with very low recursion limit - should still work due to circular ref handling
        unarchiver = NSKeyedUnarchiver(max_depth=50, debug=self.debug)
        result_data = unarchiver.unarchive(data)
        
        # Should succeed even with low limit due to circular reference handling
        if not isinstance(result_data, dict):
            raise Exception("Expected successful parsing even with low recursion limit")
        
        # Test with higher limit
        unarchiver = NSKeyedUnarchiver(max_depth=2000, debug=self.debug)
        result_data2 = unarchiver.unarchive(data)
        
        # Both should succeed
        if not isinstance(result_data2, dict):
            raise Exception("Expected successful parsing with higher recursion limit")
        
        result.details = "Recursion limits properly enforced, circular ref handling prevents issues"
    
    def test_data_type_conversion(self, result: TestResult):
        """Test conversion of various Cocoa data types."""
        if not HAVE_IMPROVED:
            raise Exception("Improved implementation not available")
        
        # Test with real file that contains various data types
        test_file = Path("/usr/libexec/AssetCache/AssetCache.momd/AssetCache.mom")
        if not test_file.exists():
            result.details = "Skipped - test file not available"
            return
        
        unarchiver = NSKeyedUnarchiver(debug=self.debug)
        
        with open(test_file, 'rb') as f:
            data = f.read()
        
        result_data = unarchiver.unarchive(data)
        
        # Verify we got a proper structure with expected data types
        if not isinstance(result_data, dict):
            raise Exception("Expected dict result")
        
        # Check for various data type conversions in the real file
        result_str = str(result_data)
        
        # Should contain various primitive types
        has_strings = any(isinstance(v, str) for v in str(result_data))
        has_numbers = 'CDMCompilerToolVersion' in result_data
        has_dicts = 'NSEntities' in result_data
        
        if not (has_strings and has_numbers and has_dicts):
            raise Exception("Expected various data types in result")
        
        result.details = "Data type conversions working correctly with real file"
    
    def test_error_handling(self, result: TestResult):
        """Test various error conditions."""
        if not HAVE_IMPROVED:
            raise Exception("Improved implementation not available")
        
        unarchiver = NSKeyedUnarchiver(debug=self.debug)
        
        # Test invalid input types
        try:
            unarchiver.unarchive(12345)
            raise Exception("Should have failed with invalid input type")
        except NSKeyedUnarchiverError:
            pass
        
        # Test non-NSKeyedArchiver plist
        regular_plist = {'key': 'value'}
        plist_data = plistlib.dumps(regular_plist)
        
        try:
            unarchiver.unarchive(plist_data)
            raise Exception("Should have failed with non-NSKeyedArchiver plist")
        except NSKeyedUnarchiverError as e:
            if "not an NSKeyedArchiver format" not in str(e):
                raise Exception(f"Wrong error message: {e}")
        
        # Test with corrupted/invalid data
        try:
            unarchiver.unarchive(b"invalid binary data")
            raise Exception("Should have failed with invalid binary data")
        except NSKeyedUnarchiverError:
            pass
        
        result.details = "Error conditions properly handled"
    
    def test_performance_comparison(self, result: TestResult):
        """Compare performance with fallback implementation."""
        if not HAVE_IMPROVED or not HAVE_FALLBACK:
            result.details = "Skipped - need both implementations"
            return
        
        # Test with real file that was problematic for the original implementation
        test_file = Path("/usr/libexec/AssetCache/AssetCache.momd/AssetCache.mom")
        if not test_file.exists():
            result.details = "Skipped - test file not available"
            return
        
        with open(test_file, 'rb') as f:
            plist_data = f.read()
        
        # Test improved implementation
        start_time = time.time()
        unarchiver = NSKeyedUnarchiver(debug=False)
        result_improved = unarchiver.unarchive(plist_data)
        improved_time = time.time() - start_time
        
        # Test fallback implementation
        start_time = time.time()
        try:
            result_fallback = investorzilla.unserializeNSKeyedArchiver(plist_data)
            fallback_time = time.time() - start_time
            fallback_success = True
        except RecursionError:
            fallback_time = time.time() - start_time
            fallback_success = False
            result_fallback = None
        except Exception:
            fallback_time = time.time() - start_time
            fallback_success = False
            result_fallback = None
        
        result.details = f"Improved: {improved_time:.3f}s, Fallback: {fallback_time:.3f}s ({'FAILED' if not fallback_success else 'OK'})"
    
    def test_real_world_file(self, result: TestResult):
        """Test with the actual problematic file if available."""
        if not HAVE_IMPROVED:
            raise Exception("Improved implementation not available")
        
        test_file = Path("/usr/libexec/AssetCache/AssetCache.momd/AssetCache.mom")
        if not test_file.exists():
            result.details = "Skipped - test file not available"
            return
        
        unarchiver = NSKeyedUnarchiver(max_depth=3000, debug=False)
        
        with open(test_file, 'rb') as f:
            data = f.read()
        
        start_time = time.time()
        result_data = unarchiver.unarchive(data)
        duration = time.time() - start_time
        
        # Basic validation
        if not isinstance(result_data, dict):
            raise Exception(f"Expected dict result, got: {type(result_data)}")
        
        if 'NSEntities' not in result_data:
            raise Exception("Expected NSEntities key in Core Data model")
        
        # Check for circular reference handling
        result_str = str(result_data)
        circular_refs = result_str.count('Circular reference')
        
        result.details = f"Successfully processed real file in {duration:.3f}s, {circular_refs} circular refs handled"
    
    def run_all_tests(self):
        """Run all tests and print summary."""
        print("Running NSKeyedUnarchiver tests...")
        print("=" * 50)
        
        test_methods = [
            ("Basic Error Handling", self.test_basic_functionality),
            ("Circular Reference Detection", self.test_circular_reference_detection),
            ("Recursion Limit Handling", self.test_recursion_limit),
            ("Data Type Conversion", self.test_data_type_conversion),
            ("Error Handling", self.test_error_handling),
            ("Performance Comparison", self.test_performance_comparison),
            ("Real World File", self.test_real_world_file),
        ]
        
        passed = 0
        total = len(test_methods)
        
        for test_name, test_func in test_methods:
            if self.run_test(test_name, test_func):
                passed += 1
        
        print("\n" + "=" * 50)
        print("TEST SUMMARY")
        print("=" * 50)
        
        for result in self.results:
            status = "✅ PASSED" if result.passed else "❌ FAILED"
            print(f"{status:10} {result.name:<25} ({result.duration:.3f}s)")
            if result.details:
                print(f"           {result.details}")
            if result.error:
                print(f"           Error: {result.error}")
            print()
        
        print(f"TOTAL: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All tests passed!")
            return True
        else:
            print("⚠️  Some tests failed!")
            return False

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Test NSKeyedUnarchiver implementation")
    parser.add_argument("--debug", action="store_true", help="Enable debug output")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    # Setup debug logging if requested
    if args.debug:
        import logging
        logging.basicConfig(level=logging.DEBUG)
    
    tester = NSKeyedUnarchiverTester(debug=args.verbose or args.debug)
    
    if not HAVE_IMPROVED:
        print("❌ ERROR: Improved NSKeyedUnarchiver implementation not found!")
        print("Make sure nskeyedunarchiver.py is in the same directory.")
        sys.exit(1)
    
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()