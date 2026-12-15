#!/bin/sh
# Replicas Desktop (Electron) — userland install wrapper (Python container)
LIBS="$HOME/.local/opt/rep-libs"
export LD_LIBRARY_PATH="$LIBS/usr/lib/x86_64-linux-gnu:$LIBS/usr/lib:$LD_LIBRARY_PATH"
export XDG_DATA_DIRS="$LIBS/usr/share:${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
export LD_PRELOAD="$LIBS/xkb_shim.so${LD_PRELOAD:+:$LD_PRELOAD}"
if [ -z "$DISPLAY" ]; then
  export DISPLAY=:99
  if ! pgrep -x Xvfb >/dev/null 2>&1; then
    "$LIBS/usr/bin/Xvfb" :99 -screen 0 1440x900x24 -nolisten tcp -xkbdir "$LIBS/usr/share/X11/xkb" >/dev/null 2>&1 &
    sleep 1.5
  fi
fi
exec "$HOME/.local/opt/Replicas/replicas-desktop" --no-sandbox "$@"
