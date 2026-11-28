#!/usr/bin/env bash
# 独立启动 FastAPI 后端（macOS）：前置检查，仅监听本机回环，供前端代理转发。
set -u

cd "$(dirname "$0")/.." || exit 1

# GUI 启动的 PATH 不保证含 Homebrew，统一补上
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

if ! command -v uv >/dev/null 2>&1; then
  echo "[错误] 未找到 uv 命令，请先安装 uv。"
  exit 1
fi

if [ ! -d "backend/.venv" ]; then
  echo "[错误] 后端虚拟环境未就绪，请先运行：uv sync --directory backend"
  exit 1
fi

HOST="${API_HOST:-127.0.0.1}"
PORT="${API_PORT:-4740}"

printf '\033]0;VideoSearch Backend\007'
echo "========================================"
echo "  VideoSearch Backend (Standalone)"
echo "========================================"
echo ""
echo "[地址] 本机：http://127.0.0.1:$PORT"
echo "[检查] curl -X POST http://127.0.0.1:$PORT/api/v1/health -H 'Content-Type: application/json' -d '{}'"
echo "[提示] 前端开发服务通过代理转发接口，后端无需监听局域网；Electron 会自行启动后端，两者不要同时运行"
echo ""

uv run --directory backend uvicorn app.main:app --host "$HOST" --port "$PORT" --reload
status=$?

# 退出码 130/143 是 Ctrl+C 正常停止服务，与正常退出同样自动关窗
if [ "$status" -eq 0 ] || [ "$status" -eq 130 ] || [ "$status" -eq 143 ]; then
  osascript -e 'tell application "Terminal" to close (every window whose name contains "VideoSearch Backend")' &>/dev/null &
  exit 0
else
  # 异常退出：挂住窗口供查看报错日志
  echo
  echo "[VideoSearch] 异常退出（退出码 $status）。按回车键关闭窗口。"
  read -r _
fi
