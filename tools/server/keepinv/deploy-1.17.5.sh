#!/bin/bash
# Ranch & Rails 1.17.5 (2026-12-28, owner OK "put it live when no one is on"): only runs with 0 players online.
#  1. pre-converted building files -> world/generated (structs-20261228/deploy.sh, no restart needed)
#  2. keep_inventory.js (new, server-only) + grave_xp.js (skips keep-inventory players); needs a restart
#  3. after the restart: /keepinv add Tornadoboi12 and checks
# Undo: /root/ranchandrails/rollback-1.17.5.sh
set -uo pipefail
UUID=b37fcff5-1e25-48e2-ae08-ac12a063dbd5; V=/var/lib/pterodactyl/volumes/$UUID; ST=/root/ranchandrails/staged-1.17.5
TOKEN=$(awk '/^token:/{print $2}' /etc/pterodactyl/config.yml); API=https://127.0.0.1:8080/api/servers/$UUID
log(){ echo "$(date -u '+%F %T') $*"; }
api(){ curl -sk -m 15 -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -H "Accept: application/json" "$@"; }
cmd(){ api -X POST "$API/commands" -d "{\"commands\":[\"$1\"]}" >/dev/null; }
running(){ [ "$(docker inspect -f '{{.State.Running}}' $UUID 2>/dev/null)" = "true" ]; }
online(){ local N=$(wc -l < $V/logs/latest.log); cmd list; sleep 3; tail -n +$N $V/logs/latest.log | grep -o "There are [0-9]* of" | tail -1 | grep -o "[0-9]*" | head -1; }
(cd $ST && sha256sum -c --quiet SHA256SUMS) || { log "ABORT: staged files changed"; exit 1; }
ON=$(online); log "players online: ${ON:-unknown}"; [ "${ON:-x}" = "0" ] || { log "ABORT: players online"; exit 1; }
B=/root/ranchandrails/bak-1.17.5-$(date -u +%Y%m%d-%H%M); mkdir -p $B
cp -a $V/kubejs/server_scripts/grave_xp.js $B/ && cp -a $V/world/kubejs_persistent_data.nbt $B/ 2>/dev/null; cp -a $V/world/level.dat $B/; echo $B > /root/ranchandrails/last-backup-1.17.5.txt; log "backup in $B"
# 1. building files (its own script checks the jars, the file hashes and players again)
if [ -e $V/world/generated ]; then log "world/generated already there, skipping buildings"; else /root/ranchandrails/structs-20261228/deploy.sh || { log "ABORT: building files step failed"; exit 1; }; fi
# 2. scripts + restart
/root/ranchandrails/lagprofile.sh stop >/dev/null 2>&1 || true
ON=$(online); [ "${ON:-x}" = "0" ] || { log "ABORT before restart: players online (building files are in, scripts not)"; /root/ranchandrails/lagprofile.sh start >/dev/null 2>&1; exit 1; }
cp $ST/grave_xp.js $ST/keep_inventory.js $V/kubejs/server_scripts/ && chown 998:995 $V/kubejs/server_scripts/grave_xp.js $V/kubejs/server_scripts/keep_inventory.js; log "scripts copied"
cmd save-all; sleep 8; api -X POST "$API/power" -d '{"action":"stop"}' >/dev/null; log "stop sent"
for i in $(seq 1 60); do running || break; if grep -q "All dimensions are saved" $V/logs/latest.log 2>/dev/null; then SAVED=${SAVED:-$i}; [ $((i - SAVED)) -ge 18 ] && { log "saved, container still up - docker stop"; docker stop -t 30 $UUID >/dev/null; break; }; fi; sleep 5; done
running && { log "ERROR: still running after 5 minutes"; exit 1; }
sleep 5; api -X POST "$API/power" -d '{"action":"start"}' >/dev/null; log "start sent"
for i in $(seq 1 72); do grep -q "Done (" $V/logs/latest.log 2>/dev/null && ! grep -q "All dimensions are saved" $V/logs/latest.log && break; sleep 5; done
grep -a "Done (" $V/logs/latest.log | cut -c1-100; sleep 30; /root/ranchandrails/lagprofile.sh start >/dev/null 2>&1; log "lag profiler started"
# 3. player + checks
K=$V/logs/kubejs/server.log; N=$(wc -l < $K); M=$(wc -l < $V/logs/latest.log)
cmd "keepinv add Tornadoboi12"; sleep 2; cmd "keepinv list"; cmd "gamerule keepInventory"; sleep 3
grep -a "Loaded .* KubeJS server scripts" $K | tail -1
tail -n +$N $K | grep -a "rr keepinv"
tail -n +$M $V/logs/latest.log | grep -a "Keep inventory\|keepInventory" | cut -c1-160
tail -n +$N $K | grep -q "add Tornadoboi12 ebf0fb4e-9596-403e-8a37-fee91046426c" && log "OK: Tornadoboi12 (ebf0fb4e-9596-403e-8a37-fee91046426c) listed" || log "CHECK: expected UUID not seen"
log "done"
