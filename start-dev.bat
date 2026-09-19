@echo off
chcp 65001 >nul
title VideoSearch Dev

echo ========================================
echo   VideoSearch Electron Dev Launcher
echo ========================================
echo.

if "%DEV_LAN%"=="1" (
    set API_HOST=0.0.0.0
    echo [模式] 局域网：Vite 监听全部网卡 4739，后端监听 0.0.0.0:4740
    echo.
    echo [1/2] Starting Vite dev server ...
    start "VideoSearch Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev -- --host 0.0.0.0"
) else (
    echo [模式] 本机：127.0.0.1:4739 / 127.0.0.1:4740（设置 DEV_LAN=1 可开放局域网访问）
    echo.
    echo [1/2] Starting Vite dev server ...
    start "VideoSearch Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"
)

timeout /t 3 /nobreak >nul

echo [2/2] Starting Electron ...
cd /d "%~dp0"
npx electron .

echo.
echo Electron exited.
pause
