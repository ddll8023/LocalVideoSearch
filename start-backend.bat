@echo off
chcp 65001 >nul
title VideoSearch Backend (Standalone)

rem 默认仅本机回环；前端开发服务通过代理转发接口，无需监听局域网
if "%API_HOST%"=="" set API_HOST=127.0.0.1
if "%API_PORT%"=="" set API_PORT=4740

echo [Backend] Starting FastAPI on http://%API_HOST%:%API_PORT% ...
echo [Backend] Note: Electron dev mode auto-starts backend. This script is for standalone debugging.
uv run --directory "%~dp0backend" uvicorn app.main:app --host %API_HOST% --port %API_PORT% --reload
pause
