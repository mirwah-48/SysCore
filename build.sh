#!/usr/bin/env bash

set -e

echo "=== Building SysCORE Standalone Binary ==="

# Check virtual environment
if [ -d ".venv" ]; then
    source .venv/bin/activate
fi

# Ensure PyInstaller is installed
if ! command -v pyinstaller &> /dev/null; then
    echo "Installing PyInstaller..."
    pip install pyinstaller
fi

# Clean previous build artifacts
echo "Cleaning old build files..."
rm -rf build/ dist/

# Run PyInstaller using spec file
echo "Compiling binary with PyInstaller..."
pyinstaller --noconfirm syscore.spec

echo "=== Build Complete! ==="
echo "Executable binary is ready at: dist/syscore"
echo "You can run it directly with: ./dist/syscore"
