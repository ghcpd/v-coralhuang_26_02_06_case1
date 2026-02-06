"""
Pytest Configuration - Fixtures for engine adapter testing.

Contains only the fixtures needed for comment/description handling tests.
"""

from __future__ import annotations

import typing as t
from unittest import mock

import pytest
from pytest_mock.plugin import MockerFixture

from sqlmesh.core.engine_adapter.base import EngineAdapter

T = t.TypeVar("T", bound=EngineAdapter)


@pytest.fixture
def make_mocked_engine_adapter(mocker: MockerFixture) -> t.Callable:
    """
    Fixture to create a mocked engine adapter for testing.
    
    Returns a function that creates an instance of the specified adapter class
    with mocked connection and cursor.
    """
    def _make_function(
        klass: t.Type[T], dialect: t.Optional[str] = None, register_comments: bool = True
    ) -> T:
        connection_mock = mocker.NonCallableMock()
        cursor_mock = mocker.Mock()
        connection_mock.cursor.return_value = cursor_mock
        cursor_mock.connection.return_value = connection_mock
        
        # Create adapter with minimal required params
        adapter = klass.__new__(klass)
        adapter.dialect = dialect or klass.DIALECT
        adapter.register_comments = register_comments
        
        return adapter

    return _make_function
