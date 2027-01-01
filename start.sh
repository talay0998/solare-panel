#!/bin/bash
# 启动 Solare 面板 v3。用法: bash start.sh [端口]，默认 8080（隧道指向此端口）。
# 已在运行则不重复启动。
cd "$(dirname "$0")"
PORT="${1:-8080}"
if curl -s -m 3 "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; then
  echo "panel_v3 already running on $PORT"
  exit 0
fi
PANEL_V3_PORT="$PORT" setsid nohup python3 panel_v3.py >> ~/.panel/panel_v3.log 2>&1 < /dev/null &
sleep 3
curl -s -m 5 "http://127.0.0.1:$PORT/health"; echo
