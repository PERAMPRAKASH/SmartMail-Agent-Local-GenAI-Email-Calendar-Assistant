@echo off
setlocal
cd /d "%~dp0"
call .venv\Scripts\activate.bat
python first_run.py
if errorlevel 1 pause
