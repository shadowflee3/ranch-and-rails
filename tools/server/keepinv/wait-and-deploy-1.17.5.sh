#!/bin/bash
# Owner 2026-12-28 13:55 PT: "put it live when no one is on". Checks every 3 minutes; once nobody has been online for two
# checks in a row (outside 04:40-05:20 Pacific, the daily restart), runs deploy-1.17.5.sh and stops (up to 3 tries if a step aborts, e.g. someone joined). Gives up after 30 h.
# Log: /root/ranchandrails/deploy-1.17.5.log   Cancel: kill the process (pgrep -f wait-and-deploy-1.17.5)
UUID=b37fcff5-1e25-48e2-ae08-ac12a063dbd5; V=/var/lib/pterodactyl/volumes/$UUID; LOG=/root/ranchandrails/deploy-1.17.5.log
TOKEN=$(awk '/^token:/{print $2}' /etc/pterodactyl/config.yml); API=https://127.0.0.1:8080/api/servers/$UUID
log(){ echo "$(date -u '+%F %T') $*" >> $LOG; }
online(){ local N=$(wc -l < $V/logs/latest.log); curl -sk -m 15 -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -X POST "$API/commands" -d '{"commands":["list"]}' >/dev/null; sleep 3; tail -n +$N $V/logs/latest.log | grep -o "There are [0-9]* of" | tail -1 | grep -o "[0-9]*" | head -1; }
log "waiting for an empty server"; ZERO=0; TRY=0; END=$(( $(date +%s) + 30*3600 ))
while [ $(date +%s) -lt $END ]; do
  H=$((10#$(TZ=America/Los_Angeles date +%H%M)))
  if [ $H -ge 440 ] && [ $H -le 520 ]; then ZERO=0; sleep 180; continue; fi
  ON=$(online)
  if [ "${ON:-x}" = "0" ]; then ZERO=$((ZERO+1)); else ZERO=0; fi
  if [ $ZERO -ge 2 ]; then
    log "nobody online for 2 checks - deploying (try $((TRY+1)))"; /root/ranchandrails/deploy-1.17.5.sh >> $LOG 2>&1; RC=$?; log "deploy script exit $RC"
    [ $RC -eq 0 ] && exit 0
    TRY=$((TRY+1)); ZERO=0; [ $TRY -ge 3 ] && { log "stopping after 3 failed tries - needs a look"; exit 1; }
  fi
  sleep 180
done
log "gave up after 30 h without an empty server"
