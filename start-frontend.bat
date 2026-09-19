@echo off
chcp 65001 >nul
title VideoSearch Frontend (Vite Dev)

echo ========================================
echo   VideoSearch Frontend Dev Server
echo ========================================
echo.

cd /d "%~dp0frontend"

if "%DEV_LAN%"=="1" (
    echo [模式] 局域网：监听全部网卡，端口 4739
    echo [提示] 后端需同时监听 0.0.0.0:4740，可用 set API_HOST=0.0.0.0 后运行 start-backend.bat
    echo.
    npm run dev -- --host 0.0.0.0
) else (
    echo [模式] 本机：http://127.0.0.1:4739（设置 DEV_LAN=1 可开放局域网访问）
    echo.
    npm run dev
)

pause
