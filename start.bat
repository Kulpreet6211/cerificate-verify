@echo off
REM Certificate Verification System - Docker Startup Script for Windows

setlocal enabledelayedexpansion

REM Function to print colored output (simplified for Windows)
echo [INFO] Certificate Verification System - Docker Startup Script
echo.

REM Check if Docker is running
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Docker is not running. Please start Docker Desktop and try again.
    pause
    exit /b 1
)
echo [SUCCESS] Docker is running

REM Check if Docker Compose is available
docker-compose --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Docker Compose is not installed. Please install Docker Compose and try again.
    pause
    exit /b 1
)
echo [SUCCESS] Docker Compose is available

REM Create necessary directories
echo [INFO] Creating necessary directories...
if not exist uploads mkdir uploads
if not exist logs mkdir logs
if not exist ssl mkdir ssl
echo [SUCCESS] Directories created

REM Parse command line arguments
set "mode=%~1"
if "%mode%"=="" set "mode=prod"

if "%mode%"=="dev" (
    echo [INFO] Starting development environment...
    docker-compose -f docker-compose.dev.yml up -d
) else if "%mode%"=="prod" (
    echo [INFO] Starting production environment...
    docker-compose up -d
) else if "%mode%"=="stop" (
    echo [INFO] Stopping services...
    docker-compose down
    docker-compose -f docker-compose.dev.yml down
    echo [SUCCESS] Services stopped
    goto :end
) else if "%mode%"=="restart" (
    echo [INFO] Restarting services...
    docker-compose restart
    echo [SUCCESS] Services restarted
    goto :end
) else if "%mode%"=="logs" (
    docker-compose logs -f
    goto :end
) else if "%mode%"=="status" (
    docker-compose ps
    goto :end
) else if "%mode%"=="clean" (
    echo [WARNING] This will remove all containers, volumes, and data. Are you sure? (y/N)
    set /p response=
    if /i "!response!"=="y" (
        echo [INFO] Cleaning up...
        docker-compose down -v --rmi all
        docker-compose -f docker-compose.dev.yml down -v --rmi all
        docker system prune -f
        echo [SUCCESS] Cleanup completed
    ) else (
        echo [INFO] Cleanup cancelled
    )
    goto :end
) else if "%mode%"=="help" (
    echo Certificate Verification System - Docker Startup Script
    echo.
    echo Usage: start.bat [OPTIONS]
    echo.
    echo Options:
    echo   dev, development    Start in development mode
    echo   prod, production    Start in production mode (default)
    echo   stop                Stop all services
    echo   restart             Restart all services
    echo   logs                Show logs
    echo   status              Show service status
    echo   clean               Clean up containers and volumes
    echo   help                Show this help message
    echo.
    goto :end
) else (
    echo [ERROR] Unknown option: %mode%
    echo Use 'start.bat help' for usage information
    pause
    exit /b 1
)

REM Wait for services to be ready
echo [INFO] Waiting for services to be ready...

REM Wait for database
echo [INFO] Waiting for database...
set timeout=60
:wait_db
docker-compose exec postgres pg_isready -U postgres >nul 2>&1
if %errorlevel% equ 0 (
    echo [SUCCESS] Database is ready
    goto :wait_backend
)
timeout /t 2 /nobreak >nul
set /a timeout-=2
if %timeout% leq 0 (
    echo [ERROR] Database failed to start within 60 seconds
    pause
    exit /b 1
)
goto :wait_db

:wait_backend
REM Wait for backend
echo [INFO] Waiting for backend...
set timeout=60
:wait_be
curl -f http://localhost:8000/health >nul 2>&1
if %errorlevel% equ 0 (
    echo [SUCCESS] Backend is ready
    goto :wait_frontend
)
timeout /t 2 /nobreak >nul
set /a timeout-=2
if %timeout% leq 0 (
    echo [ERROR] Backend failed to start within 60 seconds
    pause
    exit /b 1
)
goto :wait_be

:wait_frontend
REM Wait for frontend
echo [INFO] Waiting for frontend...
set timeout=60
:wait_fe
curl -f http://localhost:3000 >nul 2>&1
if %errorlevel% equ 0 (
    echo [SUCCESS] Frontend is ready
    goto :show_info
)
timeout /t 2 /nobreak >nul
set /a timeout-=2
if %timeout% leq 0 (
    echo [ERROR] Frontend failed to start within 60 seconds
    pause
    exit /b 1
)
goto :wait_fe

:show_info
echo.
echo [SUCCESS] Certificate Verification System is running!
echo.
echo Frontend: http://localhost:3000
echo Backend API: http://localhost:8000
echo API Documentation: http://localhost:8000/docs
echo Database: localhost:5432
echo.
echo Default Admin Credentials:
echo   Username: admin
echo   Email: admin@example.com
echo   Password: admin123
echo.
echo Default Test User:
echo   Username: testuser
echo   Email: test@example.com
echo   Password: test123
echo.
echo Useful Commands:
echo   View logs: docker-compose logs -f
echo   Stop services: docker-compose down
echo   Restart services: docker-compose restart
echo.

:end
pause
