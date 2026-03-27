#!/bin/bash
set -e

echo "Running tests..."
python -m pytest tests/ -v

echo "Building with PyInstaller..."
pyinstaller ghbom.spec --clean

echo "Build complete. Output in dist/"
