@echo off
REM Test Runner Script for Predictive Crowd Intelligence (Windows)
REM Provides convenient commands for running different types of tests

setlocal enabledelayedexpansion

REM Function to print status messages
:print_status
echo [TEST] %~1
goto :eof

:print_success
echo [SUCCESS] %~1
goto :eof

:print_warning
echo [WARNING] %~1
goto :eof

:print_error
echo [ERROR] %~1
goto :eof

REM Function to check if we're in the correct directory
:check_directory
if not exist "app\main.py" (
    call :print_error "Please run this script from the backend directory"
    exit /b 1
)
goto :eof

REM Function to install test dependencies
:install_test_deps
call :print_status "Installing test dependencies..."
if exist "tests\requirements-test.txt" (
    pip install -r tests\requirements-test.txt
) else (
    pip install pytest pytest-asyncio pytest-cov httpx requests-mock
)
call :print_success "Test dependencies installed"
goto :eof

REM Function to run unit tests
:run_unit_tests
call :print_status "Running unit tests..."
pytest tests\test_models.py tests\test_services.py -v -m "not integration"
goto :eof

REM Function to run API tests
:run_api_tests
call :print_status "Running API tests..."
pytest tests\test_api_endpoints.py -v
goto :eof

REM Function to run integration tests
:run_integration_tests
call :print_status "Running integration tests..."
pytest tests\test_integration.py -v -m integration
goto :eof

REM Function to run all tests with coverage
:run_all_tests
call :print_status "Running all tests with coverage..."
pytest tests\ --cov=app --cov-report=term-missing --cov-report=html -v
goto :eof

REM Function to run specific test
:run_specific_test
if "%~1"=="" (
    call :print_error "Please specify a test file or pattern"
    exit /b 1
)
call :print_status "Running specific test: %~1"
pytest "%~1" -v
goto :eof

REM Function to run marked tests
:run_marked_tests
if "%~1"=="" (
    call :print_error "Please specify a test marker (unit, integration, api, slow, etc.)"
    exit /b 1
)
call :print_status "Running tests with marker: %~1"
pytest -m "%~1" -v
goto :eof

REM Function to generate coverage report
:generate_coverage
call :print_status "Generating coverage report..."
pytest tests\ --cov=app --cov-report=html --cov-report=term
call :print_success "Coverage report generated in htmlcov\"
goto :eof

REM Function to run smoke tests
:run_smoke_tests
call :print_status "Running smoke tests..."
pytest tests\test_api_endpoints.py::TestHealthEndpoints -v
goto :eof

REM Function to clean test artifacts
:clean_test_artifacts
call :print_status "Cleaning test artifacts..."
if exist ".pytest_cache" rmdir /s /q ".pytest_cache"
if exist "htmlcov" rmdir /s /q "htmlcov"
if exist ".coverage" del ".coverage"
if exist "coverage.xml" del "coverage.xml"
for /d /r . %%d in ("__pycache__") do @if exist "%%d" rmdir /s /q "%%d"
call :print_success "Test artifacts cleaned"
goto :eof

REM Function to validate test environment
:validate_test_env
call :print_status "Validating test environment..."

REM Check Python version
python --version >nul 2>&1
if errorlevel 1 (
    call :print_error "Python not found"
    exit /b 1
)

for /f "delims=" %%i in ('python --version 2^>^&1') do set python_version=%%i
call :print_status "Python version: !python_version!"

REM Check pytest installation
pytest --version >nul 2>&1
if errorlevel 1 (
    call :print_error "Pytest not installed"
    exit /b 1
)

for /f "delims=" %%i in ('pytest --version 2^>^&1') do set pytest_version=%%i
call :print_status "Pytest version: !pytest_version!"

REM Check if FastAPI is available
python -c "import fastapi" >nul 2>&1
if errorlevel 1 (
    call :print_error "FastAPI not available"
    exit /b 1
)

call :print_success "Test environment validated"
goto :eof

REM Function to show help
:show_help
echo Test Runner for Predictive Crowd Intelligence (Windows)
echo.
echo Usage: %~n0 [command] [options]
echo.
echo Commands:
echo   install-deps          Install test dependencies
echo   unit                  Run unit tests only
echo   api                   Run API tests only
echo   integration          Run integration tests only
echo   all                   Run all tests with coverage
echo   specific ^<pattern^>    Run specific test file or pattern
echo   marked ^<marker^>       Run tests with specific marker
echo   coverage             Generate coverage report
echo   clean                Clean test artifacts
echo   smoke                Run smoke tests (quick validation)
echo   validate             Validate test environment
echo   help                 Show this help message
echo.
echo Examples:
echo   %~n0 all                     # Run all tests
echo   %~n0 unit                    # Run unit tests only
echo   %~n0 marked integration      # Run integration tests
echo   %~n0 specific test_api.py    # Run specific test file
goto :eof

REM Main script logic
call :check_directory

if "%~1"=="" goto show_help
if "%~1"=="help" goto show_help

if "%~1"=="install-deps" call :install_test_deps
if "%~1"=="unit" call :run_unit_tests
if "%~1"=="api" call :run_api_tests
if "%~1"=="integration" call :run_integration_tests
if "%~1"=="all" call :run_all_tests
if "%~1"=="specific" call :run_specific_test "%~2"
if "%~1"=="marked" call :run_marked_tests "%~2"
if "%~1"=="coverage" call :generate_coverage
if "%~1"=="clean" call :clean_test_artifacts
if "%~1"=="smoke" call :run_smoke_tests
if "%~1"=="validate" call :validate_test_env

if "%~1"=="install-deps" goto end
if "%~1"=="unit" goto end
if "%~1"=="api" goto end
if "%~1"=="integration" goto end
if "%~1"=="all" goto end
if "%~1"=="specific" goto end
if "%~1"=="marked" goto end
if "%~1"=="coverage" goto end
if "%~1"=="clean" goto end
if "%~1"=="smoke" goto end
if "%~1"=="validate" goto end

call :show_help

:end