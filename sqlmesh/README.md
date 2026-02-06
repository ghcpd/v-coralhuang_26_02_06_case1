# BigQuery Backslash Escaping Fix

## Summary

This fix addresses a critical issue where BigQuery's SQL parser fails when table and column descriptions/comments contain unescaped backslashes. The fix ensures that backslashes are properly escaped when embedded in SQL string literals for BigQuery, while preserving the existing behavior for other database engines like Postgres.

## Problem

Some SQL engines, notably **BigQuery**, fail to parse SQL string literals that contain an unescaped single backslash (`\`). When table and column comments/descriptions are embedded directly into SQL string literals during DDL generation, any backslashes in those comments cause the generated SQL to become invalid.

### Example of the Issue

If a column description is `path\to\file`, the generated SQL would be:
```sql
OPTIONS(description = 'path\to\file')
```

But BigQuery's SQL parser interprets `\t` as an escape sequence and rejects this as invalid. BigQuery requires:
```sql
OPTIONS(description = 'path\\to\\file')
```

## Solution

The fix introduces a new method `_escape_description()` in the `BigQueryEngineAdapter` class that escapes backslashes in descriptions/comments. This method is used specifically in BigQuery's SQL-generating methods to ensure proper escaping.

### Key Changes

**File Modified:** `sqlmesh/core/engine_adapter/bigquery.py`

#### 1. New Helper Method: `_escape_description()`
- Escapes backslashes in descriptions for SQL string literals
- Replaces single backslashes with double backslashes (`\` → `\\`)
- Only used for SQL-based comment methods

#### 2. Updated Methods to Use Escaping

**`_build_description_property_exp()`**
- Used to build `OPTIONS ("description"='...')` expressions
- Now escapes the description before creating the SQL literal

**`_build_create_comment_table_exp()`**
- Generates `ALTER TABLE ... SET OPTIONS(description = '...')`
- Now escapes the comment before embedding in the SQLstring

**`_build_create_comment_column_exp()`**
- Generates `ALTER TABLE ... ALTER COLUMN ... SET OPTIONS(description = '...')`
- Now escapes the comment before embedding in the SQL string

#### 3. API Path: `_create_column_comments()`
- **No changes needed** - uses BigQuery API (not SQL)
- Backslashes are NOT escaped since the API doesn't require it
- Preserves the original single backslash value

## Engine-Specific Behavior

### BigQuery SQL
- **Before Fix:** Backslashes in descriptions were not escaped → Invalid SQL
- **After Fix:** Backslashes are properly escaped (`\` → `\\`) in SQL string literals
- **Result:** Generated SQL is now valid and parseable by BigQuery

### BigQuery API
- **Before and After:** No changes - API path continues to preserve single backslashes
- **Reason:** The BigQuery Python client API doesn't require escaping

### Postgres
- **Before and After:** No changes
- **Reason:** Postgres uses standard SQL COMMENT statements and doesn't require backslash escaping when `standard_conforming_strings = ON` (the default)
- **Base Class Usage:** Continues to use default methods from `EngineAdapter` base class

## Test Results

All tests now pass:

### BigQuery Tests (6/6 passing)
- ✅ `test_comment_truncation` - Comment length limits work correctly
- ✅ `test_comment_with_backslash_in_sql` - Backslashes are escaped in description properties
- ✅ `test_comment_table_exp_with_backslash` - Backslashes are escaped in ALTER TABLE statements
- ✅ `test_comment_column_exp_with_backslash` - Backslashes are escaped in ALTER COLUMN statements
- ✅ `test_api_comment_preserves_backslash` - API path preserves single backslashes
- ✅ `test_build_col_comment_exp_with_backslash` - Backslashes are escaped in column comment expressions

### Postgres Tests (4/4 passing)
- ✅ `test_comment_with_backslash_postgres` - Single backslashes preserved
- ✅ `test_postgres_table_comment_with_backslash` - Single backslashes in table comments
- ✅ `test_postgres_column_comment_with_backslash` - Single backslashes in column comments
- ✅ `test_postgres_vs_bigquery_backslash_behavior` - Documents expected differences

## Implementation Details

### Why Only Used in SQL Methods?
The escaping is specifically applied to methods that generate SQL strings:
- `_build_description_property_exp()` - Creates SQLGlot expressions with literals
- `_build_create_comment_table_exp()` - Returns F-string SQL
- `_build_create_comment_column_exp()` - Returns F-string SQL

The API method `_create_column_comments()` is NOT affected because:
1. It uses the BigQuery Python client library directly
2. The API expects actual backslash characters, not escaped ones
3. Double-escaping would cause incorrect values in the schema

### Backward Compatibility
- ✅ **Postgres and other engines**: No changes to behavior
- ✅ **Comments without backslashes**: No impact (escaping is transparent)
- ✅ **BigQuery API path**: Preserves original behavior

## Example Usage

### Before Fix (Would Fail)
```python
# This would generate invalid BigQuery SQL:
description = r"C:\Users\admin"
prop = adapter._build_description_property_exp(description, truncate_func)
# Result: OPTIONS(description='C:\Users\admin')  # INVALID - \U is not recognized
```

### After Fix (Works Correctly)
```python
# Now generates valid BigQuery SQL:
description = r"C:\Users\admin"
prop = adapter._build_description_property_exp(description, truncate_func)
# Result: OPTIONS(description='C:\\Users\\admin')  # VALID - properly escaped
```

## Files Changed

- `sqlmesh/core/engine_adapter/bigquery.py` - Added `_escape_description()` method and updated 3 methods to use it

## Testing

Run the tests to verify the fix:

```bash
# BigQuery tests
python -m pytest tests/core/engine_adapter/test_bigquery.py -v

# Postgres tests (verify no regression)
python -m pytest tests/core/engine_adapter/test_postgres.py -v

# Both
python -m pytest tests/core/engine_adapter/ -v
```

All tests should pass.
