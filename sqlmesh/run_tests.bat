@echo off
REM run_tests.bat - Windows batch script to run BigQuery and Postgres tests
REM
REM This script:
REM   1. Checks if pytest is installed (installs if needed)
REM   2. Runs BigQuery engine adapter tests
REM   3. Runs Postgres engine adapter tests
REM   4. Reports final results

setlocal enabledelayedexpansion
cd /d "%~dp0"

echo.
echo ===============================================
echo BigQuery Backslash Escaping - Test Runner
echo ===============================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    exit /b 1
)

REM Check if pytest is installed, install if missing
echo Checking for pytest...
python -m pytest --version >nul 2>&1
if errorlevel 1 (
    echo pytest not found. Installing pytest...
    python -m pip install pytest pytest-mock -q
    if errorlevel 1 (
        echo ERROR: Failed to install pytest
        exit /b 1
    )
    echo pytest installed successfully
) else (
    echo pytest already installed
)

REM Check if sqlglot is installed (dependency)
echo Checking for sqlglot...
python -m pip show sqlglot >nul 2>&1
if errorlevel 1 (
    echo sqlglot not found. Installing sqlglot...
    python -m pip install sqlglot -q
    if errorlevel 1 (
        echo ERROR: Failed to install sqlglot
        exit /b 1
    )
    echo sqlglot installed successfully
) else (
    echo sqlglot already installed
)

echo.
echo ===============================================
echo Running BigQuery Tests
echo ===============================================
python -m pytest tests/core/engine_adapter/test_bigquery.py -v
set BIGQUERY_RESULT=!errorlevel!

echo.
echo ===============================================
echo Running Postgres Tests
echo ===============================================
python -m pytest tests/core/engine_adapter/test_postgres.py -v
set POSTGRES_RESULT=!errorlevel!

REM Report summary
echo.
echo ===============================================
echo Test Summary
echo ===============================================

if !BIGQUERY_RESULT! equ 0 (
    echo [PASS] BigQuery tests
) else (
    echo [FAIL] BigQuery tests
)

if !POSTGRES_RESULT! equ 0 (
    echo [PASS] Postgres tests
) else (
    echo [FAIL] Postgres tests
)

if !BIGQUERY_RESULT! equ 0 if !POSTGRES_RESULT! equ 0 (
    echo.
    echo All tests passed!
    echo.
    exit /b 0
) else (
    echo.
    echo Some tests failed. See output above for details.
    echo.
    exit /b 1
)
