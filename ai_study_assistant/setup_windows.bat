@echo off
setlocal
cd /d "%~dp0"

echo [1/4] Creating Python virtual environment...
py -m venv .venv
if errorlevel 1 goto error

echo [2/4] Activating environment...
call .venv\Scripts\activate.bat
if errorlevel 1 goto error

echo [3/4] Installing packages...
python -m pip install --upgrade pip
if errorlevel 1 goto error
pip install -r requirements.txt
if errorlevel 1 goto error

echo [4/4] Creating .env file if needed...
if not exist .env copy .env.example .env

echo.
echo Setup complete. Open .env, add your Gemini API key, then double-click run_app.bat.
pause
exit /b 0

:error
echo.
echo Setup failed. Check that Python 3.10+ is installed and available as the 'py' command.
pause
exit /b 1
