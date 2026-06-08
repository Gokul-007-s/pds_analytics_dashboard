@echo off
REM ═══════════════════════════════════════════════════════════════
REM  PDS Analysis Dashboard — Quick Start Script
REM  Activates venv and runs the Django dev server.
REM  Run AFTER setup.bat has been executed once.
REM ═══════════════════════════════════════════════════════════════

echo Starting PDS Analysis Dashboard...
call venv\Scripts\activate.bat
python manage.py runserver
pause
