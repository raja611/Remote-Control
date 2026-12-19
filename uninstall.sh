#!/bin/bash
# Stops the server and removes it from login items. Leaves this folder and Tailscale alone.
PLIST="$HOME/Library/LaunchAgents/com.local.remotecontrol.plist"
launchctl unload "$PLIST" 2>/dev/null || true
rm -f "$PLIST"
echo "Remote Control stopped and removed from startup."
