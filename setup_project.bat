@echo off
setlocal

echo ============================================
echo Hospital Appointment System - Setup Script
echo ============================================

:: Check for Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    exit /b 1
)

:: Step 1: Initialize .env if missing
if not exist .env (
    echo [INFO] Creating .env from .env.example...
    copy .env.example .env
    echo [WARN] Please edit .env with your own config later.
) else (
    echo [INFO] .env already exists.
)

:: Step 2: Install Dependencies
echo [INFO] Installing requirements...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install dependencies.
    exit /b 1
)

:: Step 3: Database Migrations
echo [INFO] Running migrations...
python manage.py makemigrations
if %errorlevel% neq 0 (
    echo [ERROR] makemigrations failed.
    exit /b 1
)
python manage.py migrate
if %errorlevel% neq 0 (
    echo [ERROR] migrate failed.
    exit /b 1
)

:: Step 4: Seed Initial Data
echo [INFO] Seeding initial data (Departments, Doctors, Admin)...
python manage.py seed_data
if %errorlevel% neq 0 (
    echo [ERROR] seed_data command failed.
    exit /b 1
)

echo.
echo ============================================
echo [SUCCESS] Setup complete!
echo.
echo Default Admin Account:
echo Email: admin@hospital.com
echo Password: adminpassword123
echo.
echo You can now run the project:
echo python manage.py runserver
echo ============================================

pause
