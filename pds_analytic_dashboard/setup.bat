@echo off
REM ═══════════════════════════════════════════════════════════════
REM  PDS Analysis Dashboard — Windows Setup Script
REM  Run this file from the project root directory.
REM ═══════════════════════════════════════════════════════════════

echo.
echo  ==============================================
echo    PDS Analysis Dashboard — Setup
echo  ==============================================
echo.

REM Step 1: Create virtual environment
echo [1/4] Creating Python virtual environment...
python -m venv venv
if errorlevel 1 (
    echo ERROR: Failed to create virtual environment. Make sure Python 3.10+ is installed.
    pause
    exit /b 1
)

REM Step 2: Activate and install packages
echo.
echo [2/4] Installing required packages...
call venv\Scripts\activate.bat
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Package installation failed. Check requirements.txt and your internet connection.
    pause
    exit /b 1
)

REM Step 3: Apply Django migrations
echo.
echo [3/4] Running Django migrations...
python manage.py migrate
if errorlevel 1 (
    echo WARNING: Migrations failed. This is non-critical for MongoDB-based projects.
)

REM Step 4: Done!
echo.
echo  ==============================================
echo    Setup Complete!
echo  ==============================================
echo.
echo  Next steps:
echo  1. Make sure MongoDB is running:
echo       net start MongoDB
echo       (or) mongod --dbpath "C:\data\db"
echo.
echo  2. Start the Django development server:
echo       venv\Scripts\activate.bat
echo       python manage.py runserver
echo.
echo  3. Open your browser:
echo       http://127.0.0.1:8000/setup/
echo.
echo  4. Click "Run Data Ingestion" then "Run Preprocessing"
echo.
echo  5. Visit: http://127.0.0.1:8000
echo.
pause
