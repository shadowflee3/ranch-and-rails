#!/bin/bash
# Put the Underminer back: restore config/amc.json from the backup deploy.sh made. Takes effect at the next restart.
set -e
V=/var/lib/pterodactyl/volumes/b37fcff5-1e25-48e2-ae08-ac12a063dbd5; B=$(cat /root/ranchandrails/underminer/last-backup.txt)
cp -p $B $V/config/amc.json; grep -n '"underminerSpawnWeight"' $V/config/amc.json; echo "restored from $B (restart the server to apply)"
