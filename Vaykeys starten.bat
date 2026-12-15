@echo off
REM Vaykeys - dubbelklik om te starten. De eerste keer worden de onderdelen geinstalleerd (1-2 minuten).
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo Vaykeys wordt de eerste keer klaargezet...
    python -m venv .venv || (echo Python is niet gevonden. Installeer Python 3.11+ via python.org en vink "Add to PATH" aan. & pause & exit /b 1)
    ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || (echo Installatie mislukt. & pause & exit /b 1)
)
start "" ".venv\Scripts\pythonw.exe" app.py
