@echo off
title EMDS World - GMAO Factory & Creator Dashboard
echo =================================================================
echo   Starting EMDS GMAO Factory & Multi-Tenant Creator Platform
echo =================================================================
cd /d "%~dp0\.."

REM Activate virtual environment if present
if exist .venv\Scripts\activate.bat (
    call .venv\Scripts\activate.bat
)

echo.
echo Launching Creator Dashboard on http://localhost:8080 ...
echo (Press CTRL+C to stop)
echo.

start "" http://localhost:8080
python -m uvicorn creator.creator_app:app --host 0.0.0.0 --port 8080 --reload

pause

