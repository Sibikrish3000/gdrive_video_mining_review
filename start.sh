#!/bin/bash

# This script will try to use the 'uv' package manager first for a self-contained
# setup. If 'uv' is not found, it will fall back to a system 'python3' installation.

# Check if 'uv' command exists
if command -v uv >/dev/null 2>&1; then
    echo "Found 'uv' package manager. Using for setup and execution."

    # One-time setup: Create venv and install packages if it doesn't exist
    if [ ! -d ".venv" ]; then
        echo "Virtual environment not found. Creating and installing packages..."
        uv venv || { echo "Failed to create virtual environment with uv."; exit 1; }
        uv pip install -r requirements.txt || { echo "Failed to install packages with uv."; exit 1; }
        echo "Setup complete."
    fi

    # Run the application using the python inside the virtual environment
    echo "Starting the Video Review application server..."
    uv run python app.py

# Fallback: Check if 'python3' command exists
elif command -v python3 >/dev/null 2>&1; then
    echo "'uv' not found. Falling back to system 'python3'."
    echo "IMPORTANT: Make sure you have run 'pip3 install -r requirements.txt' manually."
    
    echo "Starting the Video Review application server..."
    python3 app.py

# Error: Neither 'uv' nor 'python3' was found
else
    echo ""
    echo "ERROR: Could not find a way to run the application."
    echo ""
    echo "Please do one of the following:"
    echo "  1. (Recommended) Install uv: https://github.com/astral-sh/uv"
    echo "  2. Install Python 3: Check your system's package manager (e.g., 'sudo apt install python3')"
    echo ""
    exit 1
fi