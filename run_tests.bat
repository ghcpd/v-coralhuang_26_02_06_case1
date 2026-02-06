@echo off
REM Windows batch script to run the backslash escaping tests
REM This script installs dependencies if needed and runs the relevant pytest tests

echo Setting up environment...

REM Check if we're in the right directory
if not exist "sqlmesh" (
    echo Error: sqlmesh directory not found. Please run this script from the project root.
    pause
    exit /b 1
)

cd sqlmesh

REM Install dependencies if requirements.txt exists
if exist "requirements.txt" (
    echo Installing dependencies...
    pip install -r requirements.txt
) else (
    echo No requirements.txt found, assuming dependencies are already installed.
)

REM Run the tests
echo Running BigQuery tests...
python -m pytest tests/core/engine_adapter/test_bigquery.py -v

echo.
echo Running Postgres tests...
python -m pytest tests/core/engine_adapter/test_postgres.py -v

echo.
echo Test run complete!
pause