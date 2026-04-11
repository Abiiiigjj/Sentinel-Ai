@echo off
chcp 65001 >nul
title SentinelAI Box - Stop

echo ========================================
echo   SentinelAI Box - Stoppe System...
echo ========================================
echo.

docker compose -f deploy/docker-compose.windows.yml down

if %errorlevel% equ 0 (
    echo.
    echo [OK] Alle Container gestoppt.
) else (
    echo [WARNUNG] Probleme beim Stoppen. Pruefen Sie mit: docker ps
)

echo.
pause
