@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Virtual environment missing. Run setup_windows.bat first.
  pause
  exit /b 1
)
start "" cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8787"
call .venv\Scripts\activate.bat
python -m uvicorn main:app --host 127.0.0.1 --port 8787
pause
