#!/usr/bin/env bash
# 单独启动前端 Vite 开发服务（macOS）：前置检查，监听全部网卡，本机与局域网浏览器均可访问。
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

if [ ! -d "frontend/node_modules" ]; then
  echo "[错误] 前端依赖未安装，请先运行：npm --prefix frontend install"
  exit 1
fi

printf '\033]0;VideoSearch Frontend\007'
echo "========================================"
echo "  VideoSearch Frontend Dev Server"
echo "========================================"
echo ""

LAN_IP=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null)

echo "[地址] 本机：http://127.0.0.1:4739"
echo "[地址] 局域网：http://${LAN_IP:-<本机局域网 IP>}:4739"
echo "[提示] 后端需单独启动（scripts/start-backend.command），只需监听本机 127.0.0.1:4740"
echo ""

cd frontend && npm run dev
status=$?

# 退出码 130/143 是 Ctrl+C 正常停止服务，与正常退出同样自动关窗
if [ "$status" -eq 0 ] || [ "$status" -eq 130 ] || [ "$status" -eq 143 ]; then
  osascript -e 'tell application "Terminal" to close (every window whose name contains "VideoSearch Frontend")' &>/dev/null &
  exit 0
else
  # 异常退出：挂住窗口供查看报错日志
  echo
  echo "[VideoSearch] 异常退出（退出码 $status）。按回车键关闭窗口。"
  read -r _
fi
