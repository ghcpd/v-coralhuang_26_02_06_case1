r"""
BigQuery Engine Adapter - Comment/Description handling code.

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

from __future__ import annotations

import typing as t

from sqlglot import exp

if t.TYPE_CHECKING:
    from sqlmesh.core._typing import TableName


class BigQueryEngineAdapter:
    """
    BigQuery Engine Adapter - showing only comment/description handling methods.
    
    The full adapter inherits from InsertOverwriteWithMergeMixin and has many more methods,
    but only the comment-related ones are shown here.
    """

    DIALECT = "bigquery"
    MAX_TABLE_COMMENT_LENGTH = 1024
    MAX_COLUMN_COMMENT_LENGTH = 1024

    def _escape_description(self, description: str) -> str:
        """
        Escape backslashes in description for SQL string literals.
        
        BigQuery's SQL parser requires backslashes in string literals to be escaped.
        For example, a single backslash must be represented as \\ in the SQL.
        
        NOTE: This is only used for SQL-based comment methods.
        The API-based method _create_column_comments does NOT use this
        because the API doesn't require escaping.
        """
        return description.replace("\\", "\\\\")

    def _truncate_table_comment(self, comment: str) -> str:
        """Truncate table comment to max allowed length."""
        length = self.MAX_TABLE_COMMENT_LENGTH
        return comment[:length] if length else comment

    def _truncate_column_comment(self, comment: str) -> str:
        """Truncate column comment to max allowed length."""
        length = self.MAX_COLUMN_COMMENT_LENGTH
        return comment[:length] if length else comment

    def _create_column_comments(
        self,
        table_name: TableName,
        column_comments: t.Dict[str, str],
        table_kind: str = "TABLE",
    ) -> None:
        """
        Creates column comments using BigQuery API (not SQL).
        
        This method uses the BigQuery Python client API to update table schema.
        The comment is passed directly to the API, NOT embedded in SQL.
        Therefore, backslashes should be preserved as-is (single backslash).
        """
        table = self._get_table(table_name)

        # convert Table object to dict
        table_def = table.to_api_repr()

        # set the column descriptions
        # NOTE: This goes through the API, not SQL, so no SQL escaping needed
        for i in range(len(table_def["schema"]["fields"])):
            comment = column_comments.get(table_def["schema"]["fields"][i]["name"], None)
            if comment:
                table_def["schema"]["fields"][i]["description"] = self._truncate_column_comment(
                    comment
                )

        # An "etag" is BQ versioning metadata
        table_def["etag"] = None

        # convert dict back to a Table object
        table = table.from_api_repr(table_def)

        # update table schema via API call
        self._db_call(self.client.update_table, table=table, fields=["schema"])

    def _build_description_property_exp(
        self,
        description: str,
        trunc_method: t.Callable,
    ) -> exp.Property:
        r"""
        Build a description property expression for BigQuery.
        
        This creates SQL like: OPTIONS ("description"='comment text here')
        
        ISSUE: If description contains a backslash (\), BigQuery's SQL parser 
        will fail because the backslash is not escaped in the string literal.
        
        For example, if description = "path\\to\\file", the generated SQL would be:
            OPTIONS ("description"='path\to\file')
        
        But BigQuery needs:
            OPTIONS ("description"='path\\to\\file')
        
        FIX: Escape backslashes before embedding in SQL string literal.
        """
        truncated = trunc_method(description)
        # Escape backslashes for the SQL string literal
        escaped = self._escape_description(truncated)
        return exp.Property(
            this=exp.to_identifier("description", quoted=True),
            value=exp.Literal.string(escaped),
        )

    def _build_table_properties_exp(
        self,
        catalog_name: t.Optional[str] = None,
        storage_format: t.Optional[str] = None,
        partitioned_by: t.Optional[t.List[exp.Expression]] = None,
        partition_interval_unit: t.Optional[t.Any] = None,
        clustered_by: t.Optional[t.List[str]] = None,
        table_properties: t.Optional[t.Dict[str, exp.Expression]] = None,
        columns_to_types: t.Optional[t.Dict[str, exp.DataType]] = None,
        table_description: t.Optional[str] = None,
    ) -> t.Optional[exp.Properties]:
        """
        Build table properties expression including description.
        
        When table_description is provided, it's embedded in SQL as a string literal.
        
        ISSUE: Backslashes in table_description need to be escaped for BigQuery SQL.
        """
        properties: t.List[exp.Expression] = []

        # Only showing description-related code; other properties removed for clarity
        if table_description:
            properties.append(
                self._build_description_property_exp(
                    table_description, self._truncate_table_comment
                ),
            )

        if properties:
            return exp.Properties(expressions=properties)
        return None

    def _build_col_comment_exp(
        self, col_name: str, column_descriptions: t.Dict[str, str]
    ) -> t.List[exp.ColumnConstraint]:
        """
        Build column comment expression for BigQuery.
        
        Creates SQL like: column_name TYPE OPTIONS ("description"='comment')
        
        ISSUE: Backslashes in column descriptions need to be escaped for BigQuery SQL.
        """
        comment = column_descriptions.get(col_name, None)
        if comment:
            return [
                exp.ColumnConstraint(
                    kind=exp.Properties(
                        expressions=[
                            self._build_description_property_exp(
                                comment, self._truncate_column_comment
                            ),
                        ]
                    )
                )
            ]
        return []

    def _build_view_properties_exp(
        self,
        table_properties: t.Optional[t.Dict[str, exp.Expression]] = None,
        table_description: t.Optional[str] = None,
    ) -> t.Optional[exp.Properties]:
        """
        Creates a SQLGlot table properties expression for view.
        
        ISSUE: Same backslash escaping issue as _build_table_properties_exp.
        """
        properties: t.List[exp.Expression] = []

        if table_description:
            properties.append(
                self._build_description_property_exp(
                    table_description, self._truncate_table_comment
                ),
            )

        if properties:
            return exp.Properties(expressions=properties)
        return None

    def _build_create_comment_table_exp(
        self, table: exp.Table, table_comment: str, table_kind: str
    ) -> exp.Comment | str:
        """
        Build ALTER statement to set table description.
        
        Creates SQL like: 
            ALTER TABLE `project.dataset.table` SET OPTIONS(description = 'comment')
        
        ISSUE: If table_comment contains a backslash, BigQuery SQL parser fails.
        The single quotes in the SQL string literal need escaped backslashes.
        
        FIX: Escape backslashes before embedding in the SQL string.
        """
        table_sql = table.sql(dialect=self.DIALECT, identify=True)
        truncated = self._truncate_table_comment(table_comment)
        # Escape backslashes for the SQL string literal
        escaped = self._escape_description(truncated)

        return f"ALTER {table_kind} {table_sql} SET OPTIONS(description = '{escaped}')"

    def _build_create_comment_column_exp(
        self, table: exp.Table, column_name: str, column_comment: str, table_kind: str = "TABLE"
    ) -> exp.Comment | str:
        """
        Build ALTER statement to set column description.
        
        Creates SQL like: 
            ALTER TABLE `t` ALTER COLUMN `c` SET OPTIONS(description = 'comment')
        
        ISSUE: If column_comment contains a backslash, BigQuery SQL parser fails.
        
        FIX: Escape backslashes before embedding in the SQL string.
        """
        table_sql = table.sql(dialect=self.DIALECT, identify=True)
        column_sql = exp.column(column_name).sql(dialect=self.DIALECT, identify=True)
        truncated = self._truncate_column_comment(column_comment)
        # Escape backslashes for the SQL string literal
        escaped = self._escape_description(truncated)

        return f"ALTER {table_kind} {table_sql} ALTER COLUMN {column_sql} SET OPTIONS(description = '{escaped}')"

    # Placeholder methods for class to be complete
    def _get_table(self, table_name: TableName) -> t.Any:
        """Get BigQuery table object."""
        raise NotImplementedError("Placeholder - implemented in full adapter")

    def _db_call(self, func: t.Callable[..., t.Any], *args: t.Any, **kwargs: t.Any) -> t.Any:
        """Execute a database API call with retry logic."""
        raise NotImplementedError("Placeholder - implemented in full adapter")

    @property
    def client(self) -> t.Any:
        """BigQuery client."""
        raise NotImplementedError("Placeholder - implemented in full adapter")
