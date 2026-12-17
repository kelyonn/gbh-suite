#!/bin/bash
# Restart the GBH dashboard so it picks up template and code changes.
#
# The server runs as the com.kalyan.gbh.server LaunchAgent with KeepAlive on,
# so killing the process by hand only races launchd. Ask launchd instead.
LABEL="com.kalyan.gbh.server"

if ! launchctl print "gui/$UID/$LABEL" &>/dev/null; then
    echo "❌ $LABEL isn't loaded. Run: bash installer.sh" >&2
    exit 1
fi

launchctl kickstart -k "gui/$UID/$LABEL"
echo "✅ Dashboard restarting at http://127.0.0.1:2525"
