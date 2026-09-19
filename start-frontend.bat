@echo off
chcp 65001 >nul
title VideoSearch Frontend (Vite Dev)

echo ========================================
echo   VideoSearch Frontend Dev Server
echo ========================================
echo.

echo [地址] 本机：http://127.0.0.1:4739
echo [地址] 局域网：http://本机局域网IP:4739（用 ipconfig 查看 IPv4 地址）
echo [提示] 后端需单独启动（start-backend.bat），只需监听本机 127.0.0.1:4740
echo.

cd /d "%~dp0frontend"
npm run dev

pause
