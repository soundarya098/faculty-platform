@echo off
REM Faculty Recruitment Portal - Quick Start Script for Windows
REM This script starts all three required servers for local development

echo ========================================
echo Faculty Recruitment Portal - Starting All Servers
echo ========================================
echo.
echo This will open 3 command windows for:
echo    1. Database Server (Port 8000)
echo    2. Backend API Server (Port 5000)
echo    3. Frontend Dev Server (Port 5173)
echo.
echo Checking prerequisites...
echo.

REM Check if npm is installed
where npm >nul 2>nul
if %errorlevel% neq 0 (
    echo ERROR: npm is not installed. Please install Node.js first.
    pause
    exit /b 1
)

REM Check if node_modules exists
if not exist "node_modules" (
    echo Installing npm dependencies...
    call npm install
    echo.
)

echo Starting servers in separate windows...
echo.

REM Start Database Server (Django handles this on Port 8000)
echo Starting Django Backend...
start "Django Server" cmd /k "cd ../backend && python manage.py runserver 8000"

timeout /t 3 /nobreak

REM Start Backend Server
echo Opening Backend API Server (Port 5000)...
start "Backend API Server" cmd /k "title Backend API Server - Port 5000 && node server.js"

timeout /t 2 /nobreak

REM Start Frontend Server
echo Opening Frontend Dev Server (Port 5173)...
start "Frontend Dev Server" cmd /k "title Frontend Dev Server - Port 5173 && npm run dev"

echo.
echo ========================================
echo All servers are starting!
echo ========================================
echo.
echo Access the application at:
echo    Frontend: http://localhost:5173
echo    Database UI: http://localhost:8000
echo    API Server: http://localhost:5000
echo.
echo Default Login Credentials:
echo    Admin: admin@univ.edu / admin
echo    Faculty: test@univ.edu / 123
echo.
echo Check your terminal windows for server status messages.
echo Press Ctrl+C in any terminal to stop that server.
echo.
pause
