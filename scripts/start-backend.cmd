@echo off
for /f "tokens=2 delims=:" %%c in ('chcp') do set "oldcp=%%c"
chcp 65001 >nul
rem 独立启动 FastAPI 后端（Windows）：前置检查，仅监听本机回环，供前端代理转发。
setlocal
cd /d "%~dp0.."

where uv >nul 2>nul
if errorlevel 1 (
  echo [错误] 未找到 uv 命令，请先安装 uv。
  goto :fail
)

if not exist "backend\.venv" (
  echo [错误] 后端虚拟环境未就绪，请先运行：uv sync --directory backend
  goto :fail
)

if "%API_HOST%"=="" set "API_HOST=127.0.0.1"
if "%API_PORT%"=="" set "API_PORT=4740"

title VideoSearch Backend (Standalone)
echo [Backend] Starting FastAPI on http://%API_HOST%:%API_PORT% ...
echo [Backend] Note: Electron dev mode auto-starts backend. This script is for standalone debugging.
uv run --directory backend uvicorn app.main:app --host %API_HOST% --port %API_PORT% --reload
set "code=%errorlevel%"

if defined oldcp chcp %oldcp% >nul
endlocal & exit /b %code%

:fail
set "code=1"
if defined oldcp chcp %oldcp% >nul
endlocal & exit /b %code%
