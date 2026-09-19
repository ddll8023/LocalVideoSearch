#!/bin/bash
# VideoSearch Backend (macOS)
# 独立启动 FastAPI 后端，监听全部网卡，本机与局域网均可访问

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

HOST="${API_HOST:-0.0.0.0}"
PORT="${API_PORT:-4740}"
LAN_IP=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null)

echo "========================================"
echo "  VideoSearch Backend (Standalone)"
echo "========================================"
echo ""
echo "[地址] 本机：http://127.0.0.1:$PORT"
if [ -n "$LAN_IP" ]; then
    echo "[地址] 局域网：http://$LAN_IP:$PORT"
fi
echo "[检查] curl -X POST http://127.0.0.1:$PORT/api/v1/health -H 'Content-Type: application/json' -d '{}'"
echo "[提示] Electron 会自行启动后端，两者不要同时运行（端口 $PORT 冲突）"
echo ""

uv run --directory backend uvicorn app.main:app --host "$HOST" --port "$PORT" --reload
