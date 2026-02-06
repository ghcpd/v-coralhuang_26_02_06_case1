@echo off
REM One-click test runner for Windows
REM Installs minimal test dependencies and runs pytest for BigQuery and Postgres tests

SETLOCAL ENABLEDELAYEDEXPANSION

REM If requirements.txt exists, install it, otherwise install minimal deps
IF EXIST requirements.txt (
    echo Installing from requirements.txt...
    python -m pip install -r requirements.txt
) ELSE (
    echo Installing minimal test dependencies: pytest, pytest-mock, sqlglot
    python -m pip install pytest pytest-mock sqlglot
)

echo Running BigQuery tests...
python -m pytest sqlmesh/tests/core/engine_adapter/test_bigquery.py -q || (
    echo BigQuery tests failed.
    exit /b 1
)

echo Running Postgres tests...
python -m pytest sqlmesh/tests/core/engine_adapter/test_postgres.py -q || (
    echo Postgres tests failed.
    exit /b 1
)

echo All tests passed.
ENDLOCAL
