#!/bin/bash
# Turn off Underminer spawning (Alex's Mobs) on the live Ranch & Rails server: config/amc.json underminerSpawnWeight 50 -> 0.
# Takes effect at the next restart. Backs up the file first. Undo: ./undo.sh
set -e
V=/var/lib/pterodactyl/volumes/b37fcff5-1e25-48e2-ae08-ac12a063dbd5; F=$V/config/amc.json; B=/root/ranchandrails/underminer/amc.json.bak-$(date +%Y%m%d-%H%M)
grep -q '"underminerSpawnWeight": 50,' $F || { echo "amc.json does not say underminerSpawnWeight 50; nothing changed"; exit 1; }
cp -p $F $B; echo $B > /root/ranchandrails/underminer/last-backup.txt
sed -i 's/"underminerSpawnWeight": 50,/"underminerSpawnWeight": 0,/' $F
grep -n '"underminerSpawnWeight"' $F; echo "backup: $B (restart the server to apply)"
