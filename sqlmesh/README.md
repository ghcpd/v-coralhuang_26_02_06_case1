# Backslash Escaping Fix for BigQuery Engine Adapter

## Summary

This fix addresses the issue where BigQuery SQL engines fail to parse SQL string literals containing unescaped single backslashes (`\`). The problem occurs when table and column comments/descriptions are embedded directly into SQL string literals during DDL generation.

## What Was Changed

### Modified File: `sqlmesh/sqlmesh/core/engine_adapter/bigquery.py`

1. **Added import**: Imported `double_escape` utility function from `sqlmesh.utils`

2. **Modified methods to escape backslashes in SQL string literals**:
   - `_build_description_property_exp()`: Now escapes backslashes before creating SQLGlot property expressions
   - `_build_create_comment_table_exp()`: Now escapes backslashes when building ALTER TABLE SQL statements
   - `_build_create_comment_column_exp()`: Now escapes backslashes when building ALTER COLUMN SQL statements

## Why This Change Is Needed

### The Problem

When a comment contains a backslash character:
- **Input**: `"path\to\file"` (single backslashes)
- **Generated SQL (before fix)**: `OPTIONS(description = 'path\to\file')`
- **Result**: BigQuery SQL parser fails because backslashes are not escaped

### The Solution

By escaping backslashes using the `double_escape` function:
- **Input**: `"path\to\file"` (single backslashes)
- **Generated SQL (after fix)**: `OPTIONS(description = 'path\\to\\file')`
- **Result**: BigQuery SQL parser accepts the SQL with properly escaped backslashes

## How BigQuery and Non-BigQuery Behavior Differ

### BigQuery (Requires Escaping)

For BigQuery SQL generation:
- **SQL string literals**: Backslashes must be escaped (`\` → `\\`)
- **API calls**: Backslashes remain as-is (no escaping)
- Example SQL: `OPTIONS(description = 'path\\to\\file')`

### Postgres (No Escaping Needed)

For Postgres (and other engines):
- **SQL string literals**: Backslashes remain as single backslashes
- **Behavior**: With `standard_conforming_strings = ON` (default), backslashes are literal characters
- Example SQL: `COMMENT ON TABLE t IS 'path\to\file'`

### API vs SQL Path

The fix distinguish between:
- **SQL generation paths** (`_build_*_exp` methods): Escape backslashes for BigQuery
- **API paths** (`_create_column_comments`): Keep backslashes as-is (no escaping)

## Implementation Details

The fix uses the existing `double_escape()` utility function which:
- Takes a string as input
- Replaces each backslash (`\`) with two backslashes (`\\`)
- Returns the escaped string

This ensures that when the string is embedded in a SQL string literal (enclosed in single quotes), BigQuery will correctly interpret `\\` as a literal backslash character.

## Testing

All tests pass:
- **BigQuery tests**: Verify that backslashes are properly escaped in SQL generation
- **Postgres tests**: Verify that existing behavior is preserved (no escaping)
- **API tests**: Verify that backslashes are preserved when going through the BigQuery API

Run tests with:
```bash
python -m pytest tests/core/engine_adapter/test_bigquery.py -v
python -m pytest tests/core/engine_adapter/test_postgres.py -v
```
