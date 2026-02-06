@echo off
REM Windows one-click test script for backslash escaping fix
REM
REM This script:
REM 1. Runs BigQuery tests to verify backslash escaping
REM 2. Runs Postgres tests to verify no regression

echo =============================================
echo Backslash Escaping Tests for BigQuery
echo =============================================
echo.

REM Change to the correct directory
cd /d "%~dp0"

REM Run BigQuery tests
echo Running BigQuery tests (backslash escaping)...
echo -----------------------------------------------
python -m pytest tests/core/engine_adapter/test_bigquery.py -v
if %ERRORLEVEL% neq 0 (
    echo BigQuery tests failed!
    pause
    exit /b 1
)
echo.

REM Run Postgres tests
echo Running Postgres tests (no regression)...
echo ------------------------------------------
python -m pytest tests/core/engine_adapter/test_postgres.py -v
if %ERRORLEVEL% neq 0 (
    echo Postgres tests failed!
    pause
    exit /b 1
)
echo.

echo =============================================
echo All tests passed successfully!
echo =============================================
pause
