@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv
  if errorlevel 1 goto error
)
".venv\Scripts\python.exe" -c "import fastapi,uvicorn,python_multipart,PIL,av,ai.asr_service" >nul 2>&1
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt
  if errorlevel 1 goto error
)
".venv\Scripts\python.exe" -m backend.run
if not errorlevel 1 exit /b 0
:error
echo Please check Python 3.12+ and the error above.
pause
exit /b 1
