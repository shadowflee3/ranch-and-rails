#!/bin/bash
# Undo deploy.sh: move world/generated out of the world (kept in /root/ranchandrails/structs-removed-<date>). No restart needed:
# templates already in memory are identical to the mod's own after conversion; new loads read the mod jars again.
V=/var/lib/pterodactyl/volumes/b37fcff5-1e25-48e2-ae08-ac12a063dbd5; [ "${1:-}" = test ] && V=/root/rr-work/sandbox  # "undo.sh test" = on the test copy
[ -d $V/world/generated ] || { echo "nothing to undo"; exit 0; }
B=/root/ranchandrails/structs-removed-$(date -u +%Y%m%d-%H%M); mv $V/world/generated $B && echo "moved to $B"
