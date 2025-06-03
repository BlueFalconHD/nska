#!/usr/bin/env python3
"""
Improved NSKeyedUnarchiver implementation with recursion protection and cycle detection.

This implementation addresses the infinite recursion issues found in the original
investorzilla NSKeyedUnarchiver library by providing:
- Cycle detection to prevent infinite loops
- Recursion depth limits
- Better error handling and debugging
- More robust object reference handling
"""

import copy
import datetime
import logging
import pathlib
import plistlib
import sys
from typing import Any, Dict, List, Set, Union, Optional

__version__ = '1.0.0'

logger = logging.getLogger(__name__)


class NSKeyedUnarchiverError(Exception):
    """Custom exception for NSKeyedUnarchiver errors."""
    pass


class RecursionLimitError(NSKeyedUnarchiverError):
    """Raised when recursion depth limit is exceeded."""
    pass


class CircularReferenceError(NSKeyedUnarchiverError):
    """Raised when a circular reference is detected."""
    pass


class NSKeyedUnarchiver:
    """
    Improved NSKeyedUnarchiver with cycle detection and recursion protection.
    """

    def __init__(self, max_depth: int = 1000, debug: bool = False):
        """
        Initialize the unarchiver.

        Args:
            max_depth: Maximum recursion depth allowed
            debug: Enable debug logging
        """
        self.max_depth = max_depth
        self.debug = debug
        self.reset()

    def reset(self):
        """Reset internal state for a new unarchiving operation."""
        self.visited_objects: Set[int] = set()
        self.object_cache: Dict[int, Any] = {}
        self.current_depth = 0
        self.objects: List[Any] = []

    def log_debug(self, message: str, depth: int = None):
        """Log debug message if debug mode is enabled."""
        if self.debug:
            depth_str = f"[depth={depth or self.current_depth}] " if depth is not None or self.current_depth > 0 else ""
            logger.debug(f"{depth_str}{message}")

    def unarchive(self, plist_data: Union[str, bytes, pathlib.Path, Dict]) -> Any:
        """
        Main entry point for unarchiving NSKeyedArchiver data.

        Args:
            plist_data: Can be file path, bytes, string, or already parsed dict

        Returns:
            Unarchived Python object

        Raises:
            NSKeyedUnarchiverError: If unarchiving fails
        """
        self.reset()

        try:
            # Parse the plist data into a dictionary
            parsed_data = self._parse_plist_input(plist_data)

            # Validate it's an NSKeyedArchiver format
            if not self._is_nskeyed_archive(parsed_data):
                raise NSKeyedUnarchiverError("Input is not an NSKeyedArchiver format")

            # Extract objects array and top-level structure
            self.objects = parsed_data.get('$objects', [])
            top_level = parsed_data.get('$top', {})

            self.log_debug(f"Starting unarchive with {len(self.objects)} objects")

            # Unarchive the top-level object
            result = self._unserialize_object(top_level)

            # If result has only 'root' key, unwrap it
            if isinstance(result, dict) and len(result) == 1 and 'root' in result:
                result = result['root']

            self.log_debug("Unarchiving completed successfully")
            return result

        except Exception as e:
            if isinstance(e, NSKeyedUnarchiverError):
                raise
            else:
                raise NSKeyedUnarchiverError(f"Unarchiving failed: {e}") from e

    def _parse_plist_input(self, plist_data: Union[str, bytes, pathlib.Path, Dict]) -> Dict:
        """Parse various input types into a plist dictionary."""
        if isinstance(plist_data, dict):
            return plist_data

        if isinstance(plist_data, pathlib.Path):
            with open(plist_data, 'rb') as f:
                return plistlib.load(f)

        if isinstance(plist_data, str):
            try:
                # Try as file path first
                with open(plist_data, 'rb') as f:
                    return plistlib.load(f)
            except (FileNotFoundError, IsADirectoryError):
                # Try as XML string
                return plistlib.loads(plist_data.encode('utf-8'))

        if isinstance(plist_data, bytes):
            return plistlib.loads(plist_data)

        raise NSKeyedUnarchiverError(f"Unsupported input type: {type(plist_data)}")

    def _is_nskeyed_archive(self, data: Dict) -> bool:
        """Check if the data is in NSKeyedArchiver format."""
        required_keys = {'$version', '$archiver', '$top', '$objects'}
        return (isinstance(data, dict) and
                required_keys.issubset(data.keys()) and
                data.get('$archiver') == 'NSKeyedArchiver')

    def _unserialize_object(self, obj: Any) -> Any:
        """
        Unserialize an object with cycle detection and recursion protection.

        Args:
            obj: Object to unserialize

        Returns:
            Unserialized object
        """
        # Check recursion depth
        if self.current_depth >= self.max_depth:
            raise RecursionLimitError(f"Maximum recursion depth ({self.max_depth}) exceeded")

        self.current_depth += 1

        try:
            result = self._unserialize_object_internal(obj)
            return result
        finally:
            self.current_depth -= 1

    def _unserialize_object_internal(self, obj: Any) -> Any:
        """Internal object unserialization logic."""
        # Handle UID references
        if isinstance(obj, plistlib.UID):
            return self._resolve_uid(obj)

        # Handle dictionaries
        if isinstance(obj, dict):
            return self._unserialize_dict(obj)

        # Handle lists
        if isinstance(obj, list):
            return self._unserialize_list(obj)

        # Handle bytes (might be nested plist)
        if isinstance(obj, bytes):
            try:
                nested_plist = plistlib.loads(obj)
                if self._is_nskeyed_archive(nested_plist):
                    # Create new unarchiver for nested data to avoid state conflicts
                    nested_unarchiver = NSKeyedUnarchiver(
                        max_depth=self.max_depth - self.current_depth,
                        debug=self.debug
                    )
                    return nested_unarchiver.unarchive(nested_plist)
                return nested_plist
            except Exception:
                # Not a plist, return as-is
                return obj

        # Return primitive types as-is
        return obj

    def _resolve_uid(self, uid: plistlib.UID) -> Any:
        """Resolve a UID reference to its actual object."""
        uid_value = uid.data

        self.log_debug(f"Resolving UID {uid_value}")

        # Check bounds
        if uid_value >= len(self.objects):
            raise NSKeyedUnarchiverError(f"UID {uid_value} out of bounds (have {len(self.objects)} objects)")

        # Check for circular reference
        if uid_value in self.visited_objects:
            self.log_debug(f"Circular reference detected for UID {uid_value}")
            # Return a placeholder or cached value to break the cycle
            if uid_value in self.object_cache:
                return self.object_cache[uid_value]
            else:
                # Return a placeholder that we can replace later if needed
                return f"<Circular reference to UID {uid_value}>"

        # Use cached result if available
        if uid_value in self.object_cache:
            self.log_debug(f"Using cached result for UID {uid_value}")
            return self.object_cache[uid_value]

        # Mark as visited to detect cycles
        self.visited_objects.add(uid_value)

        try:
            # Get the raw object
            raw_obj = self.objects[uid_value]

            # Handle $null objects
            if raw_obj == '$null':
                result = None
            else:
                # Recursively unserialize
                result = self._unserialize_object(raw_obj)

                # Apply class-specific transformations
                result = self._apply_class_transformations(result)

            # Cache the result
            self.object_cache[uid_value] = result

            self.log_debug(f"Resolved UID {uid_value} to {type(result)}")
            return result

        finally:
            # Remove from visited set when done processing
            self.visited_objects.discard(uid_value)

    def _unserialize_dict(self, obj: Dict) -> Dict:
        """Unserialize a dictionary object."""
        result = {}

        for key, value in obj.items():
            # Skip the $class key for now, we'll handle it in transformations
            if key == '$class':
                result[key] = value
                continue

            try:
                result[key] = self._unserialize_object(value)
            except Exception as e:
                self.log_debug(f"Error unserializing dict key '{key}': {e}")
                # Include the problematic value as-is for debugging
                result[key] = f"<Error: {e}>"

        return result

    def _unserialize_list(self, obj: List) -> List:
        """Unserialize a list object."""
        result = []

        for i, item in enumerate(obj):
            try:
                result.append(self._unserialize_object(item))
            except Exception as e:
                self.log_debug(f"Error unserializing list item {i}: {e}")
                # Include the problematic value as-is for debugging
                result.append(f"<Error: {e}>")

        return result

    def _apply_class_transformations(self, obj: Any) -> Any:
        """Apply class-specific transformations to convert Cocoa objects to Python equivalents."""
        if not isinstance(obj, dict) or '$class' not in obj:
            return obj

        class_info = obj.get('$class', {})
        if not isinstance(class_info, dict):
            return obj

        classes = class_info.get('$classes', [])
        if not isinstance(classes, list):
            return obj

        self.log_debug(f"Applying transformations for classes: {classes}")

        try:
            # NSArray
            if 'NSArray' in classes or 'NSMutableArray' in classes:
                if 'NS.objects' in obj:
                    return obj['NS.objects']

            # NSDictionary
            elif any(cls in classes for cls in ['NSDictionary', 'NSMutableDictionary']):
                if 'NS.keys' in obj and 'NS.objects' in obj:
                    keys = obj['NS.keys']
                    values = obj['NS.objects']
                    if len(keys) == len(values):
                        return dict(zip(keys, values))

            # NSString
            elif any(cls in classes for cls in ['NSString', 'NSMutableString']):
                if 'NS.string' in obj:
                    return obj['NS.string']

            # NSData
            elif any(cls in classes for cls in ['NSData', 'NSMutableData']):
                if 'NS.data' in obj:
                    return obj['NS.data']

            # NSDate
            elif 'NSDate' in classes:
                if 'NS.time' in obj:
                    # NSDate uses seconds since 2001-01-01 00:00:00 UTC
                    apple_epoch = datetime.datetime(2001, 1, 1, tzinfo=datetime.timezone.utc)
                    timestamp = apple_epoch.timestamp() + obj['NS.time']
                    return datetime.datetime.fromtimestamp(timestamp, datetime.timezone.utc)

            # NSURL
            elif 'NSURL' in classes:
                if 'NS.string' in obj:
                    return obj['NS.string']  # Return URL as string

            # NSNumber (various numeric types)
            elif any(cls in classes for cls in ['NSNumber', 'NSDecimalNumber']):
                # Try different number representations
                for key in ['NS.intval', 'NS.dblval', 'NS.floatval', 'NS.boolval']:
                    if key in obj:
                        return obj[key]

        except Exception as e:
            self.log_debug(f"Error applying class transformations: {e}")

        # Remove $class key from result if transformation was applied
        result = obj.copy()
        if '$class' in result:
            del result['$class']

        return result


