#!/bin/bash
# prepare a freshly synced sandbox for an update test: no chunky pause, GriefLogger db copy,
# ComputerCraft http off (keeps the copy away from the turtle dashboard), registry dump script
set -e
S=/root/rr-work/sandbox; V=/var/lib/pterodactyl/volumes/b37fcff5-1e25-48e2-ae08-ac12a063dbd5
[ -f $S/kubejs/server_scripts/chunky_pause.js ] && mv $S/kubejs/server_scripts/chunky_pause.js /root/rr-work/structs/chunky_pause.js.sandbox-off-$(date +%s)
python3 -c "import sqlite3;s=sqlite3.connect('file:$V/config/grieflogger/database.db?mode=ro',uri=True);d=sqlite3.connect('$S/config/grieflogger/database.db');s.backup(d);d.close()"
chown 998:995 $S/config/grieflogger/database.db
sed -i '0,/^\tenabled = true/s//\tenabled = false/; s/^\twebsocket_enabled = true/\twebsocket_enabled = false/' $S/config/computercraft-server.toml
cp /root/rr-work/upd/zz_rr_regdump.js $S/kubejs/server_scripts/
diff $V/config/computercraft-server.toml $S/config/computercraft-server.toml | grep -c enabled
