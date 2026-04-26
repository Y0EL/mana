@echo off
title GSP Frontend
cd /d "%~dp0frontend"
echo.
echo  Starting GSP Frontend...
echo  http://localhost:5173
echo.
npm run dev
pause
