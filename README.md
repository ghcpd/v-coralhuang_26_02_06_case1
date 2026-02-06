What changed

- Modified the BigQuery engine adapter to escape backslashes when embedding table/column descriptions into SQL string literals.
- The BigQuery API paths that set schema/field descriptions (via the client API) still receive the original unescaped strings.

Why this change

Some SQL engines (notably BigQuery) fail to parse SQL string literals that contain an unescaped single backslash (\). When descriptions/comments are embedded directly into DDL SQL, any single backslash can break the SQL. To avoid invalid SQL for BigQuery we must escape backslashes in SQL string literals while preserving the original values for API operations.

How behavior differs per engine

- BigQuery SQL (DDL and ALTER statements that embed descriptions): backslashes are doubled ("\\"), so SQL string literals are valid. This is applied where the adapter emits SQL text, e.g., OPTIONS(...) or ALTER ... SET OPTIONS(...).
- BigQuery API (client schema updates): descriptions are passed unchanged (single backslash preserved). The BigQuery adapter's API-path methods were left unchanged.
- Postgres and other engines: existing behavior is preserved (single backslash remains single backslash).

Files changed

- sqlmesh/sqlmesh/core/engine_adapter/bigquery.py: uses `double_escape` from `sqlmesh.utils` when building SQL string literals for descriptions.

Running tests (Windows)

Use the provided `run_tests.bat` to install minimal test deps and run the relevant tests.
