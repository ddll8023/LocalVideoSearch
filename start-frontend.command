#!/bin/bash
# VideoSearch Frontend Dev Server (macOS)
# 监听全部网卡，本机与局域网浏览器均可访问

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

echo "========================================"
echo "  VideoSearch Frontend Dev Server"
echo "========================================"
echo ""

LAN_IP=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null)

echo "[地址] 本机：http://127.0.0.1:4739"
echo "[地址] 局域网：http://${LAN_IP:-<本机局域网 IP>}:4739"
echo "[提示] 后端需同时监听 0.0.0.0:4740，否则局域网设备无法加载数据"
echo ""

cd frontend && npm run dev
