@echo off
title GSP Celery Workers
color 0E
cd /d "%~dp0backend"
echo.
echo  ======================================================
echo   GSP Celery -- Parallel Crawl Workers (x4)
echo  ======================================================
echo.
echo  Activating virtual environment...
call "%~dp0.venv\Scripts\activate.bat"
echo.
echo  Broker  : redis://localhost:6379/0
echo  Workers : 4 concurrent processes
echo  Tasks   : tasks.crawl_expo (with self-correction QA)
echo.
celery -A celery_app worker -l info -c 4
pause
