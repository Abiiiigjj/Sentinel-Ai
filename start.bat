@echo off
chcp 65001 >nul
title SentinelAI Box - Start

echo ========================================
echo   SentinelAI Box - Starte System...
echo ========================================
echo.

:: Load LLM_MODEL from .env if set, otherwise use default
set "LLM_MODEL=qwen2.5:7b"
if exist ".env" (
    for /f "usebackq tokens=1,* delims==" %%a in (".env") do (
        if "%%a"=="LLM_MODEL" set "LLM_MODEL=%%b"
    )
)

:: Check if Docker Desktop is running
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo [FEHLER] Docker Desktop ist nicht gestartet.
    echo Bitte starten Sie Docker Desktop und warten Sie bis es bereit ist.
    echo.
    pause
    exit /b 1
)
echo [OK] Docker Desktop laeuft.

:: Check if Ollama is running
ollama list >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] Ollama wird gestartet...
    start "" ollama serve
    timeout /t 5 /nobreak >nul
)

:: Verify Ollama responds
ollama list >nul 2>&1
if %errorlevel% neq 0 (
    echo [FEHLER] Ollama antwortet nicht.
    echo Bitte installieren Sie Ollama: https://ollama.com/download
    echo.
    pause
    exit /b 1
)
echo [OK] Ollama laeuft.

:: Check if configured model is available
echo [INFO] Pruefe Modell: %LLM_MODEL%
ollama list | findstr /i "%LLM_MODEL%" >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [FEHLER] Modell "%LLM_MODEL%" ist nicht installiert.
    echo.
    echo Bitte fuehren Sie folgenden Befehl aus:
    echo   ollama pull %LLM_MODEL%
    echo.
    echo Danach starten Sie dieses Skript erneut.
    echo.
    pause
    exit /b 1
)
echo [OK] Modell %LLM_MODEL% gefunden.

:: Check embedding model
ollama list | findstr /i "nomic-embed-text" >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [FEHLER] Embedding-Modell "nomic-embed-text" fehlt.
    echo.
    echo Bitte fuehren Sie aus:
    echo   ollama pull nomic-embed-text
    echo.
    pause
    exit /b 1
)
echo [OK] Embedding-Modell vorhanden.

:: Start containers
echo.
echo [INFO] Starte Container...
docker compose -f deploy/docker-compose.windows.yml up -d --build

if %errorlevel% neq 0 (
    echo [FEHLER] Container konnten nicht gestartet werden.
    echo Pruefen Sie die Ausgabe oben.
    pause
    exit /b 1
)

:: Wait for backend health
echo [INFO] Warte auf Backend...
set /a "tries=0"
:healthloop
if %tries% geq 30 (
    echo [FEHLER] Backend antwortet nicht nach 60 Sekunden.
    echo Logs pruefen mit: docker logs sentinelai-backend
    pause
    exit /b 1
)
timeout /t 2 /nobreak >nul
curl -s -f http://127.0.0.1:8000/health >nul 2>&1
if %errorlevel% neq 0 (
    set /a "tries+=1"
    goto healthloop
)
echo [OK] Backend bereit.

:: Wait for frontend health
echo [INFO] Warte auf Frontend...
set /a "tries=0"
:frontloop
if %tries% geq 15 (
    echo [WARNUNG] Frontend antwortet noch nicht - oeffne trotzdem.
    goto openbrowser
)
timeout /t 2 /nobreak >nul
curl -s -f http://127.0.0.1:8501/_stcore/health >nul 2>&1
if %errorlevel% neq 0 (
    set /a "tries+=1"
    goto frontloop
)
echo [OK] Frontend bereit.

:openbrowser
echo.
echo ========================================
echo   SentinelAI Box laeuft!
echo   Oeffne http://127.0.0.1:8501
echo ========================================
echo.
start http://127.0.0.1:8501
pause
