@echo off
setlocal
title Building Geula Rush Windows EXE

echo ========================================================
echo   Geula Rush: Erev Shabbat - Standalone Windows Builder
echo ========================================================
echo.

where python >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python 3.10+ from https://www.python.org/downloads/
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Creating virtual environment (.venv)...
    python -m venv .venv
    if %ERRORLEVEL% neq 0 goto :error
)

echo [2/4] Installing Pygame and PyInstaller...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if %ERRORLEVEL% neq 0 goto :error

echo [3/4] Compiling standalone executable with PyInstaller...
".venv\Scripts\python.exe" -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --windowed ^
    --name "GeulaRush" ^
    --paths "." ^
    --collect-submodules src ^
    main.py
if %ERRORLEVEL% neq 0 goto :error

echo.
echo [4/4] DONE!
echo Your standalone Windows executable is ready at:
echo    dist\GeulaRush.exe
echo.
echo You can share GeulaRush.exe directly - no Python or external assets required!
pause
exit /b 0

:error
echo.
echo [ERROR] Build failed. Check the messages above.
pause
exit /b 1
