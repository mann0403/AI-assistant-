@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\activate.bat (
  echo Please run setup_windows.bat first.
  pause
  exit /b 1
)
call .venv\Scripts\activate.bat
if not exist .env (
  copy .env.example .env
  echo Add your Gemini API key to .env, then run this file again.
  notepad .env
  pause
  exit /b 0
)
streamlit run app.py
