#!/bin/bash
# Run by ranchrails-lagsave.timer every 30 min (owner OK 2026-12-24): save the slow-tick spark profile so a lag spike
# is never lost (spark keeps only the last 60 min in memory), then delete saved profiles older than 7 days.
# Quiet: only runs while /root/ranchandrails/lagsave.enabled exists, which is created only after the server has been
# restarted with "disableResponseBroadcast": true in config/spark/config.json (so operators get no spark lines in chat).
set -u
V=/var/lib/pterodactyl/volumes/b37fcff5-1e25-48e2-ae08-ac12a063dbd5
[ -f /root/ranchandrails/lagsave.enabled ] || exit 0
grep -q '"disableResponseBroadcast": true' $V/config/spark/config.json || exit 0
# skip around the 05:00 PT daily restart (daily-restart.sh saves and restarts the profiler itself)
H=$((10#$(TZ=America/Los_Angeles date +%H%M))); [ $H -ge 450 ] && [ $H -le 510 ] && exit 0
# skip if the server is not up
docker ps -q --filter name=b37fcff5-1e25-48e2-ae08-ac12a063dbd5 | grep -q . || exit 0
/root/ranchandrails/lagprofile.sh save >/dev/null 2>&1
find $V/config/spark -maxdepth 1 -type f -name 'profile-*.sparkprofile' -mtime +7 -delete
