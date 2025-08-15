@echo off
title Video Review Server

:: This script will try to use the 'uv' package manager first for a self-contained
:: setup. If 'uv' is not found, it will fall back to using a system 'python' installation.

:: Check if 'uv' command exists
where uv >nul 2>nul
if %ERRORLEVEL% == 0 (
    echo Found 'uv' package manager. Using for setup and execution.
    
    :: One-time setup: Create virtual environment and install packages if it doesn't exist
    if NOT EXIST .venv (
        echo Virtual environment not found. Creating and installing packages...
        uv venv
        if %ERRORLEVEL% NEQ 0 (
            echo Failed to create virtual environment with uv.
            pause
            exit /b 1
        )
        uv sync --locked --compile-bytecode
        if %ERRORLEVEL% NEQ 0 (
            echo Failed to install packages with uv.
            pause
            exit /b 1
        )
        echo Setup complete.
    )
    
    :: Run the application using the python inside the virtual environment
    echo Starting the Video Review application server...
    uv run python app.py
    pause
    exit /b 0
)

:: Fallback: Check if 'python' command exists
where python >nul 2>nul
if %ERRORLEVEL% == 0 (
    echo 'uv' not found. Falling back to system 'python'.
    echo IMPORTANT: Make sure you have run 'pip install -r requirements.txt' manually.
    
    echo Starting the Video Review application server...
    python app.py
    pause
    exit /b 0
)

:: Error: Neither 'uv' nor 'python' was found
echo.
echo ERROR: Could not find a way to run the application.
echo.
echo Please do one of the following:
echo   1. (Recommended) Install uv: https://github.com/astral-sh/uv
echo   2. Install Python 3 and add it to your PATH: https://www.python.org/
echo.
pause