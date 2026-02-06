"""
Engine Adapters - Comment/Description handling.

This module contains engine adapters stripped down to show only the code
relevant to the backslash escaping issue in comments/descriptions.
"""

from sqlmesh.core.engine_adapter.base import EngineAdapter
from sqlmesh.core.engine_adapter.bigquery import BigQueryEngineAdapter
from sqlmesh.core.engine_adapter.postgres import PostgresEngineAdapter

__all__ = [
    "EngineAdapter",
    "BigQueryEngineAdapter", 
    "PostgresEngineAdapter",
]
