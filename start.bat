@echo off
title WeldVision AI — Launcher
color 0A

echo ===============================================================================
echo     WeldVision AI — Intelligent Welding Quality Inspection System
echo              Industry 4.0 Computer Vision & Seam Profilometry
echo ===============================================================================
echo.

echo [1/2] Launching FastAPI Backend on http://127.0.0.1:8000 ...
start "WeldVision Backend" cmd /k "python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload"

timeout /t 3 /nobreak > nul

echo [2/2] Launching React Vite Frontend on http://localhost:5173 ...
start "WeldVision Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo ===============================================================================
echo   Services Dispatched:
echo     - Backend API & Docs: http://127.0.0.1:8000/docs
echo     - Frontend Dashboard: http://localhost:5173
echo ===============================================================================
echo.
pause
