@echo off
chcp 65001 >nul
title Verificación de Cotizaciones
pushd "%~dp0"
python Read_PDF.py
IF %ERRORLEVEL% NEQ 0 (
    echo.
    echo Ocurrió un error durante la ejecución del script: %ERRORLEVEL%
)
popd
pause
