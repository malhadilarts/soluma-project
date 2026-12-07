@echo off
setlocal
cd /d "%~dp0"
if "%SOLUMA_SERVER%"=="" set "SOLUMA_SERVER=llama-server.exe"
if not "%SOLUMA_MODEL%"=="" goto run
set /p "SOLUMA_MODEL=Pfad zur GGUF-Datei: "
if "%SOLUMA_MODEL%"=="" (
    echo Kein Modell angegeben.
    exit /b 1
)
:run
"%SOLUMA_SERVER%" -m "%SOLUMA_MODEL%" -t 6 -c 2048 -ngl 0 --host 127.0.0.1 --port 8080
