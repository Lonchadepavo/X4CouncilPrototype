@echo off
setlocal
set "ROOT=%~dp0"

echo ==================================================
echo   X4 Council Prototype - Instalacion y Arranque
echo ==================================================
echo.

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 "%ROOT%installer\setup_env.py" %*
) else (
    where python >nul 2>nul
    if %errorlevel%==0 (
        python "%ROOT%installer\setup_env.py" %*
    ) else (
        echo [ERROR] No se encontro Python 3.11+ en PATH.
        echo Instala Python desde https://www.python.org/downloads/ marcando "Add Python to PATH".
        pause
        exit /b 1
    )
)

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Fallo durante la instalacion. Revisa los mensajes anteriores.
    pause
    exit /b %errorlevel%
)

call "%ROOT%X4 Council Prototype.bat"
endlocal
