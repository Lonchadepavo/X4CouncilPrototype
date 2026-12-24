@echo off
setlocal
set "ROOT=%~dp0"

echo ==================================================
echo   X4 Council Prototype - Instalacion y Arranque
echo ==================================================
echo.

set "PY_CMD="
where py >nul 2>nul
if errorlevel 1 goto :check_python

py -3.13 -c "import sys" >nul 2>nul
if not errorlevel 1 (
    set "PY_CMD=py -3.13"
    goto :run_setup
)
py -3.12 -c "import sys" >nul 2>nul
if not errorlevel 1 (
    set "PY_CMD=py -3.12"
    goto :run_setup
)
py -3.11 -c "import sys" >nul 2>nul
if not errorlevel 1 (
    set "PY_CMD=py -3.11"
    goto :run_setup
)
set "PY_CMD=py -3"
goto :run_setup

:check_python
where python >nul 2>nul
if not errorlevel 1 (
    set "PY_CMD=python"
    goto :run_setup
)

echo [ERROR] No se encontro Python 3.11 - 3.13 en PATH.
echo Instala Python 3.12 o 3.13 desde https://www.python.org/downloads/ marcando "Add Python to PATH"
echo o ejecuta en PowerShell: winget install Python.Python.3.12
pause
exit /b 1

:run_setup
%PY_CMD% "%ROOT%installer\setup_env.py" %*

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Fallo durante la instalacion. Revisa los mensajes anteriores.
    pause
    exit /b %errorlevel%
)

call "%ROOT%X4 Council Prototype.bat"
endlocal
