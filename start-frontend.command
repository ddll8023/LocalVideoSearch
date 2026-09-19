#!/bin/bash
# VideoSearch Frontend Dev Server (macOS)
# 监听全部网卡，本机与局域网浏览器均可访问；接口由 Vite 代理转发到本机后端

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

echo "========================================"
echo "  VideoSearch Frontend Dev Server"
echo "========================================"
echo ""

LAN_IP=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null)

echo "[地址] 本机：http://127.0.0.1:4739"
echo "[地址] 局域网：http://${LAN_IP:-<本机局域网 IP>}:4739"
echo "[提示] 后端需单独启动（start-backend.command），只需监听本机 127.0.0.1:4740"
echo ""

cd frontend && npm run dev
