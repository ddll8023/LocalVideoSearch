#!/usr/bin/env bash
# 以开发模式启动 VideoSearch（macOS 主机）：前置检查 + 端口清理 + Vite/Electron 编排，不静默报错。
set -u

cd "$(dirname "$0")/.." || exit 1

# GUI 启动的 PATH 不保证含 Homebrew，统一补上
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

if ! command -v node >/dev/null 2>&1; then
  echo "[错误] 未找到 node 命令，请先安装 Node.js。"
  exit 1
fi

if ! command -v npm >/dev/null 2>&1; then
  echo "[错误] 未找到 npm 命令。"
  exit 1
fi

if ! command -v uv >/dev/null 2>&1; then
  echo "[错误] 未找到 uv 命令，Electron 启动后端依赖它，请先安装 uv。"
  exit 1
fi

if [ ! -f "node_modules/electron/package.json" ]; then
  echo "[错误] 桌面依赖未安装，请先在项目根目录运行 npm install。"
  exit 1
fi

if [ ! -d "node_modules/electron/dist" ]; then
  echo "[提示] 尚未安装 Electron 二进制，无法启动。"
  echo "       请先在项目根目录运行：node node_modules/electron/install.js"
  exit 1
fi

if [ ! -d "frontend/node_modules" ]; then
  echo "[错误] 前端依赖未安装，请先运行：npm --prefix frontend install"
  exit 1
fi

if [ ! -d "backend/.venv" ]; then
  echo "[错误] 后端虚拟环境未就绪，请先运行：uv sync --directory backend"
  exit 1
fi

# 退出时清理所有后台子进程（用 & 启动的 Vite 等）
cleanup() {
    echo ""
    echo "正在停止所有服务..."
    kill $(jobs -p) 2>/dev/null
    wait 2>/dev/null
    echo "所有服务已停止。"
}
trap cleanup EXIT

# 检测端口占用并释放
release_port() {
    local port=$1
    local pid
    pid=$(lsof -ti :"$port" 2>/dev/null)
    if [ -n "$pid" ]; then
        echo "端口 $port 已被进程 PID=$pid 占用，正在释放..."
        kill "$pid" 2>/dev/null
        sleep 1
        if lsof -ti :"$port" >/dev/null 2>&1; then
            echo "端口 $port 未能正常释放，强制终止..."
            kill -9 "$pid" 2>/dev/null
            sleep 1
        fi
        echo "端口 $port 已释放。"
    fi
}

printf '\033]0;VideoSearch Dev\007'
echo "========================================"
echo "  VideoSearch Dev Launcher (macOS)"
echo "========================================"
echo ""

echo "[检查端口占用] 4739 / 4740 ..."
release_port 4739
release_port 4740
echo ""

LAN_IP=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null)

if [ -n "$LAN_IP" ]; then
    echo "[地址] 本机：http://127.0.0.1:4739"
    echo "[地址] 局域网：http://$LAN_IP:4739"
else
    echo "[地址] 本机：http://127.0.0.1:4739"
    echo "[地址] 局域网：未识别到局域网地址，可用 ipconfig getifaddr en0 确认"
fi
echo ""

echo "[1/2] Starting Vite dev server ..."
(cd frontend && npm run dev) &

sleep 3

echo "[2/2] Starting Electron (auto-starts backend on 127.0.0.1:4740) ..."
npm run electron
status=$?

if [ "$status" -eq 0 ]; then
  # 正常退出：自动关闭终端窗口，不阻塞等待
  osascript -e 'tell application "Terminal" to close (every window whose name contains "VideoSearch Dev")' &>/dev/null &
  exit 0
else
  # 异常退出：挂住窗口供查看报错日志
  echo
  echo "[VideoSearch] 异常退出（退出码 $status）。按回车键关闭窗口。"
  read -r _
fi
