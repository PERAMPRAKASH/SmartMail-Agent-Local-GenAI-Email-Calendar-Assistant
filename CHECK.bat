@echo off
setlocal
cd /d "%~dp0"
call .venv\Scripts\activate.bat
python check_setup.py
python smoke_test.py
pause
