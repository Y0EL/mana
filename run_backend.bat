@echo off
title GSP Backend
color 0B
cd /d "%~dp0backend"
echo.
echo  ======================================================
echo   GSP Backend -- FastAPI + WebSocket + Redis Bridge
echo  ======================================================
echo.
echo  Activating virtual environment...
call "%~dp0.venv\Scripts\activate.bat"
echo.
echo  Backend  : http://localhost:8000
echo  Docs     : http://localhost:8000/docs
echo  WS       : ws://localhost:8000/ws/events
echo.
python -m uvicorn api.main:app --reload --port 8000
pause
