#!/bin/bash
# Auto-start services for opencode container (run by index.js at boot)
cd /home/container || exit 0
export PATH="$HOME/bin:$PATH"
mkdir -p logs
# Caddy reverse proxy :25814 -> 127.0.0.1:4096
nohup ./bin/caddy run --config Caddyfile >> logs/caddy.log 2>&1 &
# opencode web
OPENCODE_SERVER_USERNAME=${OPENCODE_SERVER_USERNAME:-opencode} OPENCODE_SERVER_PASSWORD=${OPENCODE_SERVER_PASSWORD:?set OPENCODE_SERVER_PASSWORD} \
  nohup ./node_modules/.bin/opencode web --port 4096 --hostname 127.0.0.1 >> logs/opencode.log 2>&1 &
# Tailscale userspace (state already authorized)
nohup ./bin/tailscaled --tun=userspace-networking --state=.ts/tailscaled.state --socket=.ts/tailscaled.sock --port=41641 >> logs/tailscaled.log 2>&1 &
sleep 4
./bin/tailscale --socket=.ts/tailscaled.sock up --hostname=solare-opencode --accept-dns=false >> logs/tailscale-up.log 2>&1 &
echo "[init] services started"
