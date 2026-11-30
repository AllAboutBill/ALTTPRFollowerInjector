@echo off
REM Rebuild ALTTPRFollowerInjector.exe from src/
REM First time:  python -m venv .venv  then  .venv\Scripts\python -m pip install -r requirements.txt pyinstaller
setlocal
cd /d "%~dp0"
set PY=python
if exist ".venv\Scripts\python.exe" set PY=.venv\Scripts\python.exe
%PY% -m PyInstaller --onefile --windowed --noconfirm --clean ^
  --name ALTTPRFollowerInjector ^
  --paths "src" ^
  --add-data "%~dp0src\animations.json;." ^
  --add-data "%~dp0src\ui;ui" ^
  --distpath "." --workpath "build" --specpath "build" ^
  "src\app.py"
echo.
echo Done. Output: ALTTPRFollowerInjector.exe
endlocal
