#!/bin/bash
# Put the pre-converted building files (When Dungeons Arise + Dungeons and Taverns, 4,086 files, made by the game on the
# test copy 2026-12-28) into the live world as world/generated/. Server-side only; players download nothing.
# The game reads world/generated before the mod jars, so these replace the old-format files it would otherwise convert
# on the server thread. No restart needed: the folder appears in one rename. Run only with nobody online.
set -u
V=/var/lib/pterodactyl/volumes/b37fcff5-1e25-48e2-ae08-ac12a063dbd5; [ "${1:-}" = test ] && V=/root/rr-work/sandbox  # 'deploy.sh test' = dry run on the stopped test copy, no player check
 F=b37fcff5-1e25-48e2-ae08-ac12a063dbd5; D=/root/ranchandrails/structs-20261228
T=$(grep -E '^\s*token:' /etc/pterodactyl/config.yml|head -1|awk '{print $2}'|tr -d '"')
log(){ echo "[$(date -u +%T)] $*"; }
[ -e $V/world/generated ] && { log "ABORT: world/generated already exists"; exit 1; }
/root/ranchandrails/structs-check.sh || { log "ABORT: mod jars differ from the ones the files were made from"; exit 1; }
(cd $D/stage && sha256sum -c --quiet ../files.sha256) || { log "ABORT: staged files changed"; exit 1; }
if [ "${1:-}" != test ]; then
N=$(wc -l < $V/logs/latest.log); curl -sk -X POST -H "Authorization: Bearer $T" -H 'Content-Type: application/json' https://127.0.0.1:8080/api/servers/$F/commands -d '{"commands":["list"]}' >/dev/null; sleep 3
ON=$(tail -n +$N $V/logs/latest.log | grep -o "There are [0-9]* of" | tail -1 | grep -o "[0-9]*" | head -1)
log "players online: ${ON:-unknown}"; [ "${ON:-x}" != "0" ] && { log "ABORT: players online"; exit 1; }
fi
rm -rf $V/world/.generated-staging; cp -a $D/stage $V/world/.generated-staging && chown -R 998:995 $V/world/.generated-staging
(cd $V/world/.generated-staging && sha256sum -c --quiet $D/files.sha256) || { log "ABORT: copy check failed"; rm -rf $V/world/.generated-staging; exit 1; }
mv $V/world/.generated-staging $V/world/generated && log "world/generated in place: $(find $V/world/generated -name '*.nbt' | wc -l) files"
