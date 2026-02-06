"""
SQLMesh - Stripped down for backslash escaping issue.

ISSUE: Some SQL engines (notably BigQuery) fail to parse SQL string literals 
that contain an unescaped single backslash (\).

In the current codebase, table and column comments/descriptions may be embedded 
directly into SQL string literals when generating DDL. If those comments contain 
a backslash, the generated SQL can become invalid.

Goals:
- BigQuery SQL generated for table/column descriptions must escape backslashes (\ -> \\)
- BigQuery schema/API paths must preserve the original single backslash
- Other engines (e.g., Postgres) must keep existing behavior
"""

from sqlmesh.core import engine_adapter
from sqlmesh.utils import double_escape

__all__ = ["engine_adapter", "double_escape"]
