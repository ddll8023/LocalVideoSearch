@echo off
chcp 65001 >nul
title VideoSearch Dev

echo ========================================
echo   VideoSearch Electron Dev Launcher
echo ========================================
echo.

rem Vite 与后端均监听全部网卡，本机与局域网均可访问
set API_HOST=0.0.0.0

echo [地址] 本机：http://127.0.0.1:4739（后端 127.0.0.1:4740）
echo [地址] 局域网：http://本机局域网IP:4739（用 ipconfig 查看 IPv4 地址）
echo.

echo [1/2] Starting Vite dev server ...
start "VideoSearch Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

timeout /t 3 /nobreak >nul

echo [2/2] Starting Electron ...
cd /d "%~dp0"
npx electron .

echo.
echo Electron exited.
pause
