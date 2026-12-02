@echo off
title EchoLegacy Server Launcher
echo ========================================================
echo        Starting EchoLegacy Oral History System
echo ========================================================
echo.

echo [*] Starting Backend API on http://localhost:8000 ...
start "EchoLegacy Backend (Port 8000)" cmd /k "cd /d S:\echolegacy && set PYTHONPATH=backend&& C:\Users\susha\miniconda3\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --app-dir backend"

echo [*] Starting Frontend UI on http://localhost:5173 ...
start "EchoLegacy Frontend (Port 5173)" cmd /k "cd /d S:\echolegacy\frontend && npm run dev"

echo.
echo ========================================================
echo  Both services launched in separate windows!
echo  - Frontend: http://localhost:5173
echo  - Backend:  http://localhost:8000
echo.
echo  Keep the two opened command windows open while testing.
echo ========================================================
pause
