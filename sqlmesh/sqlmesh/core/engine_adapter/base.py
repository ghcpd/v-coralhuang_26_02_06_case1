r"""
Base Engine Adapter - Comment/Description handling code.

This file contains only the base adapter code relevant to the backslash escaping issue.

ISSUE: Some SQL engines (notably BigQuery) fail to parse SQL string literals 
that contain an unescaped single backslash (\).

The base EngineAdapter provides default implementations for comment handling that
different engine adapters can override.
"""

from __future__ import annotations

import typing as t

from sqlglot import exp

if t.TYPE_CHECKING:
    from sqlmesh.core._typing import TableName


class EngineAdapter:
    """
    Base Engine Adapter - showing only comment/description handling methods.
    
    This is the base class that other engine adapters (BigQuery, Postgres, etc.) inherit from.
    It provides default implementations for comment handling.
    """

    DIALECT = ""
    MAX_TABLE_COMMENT_LENGTH: t.Optional[int] = None
    MAX_COLUMN_COMMENT_LENGTH: t.Optional[int] = None

    def __init__(
        self,
        register_comments: bool = False,
        **kwargs: t.Any,
    ):
        self.dialect = self.DIALECT
        self.register_comments = register_comments

    @property
    def comments_enabled(self) -> bool:
        """Check if comments are enabled for this adapter."""
        return self.register_comments

    def _truncate_comment(self, comment: str, length: t.Optional[int]) -> str:
        """Truncate a comment to the specified length."""
        return comment[:length] if length else comment

    def _truncate_table_comment(self, comment: str) -> str:
        """Truncate table comment to max allowed length."""
        return self._truncate_comment(comment, self.MAX_TABLE_COMMENT_LENGTH)

    def _truncate_column_comment(self, comment: str) -> str:
        """Truncate column comment to max allowed length."""
        return self._truncate_comment(comment, self.MAX_COLUMN_COMMENT_LENGTH)

    def _build_col_comment_exp(
        self, col_name: str, column_descriptions: t.Dict[str, str]
    ) -> t.List[exp.ColumnConstraint]:
        """
        Build column comment expression for use in CREATE TABLE.
        
        Default implementation creates: column_name TYPE COMMENT 'comment'
        
        Different engines override this for their specific syntax.
        For example, BigQuery uses: OPTIONS ("description"='comment')
        
        NOTE: The comment is embedded as a SQL string literal.
        If the comment contains backslashes, they may need to be escaped
        depending on the engine's SQL parser.
        """
        comment = column_descriptions.get(col_name, None)
        if comment:
            return [
                exp.ColumnConstraint(
                    kind=exp.CommentColumnConstraint(
                        this=exp.Literal.string(self._truncate_column_comment(comment))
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
        
        NOTE: The table_description is embedded as a SQL string literal.
        Different engines may have different escaping requirements.
        """
        properties: t.List[exp.Expression] = []

        if table_description:
            properties.append(
                exp.SchemaCommentProperty(
                    this=exp.Literal.string(self._truncate_table_comment(table_description))
                )
            )

        if properties:
            return exp.Properties(expressions=properties)
        return None

    def _build_create_comment_table_exp(
        self, table: exp.Table, table_comment: str, table_kind: str
    ) -> exp.Comment | str:
        """
        Build COMMENT ON TABLE statement.
        
        Default implementation creates standard SQL:
            COMMENT ON TABLE t IS 'comment'
        
        NOTE: The comment is embedded as a SQL string literal.
        Backslash handling depends on the specific engine.
        """
        return exp.Comment(
            this=table,
            kind=table_kind,
            expression=exp.Literal.string(self._truncate_table_comment(table_comment)),
        )

    def _create_table_comment(
        self, table_name: TableName, table_comment: str, table_kind: str = "TABLE"
    ) -> None:
        """
        Execute the statement to create a table comment.
        """
        table = exp.to_table(table_name)
        self.execute(self._build_create_comment_table_exp(table, table_comment, table_kind))

    def _build_create_comment_column_exp(
        self, table: exp.Table, column_name: str, column_comment: str, table_kind: str = "TABLE"
    ) -> exp.Comment | str:
        """
        Build COMMENT ON COLUMN statement.
        
        Default implementation creates standard SQL:
            COMMENT ON COLUMN t.c IS 'comment'
        
        NOTE: The comment is embedded as a SQL string literal.
        Backslash handling depends on the specific engine.
        """
        return exp.Comment(
            this=exp.column(column_name, *reversed(table.parts)),  # type: ignore
            kind="COLUMN",
            expression=exp.Literal.string(self._truncate_column_comment(column_comment)),
        )

    def _create_column_comments(
        self,
        table_name: TableName,
        column_comments: t.Dict[str, str],
        table_kind: str = "TABLE",
    ) -> None:
        """
        Execute statements to create column comments.
        """
        table = exp.to_table(table_name)
        for col, comment in column_comments.items():
            self.execute(self._build_create_comment_column_exp(table, col, comment, table_kind))

    def execute(self, sql: t.Union[str, exp.Expression]) -> None:
        """Execute SQL - placeholder for demonstration."""
        raise NotImplementedError("Placeholder - implemented in full adapter")


class EngineAdapterWithIndexSupport(EngineAdapter):
    """Engine adapter with index support."""
    SUPPORTS_INDEXES = True


def double_escape(s: str) -> str:
    """
    Replace backslashes with double backslashes.
    
    This function is used for escaping backslashes in SQL string literals
    for engines that require it (like BigQuery).
    
    Example:
        double_escape("path\\to\\file") -> "path\\\\to\\\\file"
    
    This is imported from sqlmesh.utils but shown here for context.
    """
    return s.replace("\\", "\\\\")
