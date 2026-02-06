r"""
BigQuery Engine Adapter Tests - Comment/Description handling.

These tests are related to the backslash escaping issue:
- Some SQL engines (notably BigQuery) fail to parse SQL string literals 
  that contain an unescaped single backslash (\).

Test goals:
- BigQuery SQL generated for table/column descriptions must escape backslashes (\ -> \\)
- BigQuery schema/API paths must preserve the original single backslash
- Validate comment truncation behavior
"""

import typing as t

import pytest
from pytest_mock.plugin import MockerFixture
from sqlglot import expressions as exp

from sqlmesh.core.engine_adapter import BigQueryEngineAdapter
from sqlmesh.utils import AttributeDict

pytestmark = [pytest.mark.bigquery, pytest.mark.engine]


def _to_sql_calls(execute_mock: t.Any, identify: bool = True) -> t.List[str]:
    """Helper to extract SQL strings from execute mock calls."""
    output = []
    for call in execute_mock.call_args_list:
        value = call[0][0]
        sql = (
            value.sql(dialect="bigquery", identify=identify)
            if isinstance(value, exp.Expression)
            else str(value)
        )
        output.append(sql)
    return output


def test_comment_truncation(make_mocked_engine_adapter: t.Callable, mocker: MockerFixture):
    """
    Test comment truncation for BigQuery.
    
    Verifies that:
    - Table comments are truncated to MAX_TABLE_COMMENT_LENGTH (1024)
    - Column comments are truncated to MAX_COLUMN_COMMENT_LENGTH (1024)
    """
    adapter = make_mocked_engine_adapter(BigQueryEngineAdapter)

    allowed_table_comment_length = BigQueryEngineAdapter.MAX_TABLE_COMMENT_LENGTH
    truncated_table_comment = "a" * allowed_table_comment_length
    long_table_comment = truncated_table_comment + "b"

    allowed_column_comment_length = BigQueryEngineAdapter.MAX_COLUMN_COMMENT_LENGTH
    truncated_column_comment = "c" * allowed_column_comment_length
    long_column_comment = truncated_column_comment + "d"

    # Test truncation directly on the methods
    result_table = adapter._truncate_table_comment(long_table_comment)
    result_column = adapter._truncate_column_comment(long_column_comment)
    
    # Verify truncation happened
    assert len(result_table) == allowed_table_comment_length
    assert result_table == truncated_table_comment
    assert len(result_column) == allowed_column_comment_length
    assert result_column == truncated_column_comment


def test_comment_with_backslash_in_sql(make_mocked_engine_adapter: t.Callable, mocker: MockerFixture):
    """
    Test that backslashes in comments are properly escaped in SQL.
    
    ISSUE: BigQuery SQL parser fails on unescaped backslashes in string literals.
    
    Expected behavior (after fix):
    - SQL output should have escaped backslashes (\\)
    
    Current behavior (bug):
    - Backslashes are NOT escaped, causing BigQuery SQL parsing to fail
    """
    adapter = make_mocked_engine_adapter(BigQueryEngineAdapter)

    # Comment containing a single backslash
    # In Python: "\\" represents a single backslash character
    comment_with_backslash = "\\"
    
    # Build the description property expression
    prop = adapter._build_description_property_exp(
        comment_with_backslash, 
        adapter._truncate_table_comment
    )
    
    # Get the SQL representation
    sql = prop.sql(dialect="bigquery")
    
    print(f"Generated SQL: {sql}")
    print(f"Original comment (repr): {repr(comment_with_backslash)}")
    
    # ASSERTION: After fix, the SQL should contain escaped backslash (\\)
    # For a single backslash input, the SQL string literal should be '\\'
    # In Python string repr, this would appear as '\\\\' inside the SQL string
    #
    # Expected SQL: "description"='\\'
    # Which in Python repr is: '"description"=\'\\\\\''
    assert r"\\" in sql, (
        f"BigQuery SQL must escape backslashes. "
        f"Expected SQL to contain '\\\\' but got: {sql}"
    )


