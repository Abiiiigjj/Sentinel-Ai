@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title SentinelAI Box - Backup

echo ========================================
echo   SentinelAI Box - Backup
echo ========================================
echo.

:: Configuration
set "BACKUP_TARGET=E:\SentinelAI-Backups"
set "MAX_BACKUPS=12"
set "SOURCE_DIR=%~dp0data"

:: Check source
if not exist "%SOURCE_DIR%" (
    echo [FEHLER] Datenverzeichnis nicht gefunden: %SOURCE_DIR%
    pause
    exit /b 1
)

:: Check target drive
if not exist "%BACKUP_TARGET%" (
    echo [INFO] Erstelle Backup-Verzeichnis: %BACKUP_TARGET%
    mkdir "%BACKUP_TARGET%"
    if %errorlevel% neq 0 (
        echo [FEHLER] Kann Backup-Verzeichnis nicht erstellen.
        echo Ist die externe Festplatte angeschlossen (Laufwerk E:)?
        pause
        exit /b 1
    )
)

:: Generate timestamp
for /f "tokens=2 delims==" %%i in ('wmic os get localdatetime /value') do set "dt=%%i"
set "TIMESTAMP=%dt:~0,4%-%dt:~4,2%-%dt:~6,2%_%dt:~8,2%%dt:~10,2%"
set "BACKUP_NAME=sentinelai-backup-%TIMESTAMP%"
set "BACKUP_PATH=%BACKUP_TARGET%\%BACKUP_NAME%"

echo [INFO] Erstelle Backup: %BACKUP_NAME%
echo   Quelle: %SOURCE_DIR%
echo   Ziel:   %BACKUP_PATH%
echo.

:: Copy data
xcopy "%SOURCE_DIR%" "%BACKUP_PATH%\" /E /I /Q /Y
if %errorlevel% neq 0 (
    echo [FEHLER] Backup fehlgeschlagen.
    pause
    exit /b 1
)

echo [OK] Backup erstellt: %BACKUP_PATH%
echo.

:: Rotate old backups (keep last MAX_BACKUPS)
echo [INFO] Pruefe alte Backups (behalte letzte %MAX_BACKUPS%)...
set /a "count=0"
for /f "delims=" %%d in ('dir /b /ad /o-d "%BACKUP_TARGET%\sentinelai-backup-*" 2^>nul') do (
    set /a "count+=1"
    if !count! gtr %MAX_BACKUPS% (
        echo   Loesche altes Backup: %%d
        rmdir /s /q "%BACKUP_TARGET%\%%d"
    )
)

echo.
echo ========================================
echo   Backup abgeschlossen!
echo ========================================
echo.
pause
