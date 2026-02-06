r"""
Postgres Engine Adapter - Comment/Description handling code.

This file shows the Postgres adapter's comment handling for comparison with BigQuery.

ISSUE: Some SQL engines (notably BigQuery) fail to parse SQL string literals 
that contain an unescaped single backslash (\).

Postgres behavior:
- With standard_conforming_strings = ON (default in modern Postgres):
  - Backslashes are literal characters, not escape characters
  - 'path\to\file' means literally path\to\file
- Postgres should keep existing behavior (single backslash remains single backslash)
"""

from __future__ import annotations

import typing as t

from sqlglot import exp

from sqlmesh.core.engine_adapter.base import EngineAdapter

if t.TYPE_CHECKING:
    from sqlmesh.core._typing import TableName


class PostgresEngineAdapter(EngineAdapter):
    """
    Postgres Engine Adapter - showing comment handling.
    
    Postgres uses standard SQL COMMENT statements:
    - COMMENT ON TABLE t IS 'comment'
    - COMMENT ON COLUMN t.c IS 'comment'
    
    Unlike BigQuery, Postgres does not require backslash escaping in string literals
    when standard_conforming_strings is ON (the default).
    """

    DIALECT = "postgres"

    # Postgres uses the default comment methods from EngineAdapter
    # which create standard SQL COMMENT statements
    
    # The base class _build_create_comment_table_exp creates:
    #   COMMENT ON TABLE t IS 'comment'
    
    # The base class _build_create_comment_column_exp creates:
    #   COMMENT ON COLUMN t.c IS 'comment'
    
    # No special escaping is needed for Postgres
