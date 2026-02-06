# BigQuery Backslash Escaping Fix

## Problem

Some SQL engines (notably BigQuery) fail to parse SQL string literals that contain an unescaped single backslash (`\`). In the current codebase, table and column comments/descriptions may be embedded directly into SQL string literals when generating DDL. If those comments contain a backslash, the generated SQL becomes invalid.

## Solution

Modified the BigQuery engine adapter to escape backslashes in SQL string literals while preserving the original behavior for API calls and other engines.

### Changes Made

1. **Import `double_escape` utility**: Added import of the existing `double_escape` function from `sqlmesh.utils`.

2. **Modified `_build_description_property_exp`**: Applied `double_escape` to the description before creating the SQL literal. This affects SQL generation for table and column descriptions in CREATE TABLE statements.

3. **Modified `_build_create_comment_table_exp`**: Applied `double_escape` to the table comment in the ALTER TABLE statement.

4. **Modified `_build_create_comment_column_exp`**: Applied `double_escape` to the column comment in the ALTER TABLE ALTER COLUMN statement.

### Behavior by Engine

- **BigQuery SQL Generation**: Backslashes are escaped (`\` → `\\`) in all SQL string literals containing comments/descriptions.
- **BigQuery API Calls**: Comments are preserved as-is (single backslash remains single backslash) since the API doesn't require SQL escaping.
- **Other Engines (e.g., Postgres)**: No changes - existing behavior is maintained (single backslash remains single backslash).

### Files Modified

- `sqlmesh/core/engine_adapter/bigquery.py`: Added backslash escaping for SQL generation

### Tests

All existing tests pass:
- BigQuery tests now correctly expect escaped backslashes in SQL output
- Postgres tests continue to pass with unescaped backslashes
- API-based comment handling preserves original backslashes