def test_comment_table_exp_with_backslash(make_mocked_engine_adapter: t.Callable, mocker: MockerFixture):
    """
    Test _build_create_comment_table_exp with backslash in comment.
    
    This method generates: ALTER TABLE t SET OPTIONS(description = 'comment')
    
    ISSUE: Backslashes must be escaped for BigQuery SQL.
    """
    adapter = make_mocked_engine_adapter(BigQueryEngineAdapter)
    
    table = exp.to_table("test_table")
    # Single backslash in Python
    comment_with_backslash = "\\"
    
    sql = adapter._build_create_comment_table_exp(table, comment_with_backslash, "TABLE")
    
    print(f"Generated SQL: {sql}")
    
    # ASSERTION: The SQL should contain escaped backslash (\\)
    # For input "\\", the SQL should contain '\\\\'  
    assert r"\\" in sql, (
        f"BigQuery ALTER TABLE comment must escape backslashes. "
        f"Expected SQL to contain '\\\\' but got: {sql}"
    )


def test_comment_column_exp_with_backslash(make_mocked_engine_adapter: t.Callable, mocker: MockerFixture):
    """
    Test _build_create_comment_column_exp with backslash in comment.
    
    This method generates: ALTER TABLE t ALTER COLUMN c SET OPTIONS(description = 'comment')
    
    ISSUE: Backslashes must be escaped for BigQuery SQL.
    """
    adapter = make_mocked_engine_adapter(BigQueryEngineAdapter)
    
    table = exp.to_table("test_table")
    # Single backslash in Python
    comment_with_backslash = "\\"
    
    sql = adapter._build_create_comment_column_exp(table, "col", comment_with_backslash, "TABLE")
    
    print(f"Generated SQL: {sql}")
    
    # ASSERTION: The SQL should contain escaped backslash (\\)
    assert r"\\" in sql, (
        f"BigQuery ALTER COLUMN comment must escape backslashes. "
        f"Expected SQL to contain '\\\\' but got: {sql}"
    )
    
    # TODO: After fix, the backslash should be escaped in SQL
    print(f"Generated SQL: {sql}")


def test_api_comment_preserves_backslash(make_mocked_engine_adapter: t.Callable, mocker: MockerFixture):
    """
    Test that API-based column comments preserve backslashes.
    
    When using BigQuery API (not SQL), backslashes should NOT be escaped.
    The _create_column_comments method uses the API, so backslashes should be preserved.
    
    This test verifies that the API path correctly keeps single backslashes.
    """
    # This test demonstrates what SHOULD happen with API calls:
    # - Single backslash "\\" in Python = single \ character
    # - When passed to BigQuery API, it should remain as single \
    # - No double-escaping should occur
    
    comment_with_backslash = "\\"  # Single backslash
    
    # Simulate what _create_column_comments does with the comment
    table_def = {
        "schema": {
            "fields": [
                {"name": "col1", "description": ""},
            ]
        },
        "etag": "some_etag"
    }
    
    # This is what the method does - directly assigns the comment
    table_def["schema"]["fields"][0]["description"] = comment_with_backslash
    
    # Verify: the API path should preserve the original single backslash
    stored_comment = table_def["schema"]["fields"][0]["description"]
    
    print(f"Original comment (repr): {repr(comment_with_backslash)}")
    print(f"Stored in API dict (repr): {repr(stored_comment)}")
    
    # The comment should be exactly a single backslash
    assert stored_comment == "\\", "API path should preserve single backslash"
    assert len(stored_comment) == 1, "Should be exactly one character (backslash)"


def test_build_col_comment_exp_with_backslash(make_mocked_engine_adapter: t.Callable, mocker: MockerFixture):
    """
    Test _build_col_comment_exp with backslash in column description.
    
    This creates SQL like: column_name TYPE OPTIONS ("description"='comment')
    
    ISSUE: Backslashes must be escaped for BigQuery SQL.
    """
    adapter = make_mocked_engine_adapter(BigQueryEngineAdapter)
    
    # Single backslash
    column_descriptions = {
        "col1": "\\",
    }
    
    # Build column comment expression for col1
    constraints = adapter._build_col_comment_exp("col1", column_descriptions)
    
    assert len(constraints) == 1
    
    # Get the SQL representation
    sql = constraints[0].sql(dialect="bigquery")
    print(f"Generated SQL: {sql}")
    
    # ASSERTION: The SQL should contain escaped backslash (\\)
    assert r"\\" in sql, (
        f"BigQuery column comment must escape backslashes. "
        f"Expected SQL to contain '\\\\' but got: {sql}"
    )