# Convenience functions to match the original API
def unserializeNSKeyedArchiver(plist_data: Union[str, bytes, pathlib.Path, Dict],
                              removeClassName: bool = True,
                              simplify: bool = True,
                              max_depth: int = 1000,
                              debug: bool = False) -> Any:
    """
    Convenience function that matches the original API.

    Args:
        plist_data: Input plist data in various formats
        removeClassName: Legacy parameter (ignored, classes are always processed)
        simplify: Legacy parameter (ignored, simplification is always applied)
        max_depth: Maximum recursion depth
        debug: Enable debug logging

    Returns:
        Unarchived Python object
    """
    unarchiver = NSKeyedUnarchiver(max_depth=max_depth, debug=debug)
    return unarchiver.unarchive(plist_data)


def unarchive(plist_data: Union[str, bytes, pathlib.Path, Dict], **kwargs) -> Any:
    """Alternative name for the unarchive function."""
    return unserializeNSKeyedArchiver(plist_data, **kwargs)


# Configure logging
def setup_logging(level=logging.INFO):
    """Setup logging for the module."""
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


if __name__ == '__main__':
    # Simple test/demo
    if len(sys.argv) > 1:
        setup_logging(logging.DEBUG)
        try:
            result = unserializeNSKeyedArchiver(sys.argv[1], debug=True)
            print("Successfully unarchived:")
            print(result)
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)
    else:
        print("Usage: python nskeyedunarchiver.py <plist_file>")
