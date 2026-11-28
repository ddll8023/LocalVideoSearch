@echo off
for /f "tokens=2 delims=:" %%c in ('chcp') do set "oldcp=%%c"
chcp 65001 >nul
rem 以开发模式启动 VideoSearch（Windows 主机）：前置检查 + Vite/Electron 编排。
setlocal
cd /d "%~dp0.."

where node >nul 2>nul
if errorlevel 1 (
  echo [错误] 未找到 node 命令，请先安装 Node.js。
  goto :fail
)

where npm >nul 2>nul
if errorlevel 1 (
  echo [错误] 未找到 npm 命令。
  goto :fail
)

where uv >nul 2>nul
if errorlevel 1 (
  echo [错误] 未找到 uv 命令，Electron 启动后端依赖它，请先安装 uv。
  goto :fail
)

if not exist "node_modules\electron\package.json" (
  echo [错误] 桌面依赖未安装，请先在项目根目录运行 npm install。
  goto :fail
)

if not exist "node_modules\electron\dist\electron.exe" (
  echo [提示] 尚未安装 Electron 二进制，无法启动。
  echo        请先在项目根目录运行：node node_modules\electron\install.js
  goto :fail
)

if not exist "frontend\node_modules" (
  echo [错误] 前端依赖未安装，请先运行：npm --prefix frontend install
  goto :fail
)

if not exist "backend\.venv" (
  echo [错误] 后端虚拟环境未就绪，请先运行：uv sync --directory backend
  goto :fail
)

rem Vite 监听全部网卡供局域网访问；后端仍只监听本机回环，接口由 Vite 代理转发
title VideoSearch Dev
echo [地址] 本机：http://127.0.0.1:4739
echo [地址] 局域网：http://本机局域网IP:4739（用 ipconfig 查看 IPv4 地址）
echo.

echo [1/2] Starting Vite dev server ...
start "VideoSearch Frontend" cmd /k "cd /d "%~dp0..\frontend" && npm run dev"

timeout /t 3 /nobreak >nul

echo [2/2] Starting Electron (auto-starts backend on 127.0.0.1:4740) ...
call npx electron .
set "code=%errorlevel%"

if defined oldcp chcp %oldcp% >nul
endlocal & exit /b %code%

:fail
set "code=1"
if defined oldcp chcp %oldcp% >nul
endlocal & exit /b %code%
