#!/bin/bash
# VideoSearch Backend (macOS)
# 独立启动 FastAPI 后端，仅监听本机回环，供前端代理转发

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

HOST="${API_HOST:-127.0.0.1}"
PORT="${API_PORT:-4740}"

echo "========================================"
echo "  VideoSearch Backend (Standalone)"
echo "========================================"
echo ""
echo "[地址] 本机：http://127.0.0.1:$PORT"
echo "[检查] curl -X POST http://127.0.0.1:$PORT/api/v1/health -H 'Content-Type: application/json' -d '{}'"
echo "[提示] 前端开发服务通过代理转发接口，后端无需监听局域网；Electron 会自行启动后端，两者不要同时运行"
echo ""

uv run --directory backend uvicorn app.main:app --host "$HOST" --port "$PORT" --reload
