@echo off
cd /d "%~dp0"

if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

set PYTHONPATH=%cd%\src

python -c "import webview" 2>nul
if errorlevel 1 (
    echo Missing panel dependency. Run:
    echo   pip install pywebview
    pause
    exit /b 1
)

python -m rt panel
if errorlevel 1 (
    echo.
    echo GUI exited with an error.
    pause
)
