#!/bin/bash
# Ranch & Rails lag profiler (spark, slow ticks only). Added 2026-12-23 at the owner's request ("Profile the next lag").
#   lagprofile.sh start   start spark recording only ticks slower than 500 ms (no upload, nothing leaves the server)
#   lagprofile.sh save    stop, save the recording to config/spark/profile-*.sparkprofile, then start a new one
#   lagprofile.sh stop    stop and save, do not restart (used by daily-restart.sh before the restart)
#   lagprofile.sh read    print where the time went in the newest saved profile (tools/sparkread.py)
set -u
UUID=b37fcff5-1e25-48e2-ae08-ac12a063dbd5; V=/var/lib/pterodactyl/volumes/$UUID
TOKEN=$(awk '/^token:/{print $2}' /etc/pterodactyl/config.yml)
cmd(){ curl -sk -m 15 -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -H "Accept: application/json" -X POST https://127.0.0.1:8080/api/servers/$UUID/commands -d "{\"commands\":[\"$1\"]}" >/dev/null; }
START='spark profiler start --only-ticks-over 500'
case "${1:-}" in
  start) cmd "$START" ;;
  stop)  cmd "spark profiler stop --save-to-file"; sleep 10 ;;
  save)  cmd "spark profiler stop --save-to-file"; sleep 10; cmd "$START" ;;
  read)  F=$(ls -t $V/config/spark/profile-*.sparkprofile 2>/dev/null | head -1); [ -n "$F" ] || { echo "no saved profile"; exit 1; }
         echo "$F"; python3 /root/ranchandrails/tools/sparkread.py "$F" ;;
  *) echo "usage: $0 start|save|stop|read"; exit 2 ;;
esac
grep -a "⚡" $V/logs/latest.log | tail -3
