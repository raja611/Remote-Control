#!/bin/bash
# One-time setup for Remote Control.
#  - installs Tailscale (private network between your Mac and phone)
#  - registers the server with launchd so it starts at login and restarts if it crashes
# Safe to run again: it reinstalls the launch agent and restarts the server.
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
LABEL="com.local.remotecontrol"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
PY="$(command -v python3)"

if [ -z "$PY" ]; then
  echo "python3 not found. Install it from https://www.python.org/downloads/ and run this again." >&2
  exit 1
fi

if ! [ -d /Applications/Tailscale.app ]; then
  if command -v brew >/dev/null; then
    brew install --cask tailscale
  else
    echo "Install Tailscale from https://tailscale.com/download/mac, then run this again." >&2
    exit 1
  fi
fi
echo ">> Make sure the Tailscale app is open and signed in (same account as on your phone)."

mkdir -p "$HOME/Library/LaunchAgents"
cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array>
    <string>$PY</string><string>$DIR/server.py</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>$DIR/server.log</string>
  <key>StandardErrorPath</key><string>$DIR/server.log</string>
</dict></plist>
EOF
launchctl unload "$PLIST" 2>/dev/null || true
: > "$DIR/server.log"
launchctl load "$PLIST"

echo ">> Waiting for the server to start..."
for _ in $(seq 1 30); do
  if grep -q "Open on phone" "$DIR/server.log" 2>/dev/null; then break; fi
  sleep 1
done
echo ">> Open this on your phone (keep it private, it contains your access token):"
grep "Open on phone" "$DIR/server.log" | tail -n 1
echo ">> If it doesn't work yet, give Python 'Screen Recording' and 'Accessibility' permission (see README)."
