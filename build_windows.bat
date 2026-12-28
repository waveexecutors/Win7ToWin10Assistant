@echo off
setlocal
cd /d "%~dp0"
py -3.8 -m pip install "pyinstaller==5.13.2"
if errorlevel 1 exit /b 1
py -3.8 -m PyInstaller --noconfirm --clean --onefile --windowed --name Win7ToWin10Assistant win7_to_win10_assistant.py
if errorlevel 1 exit /b 1
echo Built: %CD%\dist\Win7ToWin10Assistant.exe
