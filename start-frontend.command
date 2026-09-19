#!/bin/bash
# VideoSearch Frontend Dev Server (macOS)
# 默认仅本机访问；设置 DEV_LAN=1 后监听全部网卡，供局域网浏览器访问

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

echo "========================================"
echo "  VideoSearch Frontend Dev Server"
echo "========================================"
echo ""

VITE_ARGS=()

if [ "$DEV_LAN" = "1" ]; then
    VITE_ARGS+=(--host 0.0.0.0)
    LAN_IP=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null)
    echo "[模式] 局域网：http://${LAN_IP:-<本机局域网 IP>}:4739"
    echo "[提示] 后端需同时监听 0.0.0.0:4740，可运行 start-backend 或手动启动 uvicorn --host 0.0.0.0"
else
    echo "[模式] 本机：http://127.0.0.1:4739（设置 DEV_LAN=1 可开放局域网访问）"
fi

echo ""

cd frontend && npm run dev -- "${VITE_ARGS[@]}"
