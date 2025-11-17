#!/bin/bash

# Test Runner Script for Predictive Crowd Intelligence
# Provides convenient commands for running different types of tests

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[TEST]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if we're in the correct directory
check_directory() {
    if [ ! -f "app/main.py" ]; then
        print_error "Please run this script from the backend directory"
        exit 1
    fi
}

# Function to check if virtual environment is activated
check_venv() {
    if [ -z "$VIRTUAL_ENV" ]; then
        print_warning "No virtual environment detected. Consider activating one."
    fi
}

# Function to install test dependencies
install_test_deps() {
    print_status "Installing test dependencies..."
    if [ -f "tests/requirements-test.txt" ]; then
        pip install -r tests/requirements-test.txt
    else
        pip install pytest pytest-asyncio pytest-cov httpx requests-mock
    fi
    print_success "Test dependencies installed"
}

# Function to run unit tests
run_unit_tests() {
    print_status "Running unit tests..."
    pytest tests/test_models.py tests/test_services.py -v -m "not integration"
}

# Function to run API tests
run_api_tests() {
    print_status "Running API tests..."
    pytest tests/test_api_endpoints.py -v
}

# Function to run integration tests
run_integration_tests() {
    print_status "Running integration tests..."
    pytest tests/test_integration.py -v -m integration
}

# Function to run all tests with coverage
run_all_tests() {
    print_status "Running all tests with coverage..."
    pytest tests/ --cov=app --cov-report=term-missing --cov-report=html -v
}

# Function to run specific test file
run_specific_test() {
    if [ -z "$1" ]; then
        print_error "Please specify a test file or pattern"
        exit 1
    fi
    print_status "Running specific test: $1"
    pytest "$1" -v
}

# Function to run tests with different markers
run_marked_tests() {
    local marker="$1"
    if [ -z "$marker" ]; then
        print_error "Please specify a test marker (unit, integration, api, slow, etc.)"
        exit 1
    fi
    print_status "Running tests with marker: $marker"
    pytest -m "$marker" -v
}

# Function to run performance tests
run_performance_tests() {
    print_status "Running performance tests..."
    pytest tests/ -m "not slow" --benchmark-only
}

# Function to run tests in parallel
run_parallel_tests() {
    local workers="${1:-auto}"
    print_status "Running tests in parallel with $workers workers..."
    pytest tests/ -n "$workers" --dist=loadfile
}

# Function to generate coverage report
generate_coverage() {
    print_status "Generating coverage report..."
    pytest tests/ --cov=app --cov-report=html --cov-report=term
    print_success "Coverage report generated in htmlcov/"
}

# Function to run linting on test files
lint_tests() {
    print_status "Linting test files..."
    flake8 tests/ --max-line-length=100
    black --check tests/
    mypy tests/ --ignore-missing-imports
}

# Function to fix test formatting
format_tests() {
    print_status "Formatting test files..."
    black tests/
    print_success "Test files formatted"
}

# Function to clean test artifacts
clean_test_artifacts() {
    print_status "Cleaning test artifacts..."
    rm -rf .pytest_cache/
    rm -rf htmlcov/
    rm -rf .coverage
    rm -rf coverage.xml
    find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    print_success "Test artifacts cleaned"
}

# Function to run smoke tests (quick validation)
run_smoke_tests() {
    print_status "Running smoke tests..."
    pytest tests/test_api_endpoints.py::TestHealthEndpoints -v
}

# Function to run tests with debugging
run_debug_tests() {
    print_status "Running tests with debugging enabled..."
    pytest tests/ -v -s --tb=long --capture=no
}

# Function to validate test environment
validate_test_env() {
    print_status "Validating test environment..."
    
    # Check Python version
    python_version=$(python --version 2>&1)
    print_status "Python version: $python_version"
    
    # Check pytest installation
    if command -v pytest &> /dev/null; then
        pytest_version=$(pytest --version)
        print_status "Pytest version: $pytest_version"
    else
        print_error "Pytest not installed"
        return 1
    fi
    
    # Check if FastAPI is available
    python -c "import fastapi" 2>/dev/null || {
        print_error "FastAPI not available"
        return 1
    }
    
    print_success "Test environment validated"
}

# Function to show help
show_help() {
    echo "Test Runner for Predictive Crowd Intelligence"
    echo ""
    echo "Usage: $0 [command] [options]"
    echo ""
    echo "Commands:"
    echo "  install-deps          Install test dependencies"
    echo "  unit                  Run unit tests only"
    echo "  api                   Run API tests only"
    echo "  integration          Run integration tests only"
    echo "  all                   Run all tests with coverage"
    echo "  specific <pattern>    Run specific test file or pattern"
    echo "  marked <marker>       Run tests with specific marker"
    echo "  performance          Run performance/benchmark tests"
    echo "  parallel [workers]    Run tests in parallel"
    echo "  coverage             Generate coverage report"
    echo "  lint                 Lint test files"
    echo "  format               Format test files"
    echo "  clean                Clean test artifacts"
    echo "  smoke                Run smoke tests (quick validation)"
    echo "  debug                Run tests with debugging"
    echo "  validate             Validate test environment"
    echo "  help                 Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 all                     # Run all tests"
    echo "  $0 unit                    # Run unit tests only"
    echo "  $0 marked integration      # Run integration tests"
    echo "  $0 specific test_api.py    # Run specific test file"
    echo "  $0 parallel 4              # Run tests with 4 workers"
}

# Main script logic
main() {
    check_directory
    check_venv
    
    case "${1:-help}" in
        "install-deps")
            install_test_deps
            ;;
        "unit")
            run_unit_tests
            ;;
        "api")
            run_api_tests
            ;;
        "integration")
            run_integration_tests
            ;;
        "all")
            run_all_tests
            ;;
        "specific")
            run_specific_test "$2"
            ;;
        "marked")
            run_marked_tests "$2"
            ;;
        "performance")
            run_performance_tests
            ;;
        "parallel")
            run_parallel_tests "$2"
            ;;
        "coverage")
            generate_coverage
            ;;
        "lint")
            lint_tests
            ;;
        "format")
            format_tests
            ;;
        "clean")
            clean_test_artifacts
            ;;
        "smoke")
            run_smoke_tests
            ;;
        "debug")
            run_debug_tests
            ;;
        "validate")
            validate_test_env
            ;;
        "help"|*)
            show_help
            ;;
    esac
}

# Run main function with all arguments
main "$@"