#!/bin/bash
# Run tests for ed-schema project

set -e

cd "$(dirname "$0")/.."

echo "Running tests..."
echo ""

# Default: run unit tests only (skip integration)
if [ "$1" == "--all" ]; then
    echo "Running ALL tests (including integration)..."
    uv run --extra dev pytest -v
elif [ "$1" == "--integration" ]; then
    echo "Running integration tests only..."
    uv run --extra dev pytest -v -m integration
else
    echo "Running unit tests (skip integration)..."
    uv run --extra dev pytest -v -m "not integration"
fi
