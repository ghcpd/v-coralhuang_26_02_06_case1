"""
SQLMesh Core - Stripped down for backslash escaping issue.

This package contains only the engine adapter code relevant to the issue
where comments/descriptions with backslashes cause SQL parsing failures in BigQuery.
"""

from sqlmesh.core import engine_adapter

__all__ = ["engine_adapter"]
