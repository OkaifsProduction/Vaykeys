@echo off
REM Maakt dist\Vaykeys\Vaykeys.exe - een programma dat je zonder Python kunt verspreiden.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" python -m venv .venv
".venv\Scripts\python.exe" -m pip install -r requirements.txt pyinstaller
".venv\Scripts\pyinstaller.exe" --noconfirm --windowed --name Vaykeys --hidden-import pynput.keyboard._win32 --hidden-import pynput.mouse._win32 app.py
echo.
echo Klaar: dist\Vaykeys\Vaykeys.exe
pause
