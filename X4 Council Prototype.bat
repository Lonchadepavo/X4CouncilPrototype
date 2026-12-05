@echo off
setlocal
set "ROOT=%~dp0"
set "VENV_PYW=%ROOT%installer\.venv\Scripts\pythonw.exe"
if exist "%VENV_PYW%" (
    start "" "%VENV_PYW%" "%ROOT%code\launcher.py"
    goto :eof
)
call "%ROOT%Setup & Run.bat"
endlocal
