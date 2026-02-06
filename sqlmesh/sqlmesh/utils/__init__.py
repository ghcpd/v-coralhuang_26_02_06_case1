"""
SQLMesh Utilities - only showing the double_escape function relevant to the backslash issue.

ISSUE: Some SQL engines (notably BigQuery) fail to parse SQL string literals 
that contain an unescaped single backslash (\).
"""

from __future__ import annotations


def double_escape(s: str) -> str:
    """
    Replace backslashes with double backslashes.
    
    This function is used for escaping backslashes in SQL string literals
    for engines that require it (like BigQuery).
    
    Example:
        >>> double_escape("path\\to\\file")
        'path\\\\to\\\\file'
        
        >>> double_escape("no backslash here")
        'no backslash here'
        
        >>> double_escape("single\\backslash")
        'single\\\\backslash'
    
    This is particularly important for:
    - BigQuery SQL string literals where backslashes must be escaped
    - Table and column descriptions/comments embedded in DDL statements
    
    Note: When a comment goes through the BigQuery API (not SQL), 
    backslashes should NOT be escaped - they should remain as single backslashes.
    """
    return s.replace("\\", "\\\\")


# For convenience, you can also use this as a simple utility
class AttributeDict(dict):
    """A dictionary that allows attribute-style access."""
    __getattr__ = dict.get
