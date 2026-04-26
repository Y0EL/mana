@echo off
title GSP Agentic AI
color 0A
echo.
echo  ======================================================
echo   GSP Agentic AI -- Multi-Agent Intelligence System
echo  ======================================================
echo.

echo  [1/4] Starting infrastructure (Redis + Postgres)...
docker-compose -f "%~dp0docker-compose.yml" up -d redis postgres
if %errorlevel% neq 0 (
    echo  [WARN] Docker unavailable or already running -- skipping.
    echo         Celery workers will fall back to sequential crawl mode.
) else (
    echo  [OK]  Redis  : localhost:6379
    echo  [OK]  Postgres: localhost:5432
)
timeout /t 2 /nobreak >nul

echo.
echo  [2/4] Starting Celery workers (4 parallel processes)...
start "GSP Celery" cmd /k "title GSP Celery Workers && cd /d "%~dp0backend" && call "%~dp0.venv\Scripts\activate.bat" && celery -A celery_app worker -l info -c 4"
timeout /t 3 /nobreak >nul

echo  [3/4] Starting Backend API (port 8000)...
start "GSP Backend" cmd /k "title GSP Backend && cd /d "%~dp0backend" && call "%~dp0.venv\Scripts\activate.bat" && python -m uvicorn api.main:app --reload --port 8000"
timeout /t 4 /nobreak >nul

echo  [4/4] Starting Frontend (port 5173)...
start "GSP Frontend" cmd /k "title GSP Frontend && cd /d "%~dp0frontend" && npm run dev"

echo.
echo  ======================================================
echo   Services started:
echo     Backend   : http://localhost:8000
echo     Frontend  : http://localhost:5173
echo     Redis     : localhost:6379
echo     Celery    : 4 workers (see Celery window)
echo  ======================================================
echo.
echo  Opening browser in 5 seconds...
timeout /t 5 /nobreak >nul
start http://localhost:5173
