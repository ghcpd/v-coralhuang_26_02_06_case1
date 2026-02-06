"""
Type definitions for SQLMesh core module.
"""

from __future__ import annotations

import typing as t

from sqlglot import exp

# TableName can be a string or a SQLGlot Table expression
TableName = t.Union[str, exp.Table]

# SchemaName can be a string or a SQLGlot Schema expression  
SchemaName = t.Union[str, exp.Table]
