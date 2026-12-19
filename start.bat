@echo off
setlocal
set "PYTHONUTF8=1"
title PDCN CRM - Startup
color 0B

echo.
echo  ============================================
echo    PDCN CRM - Local Server Startup
echo  ============================================
echo.

REM --- Free port 8000 if an old server is still running ---
echo  [CLEANUP] Checking for processes on port 8000...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8000 " ^| findstr "LISTENING"') do (
    echo  [CLEANUP] Stopping PID %%a on port 8000...
    taskkill /PID %%a /F >nul 2>&1
)
timeout /t 2 >nul
echo  [OK] Port 8000 is free.
echo.

REM --- Find Python (python, then the py launcher) ---
set "PY="
python --version >nul 2>&1 && set "PY=python"
if not defined PY (
    py -3 --version >nul 2>&1 && set "PY=py -3"
)
if not defined PY (
    echo  [ERROR] Python is not installed or not in PATH.
    echo  Install Python 3.10 - 3.13 from https://python.org and tick "Add python.exe to PATH".
    echo  If Python is installed, turn OFF the Microsoft Store "python.exe" alias:
    echo  Settings - Apps - Advanced app settings - App execution aliases.
    pause
    exit /b 1
)
%PY% --version

cd /d "%~dp0backend"

REM --- Create venv if missing ---
if not exist "venv\Scripts\python.exe" (
    echo  [SETUP] Creating virtual environment...
    %PY% -m venv venv
    if errorlevel 1 (
        echo  [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
)

REM --- From here on use the venv python directly ---
set "VPY=%~dp0backend\venv\Scripts\python.exe"

echo  [INFO] Installing / updating dependencies (first run takes a few minutes)...
"%VPY%" -m pip install --upgrade pip --quiet
"%VPY%" -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo  [ERROR] Failed to install dependencies. Scroll up for the reason.
    echo  Tip: use Python 3.10 - 3.13 ^(3.14 may not have wheels yet^).
    pause
    exit /b 1
)
echo  [OK] Dependencies ready.

REM --- .env check ---
if not exist ".env" (
    echo  [SETUP] .env not found - copying .env.example. EDIT backend\.env, then run start.bat again.
    copy ".env.example" ".env" >nul
    notepad ".env"
    pause
    exit /b 1
)
findstr /C:"YOUR_DB_PASSWORD" ".env" >nul 2>&1
if not errorlevel 1 (
    echo  [ERROR] backend\.env still contains YOUR_DB_PASSWORD. Put your PostgreSQL password there
    echo  ^(write @ as %%40, # as %%23, / as %%2F^) and run start.bat again.
    pause
    exit /b 1
)

REM --- Migrations ---
echo  [INFO] Running database migrations...
"%VPY%" migrate.py
if errorlevel 1 (
    echo.
    echo  [ERROR] Migration failed. Check DATABASE_URL in backend\.env:
    echo    - PostgreSQL service is running
    echo    - the database in the URL exists ^(create it first in pgAdmin^)
    echo    - the password is correct and URL-encoded
    pause
    exit /b 1
)

REM --- Seed (first run only) ---
if not exist ".seed_done" (
    echo  [SETUP] Seeding initial data...
    "%VPY%" seed.py
    if not errorlevel 1 (
        echo 1 > ".seed_done"
    ) else (
        echo  [WARN] Seed failed - see messages above.
    )
)

echo.
echo  ============================================
echo    Starting server...   http://localhost:8000
echo    API docs:            http://localhost:8000/api/docs
echo    Keep this window open. Press Ctrl+C to stop.
echo  ============================================
echo.

start "" /b cmd /c "timeout /t 4 >nul && start http://localhost:8000"

"%VPY%" -m uvicorn main:app --host 127.0.0.1 --port 8000
echo.
echo  [INFO] Server stopped or failed to start - read the messages above.
pause
