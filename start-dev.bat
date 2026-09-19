@echo off
chcp 65001 >nul
title VideoSearch Dev

echo ========================================
echo   VideoSearch Electron Dev Launcher
echo ========================================
echo.

rem Vite 监听全部网卡供局域网访问；后端仍只监听本机回环，接口由 Vite 代理转发
echo [地址] 本机：http://127.0.0.1:4739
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
