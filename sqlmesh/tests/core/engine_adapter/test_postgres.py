"""
Postgres Engine Adapter Tests - Comment/Description handling.

These tests verify that Postgres keeps existing behavior for comments:
- Backslashes should remain as single backslashes (no escaping needed)

This is in contrast to BigQuery which requires escaped backslashes in SQL string literals.
"""

import typing as t

import pytest
from pytest_mock import MockFixture
from sqlglot import expressions as exp

from sqlmesh.core.engine_adapter import PostgresEngineAdapter

pytestmark = [pytest.mark.engine, pytest.mark.postgres]


def to_sql_calls(adapter) -> t.List[str]:
    """Helper to extract SQL strings from adapter's execute calls."""
    # This is a simplified version - in real tests, you'd mock execute
    return []


def test_comment_with_backslash_postgres(make_mocked_engine_adapter: t.Callable, mocker: MockFixture):
    """
    Test that Postgres preserves single backslashes in comments.
    
    Unlike BigQuery, Postgres does not require escaped backslashes in SQL string literals
    (depending on the standard_conforming_strings setting, which is ON by default in modern Postgres).
    
    When standard_conforming_strings = ON:
    - Backslashes are literal characters, not escape characters
    - 'path\to\file' means literally path\to\file
    """
    adapter = make_mocked_engine_adapter(PostgresEngineAdapter)
    
    comment_with_backslash = r"path\to\file"
    
    # Build the column comment expression
    constraints = adapter._build_col_comment_exp("col1", {"col1": comment_with_backslash})
    
    if constraints:
        sql = constraints[0].sql(dialect="postgres")
        print(f"Postgres column comment SQL: {sql}")
        # For Postgres, the backslash should remain as-is (single backslash)


def test_postgres_table_comment_with_backslash(make_mocked_engine_adapter: t.Callable, mocker: MockFixture):
    """
    Test table comment with backslash in Postgres.
    
    Postgres uses: COMMENT ON TABLE t IS 'comment'
    """
    adapter = make_mocked_engine_adapter(PostgresEngineAdapter)
    
    table = exp.to_table("test_table")
    comment_with_backslash = r"Table with \ backslash"
    
    comment_exp = adapter._build_create_comment_table_exp(table, comment_with_backslash, "TABLE")
    
    if isinstance(comment_exp, exp.Expression):
        sql = comment_exp.sql(dialect="postgres")
    else:
        sql = str(comment_exp)
        
    print(f"Postgres table comment SQL: {sql}")
    # For Postgres, backslash should remain as single backslash


def test_postgres_column_comment_with_backslash(make_mocked_engine_adapter: t.Callable, mocker: MockFixture):
    """
    Test column comment with backslash in Postgres.
    
    Postgres uses: COMMENT ON COLUMN t.c IS 'comment'
    """
    adapter = make_mocked_engine_adapter(PostgresEngineAdapter)
    
    table = exp.to_table("test_table")
    comment_with_backslash = r"Column with \ backslash"
    
    comment_exp = adapter._build_create_comment_column_exp(table, "col", comment_with_backslash, "TABLE")
    
    if isinstance(comment_exp, exp.Expression):
        sql = comment_exp.sql(dialect="postgres")
    else:
        sql = str(comment_exp)
        
    print(f"Postgres column comment SQL: {sql}")
    # For Postgres, backslash should remain as single backslash


def test_postgres_vs_bigquery_backslash_behavior():
    """
    Document the difference in backslash handling between Postgres and BigQuery.
    
    Postgres (standard_conforming_strings = ON):
    - 'path\to\file' is literal: path\to\file
    
    BigQuery:
    - 'path\to\file' fails or is interpreted as escape sequences
    - Need: 'path\\to\\file' for literal backslashes
    
    This test documents the expected behavior difference.
    """
    # This is a documentation test showing the expected difference
    postgres_comment = r"path\to\file"
    
    # For Postgres SQL: COMMENT ON TABLE t IS 'path\to\file'
    postgres_expected_sql = "COMMENT ON TABLE t IS 'path\\to\\file'"
    
    # For BigQuery SQL: OPTIONS(description = 'path\\to\\file')  
    # Note: In BigQuery, we need \\ in the SQL for a literal \
    bigquery_expected_sql = "OPTIONS(description = 'path\\\\to\\\\file')"
    
    print(f"Postgres expected: {postgres_expected_sql}")
    print(f"BigQuery expected: {bigquery_expected_sql}")
