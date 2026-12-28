#!/bin/bash
# Undo 1.17.5 on the server: restore grave_xp.js, move keep_inventory.js out, take the building files out. Restart afterwards
# (daily restart is fine) so the scripts reload; the building files need no restart. Then reset GitHub main/next to 09a0b78.
V=/var/lib/pterodactyl/volumes/b37fcff5-1e25-48e2-ae08-ac12a063dbd5; B=$(cat /root/ranchandrails/last-backup-1.17.5.txt)
cp -a $B/grave_xp.js $V/kubejs/server_scripts/grave_xp.js && mv $V/kubejs/server_scripts/keep_inventory.js $B/keep_inventory.js.removed && echo "scripts restored from $B"
/root/ranchandrails/structs-20261228/undo.sh
