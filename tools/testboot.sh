#!/bin/bash
# Sync server-side mods + overrides into the sandbox test server, boot it with a console FIFO,
# wait for "Done", run any commands given in $1 (file, one per line), then stop.
set -u
SRV=/home/claude/testserver; PACK=/home/claude/ranch-and-rails
cd "$SRV"
rm -rf mods && mkdir mods
python3 -I - <<'PY'
import json,shutil
lock=json.load(open('/home/claude/ranch-and-rails/pack/mods.lock.json'))
for m in lock['mods']:
    if m['side']!='client': shutil.copy('/home/claude/ranch-and-rails/cache/'+m['file'],'mods/')
PY
[ -d "$PACK/overrides" ] && cp -r "$PACK/overrides/." "$SRV/"
[ -d "$PACK/server-overrides" ] && cp -r "$PACK/server-overrides/." "$SRV/"
rm -f console.fifo; mkfifo console.fifo
( exec 3>console.fifo; while [ ! -f stop.flag ]; do sleep 1; done; echo stop >&3; sleep 60 ) &
HOLD=$!
rm -f stop.flag
./run.sh nogui < console.fifo > boot.log 2>&1 &
PID=$!
for i in $(seq 1 600); do grep -q "Done (" boot.log && break; kill -0 $PID 2>/dev/null || break; sleep 1; done
grep -E "Done \(" boot.log || echo "NO DONE LINE"
if [ -n "${1:-}" ] && [ -f "$1" ]; then
  while read -r c; do echo "$c" > /proc/$HOLD/fd/3 2>/dev/null || echo "$c" >> console.fifo; sleep 4; done < "$1"
fi
sleep 5; touch stop.flag; wait $PID; echo "server exited"
