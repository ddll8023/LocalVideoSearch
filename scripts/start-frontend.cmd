@echo off
for /f "tokens=2 delims=:" %%c in ('chcp') do set "oldcp=%%c"
chcp 65001 >nul
rem 单独启动前端 Vite 开发服务（Windows）：前置检查，监听全部网卡。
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

if not exist "frontend\node_modules" (
  echo [错误] 前端依赖未安装，请先运行：npm --prefix frontend install
  goto :fail
)

title VideoSearch Frontend (Vite Dev)
echo [地址] 本机：http://127.0.0.1:4739
echo [地址] 局域网：http://本机局域网IP:4739（用 ipconfig 查看 IPv4 地址）
echo [提示] 后端需单独启动（scripts\start-backend.cmd），只需监听本机 127.0.0.1:4740
echo.

pushd frontend
call npm run dev
set "code=%errorlevel%"
popd

if defined oldcp chcp %oldcp% >nul
endlocal & exit /b %code%

:fail
set "code=1"
if defined oldcp chcp %oldcp% >nul
endlocal & exit /b %code%
