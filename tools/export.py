#!/usr/bin/env python3
"""Export Ranch & Rails into installable packs.

dist/RanchAndRails-<ver>-curseforge.zip  CurseForge app import (manifest.json; CurseForge mods by id,
                                          Modrinth-only jars inside overrides/mods)
dist/RanchAndRails-<ver>.mrpack           Prism Launcher / Modrinth app (download links + hashes, no jars)
dist/RanchAndRails-<ver>-server.zip       Server: server-side mods, configs, scripts, quests, start script

These bundle some third-party jars, so they are for the private server group only. Don't post them publicly.
"""
import hashlib, json, os, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE, OVR, DIST = (os.path.join(ROOT, d) for d in ("cache", "overrides", "dist"))
VERSION = sys.argv[1] if len(sys.argv) > 1 else "1.0.0"
NEOFORGE = "21.1.268"
NAME = "Ranch & Rails"
lock = json.load(open(os.path.join(ROOT, "pack", "mods.lock.json")))
os.makedirs(DIST, exist_ok=True)


def add_tree(z, src, prefix, skip=()):
    for base, _, files in os.walk(src):
        for f in files:
            full = os.path.join(base, f)
            rel = os.path.relpath(full, src)
            if any(rel.startswith(s) for s in skip):
                continue
            z.write(full, os.path.join(prefix, rel))


def client_side_only(m):
    return m["side"] == "client"


# ---- CurseForge zip ----
cf = os.path.join(DIST, f"RanchAndRails-{VERSION}-curseforge.zip")
files = []
with zipfile.ZipFile(cf, "w", zipfile.ZIP_DEFLATED) as z:
    for m in lock["mods"]:
        if m["source"] == "curseforge":
            files.append({"projectID": int(m["id"]), "fileID": int(m["version"]), "required": True})
        else:
            z.write(os.path.join(CACHE, m["file"]), f"overrides/mods/{m['file']}")
    add_tree(z, OVR, "overrides")
    manifest = {"minecraft": {"version": "1.21.1", "modLoaders": [{"id": f"neoforge-{NEOFORGE}", "primary": True}]},
                "manifestType": "minecraftModpack", "manifestVersion": 1, "name": NAME, "version": VERSION,
                "author": "Joshua Doty", "files": files, "overrides": "overrides"}
    z.writestr("manifest.json", json.dumps(manifest, indent=2))
    z.writestr("modlist.html", "<ul>\n" + "\n".join(f"<li>{m['name']} ({m['version']})</li>" for m in lock["mods"]) + "\n</ul>\n")
print("wrote", cf, f"({len(files)} CurseForge refs)")

# ---- Modrinth mrpack ----
mr = os.path.join(DIST, f"RanchAndRails-{VERSION}.mrpack")
with zipfile.ZipFile(mr, "w", zipfile.ZIP_DEFLATED) as z:
    entries = []
    for m in lock["mods"]:
        data = open(os.path.join(CACHE, m["file"]), "rb").read()
        entries.append({"path": f"mods/{m['file']}",
                        "hashes": {"sha1": hashlib.sha1(data).hexdigest(), "sha512": hashlib.sha512(data).hexdigest()},
                        "env": {"client": "unsupported" if m["side"] == "server" else "required",
                                "server": "unsupported" if client_side_only(m) else "required"},
                        "downloads": [m["url"]], "fileSize": len(data)})
    index = {"formatVersion": 1, "game": "minecraft", "versionId": VERSION, "name": NAME,
             "summary": "SWEM horses, Create and Aeronautics, heavy tech, cozy farming, gated quests.",
             "files": entries, "dependencies": {"minecraft": "1.21.1", "neoforge": NEOFORGE}}
    z.writestr("modrinth.index.json", json.dumps(index, indent=1))
    add_tree(z, OVR, "overrides")
print("wrote", mr)

# ---- Server zip ----
sv = os.path.join(DIST, f"RanchAndRails-{VERSION}-server.zip")
start = f"""#!/bin/sh
# Ranch & Rails server start script. First run downloads and installs NeoForge {NEOFORGE}.
set -e
cd "$(dirname "$0")"
if [ ! -f run.sh ]; then
  curl -L -o neoforge-installer.jar https://maven.neoforged.net/releases/net/neoforged/neoforge/{NEOFORGE}/neoforge-{NEOFORGE}-installer.jar
  java -jar neoforge-installer.jar --installServer .
  rm -f neoforge-installer.jar
fi
[ -f user_jvm_args.txt ] && grep -q Xmx user_jvm_args.txt || echo "-Xms4G -Xmx8G" >> user_jvm_args.txt
exec ./run.sh nogui
"""
with zipfile.ZipFile(sv, "w", zipfile.ZIP_DEFLATED) as z:
    n = 0
    for m in lock["mods"]:
        if not client_side_only(m):
            z.write(os.path.join(CACHE, m["file"]), f"mods/{m['file']}")
            n += 1
    add_tree(z, OVR, "", skip=("kubejs/assets",))
    # Server-only settings (backups, map, logging...) that players' launchers should not download.
    if os.path.isdir(os.path.join(ROOT, "server-overrides")):
        add_tree(z, os.path.join(ROOT, "server-overrides"), "")
    zi = zipfile.ZipInfo("start.sh"); zi.external_attr = 0o755 << 16
    z.writestr(zi, start)
    z.writestr("server.properties", "motd=Ranch & Rails\nview-distance=10\nsimulation-distance=8\nallow-flight=true\nspawn-protection=0\n")
print("wrote", sv, f"({n} server mods)")
for f in (cf, mr, sv):
    print(f"  {os.path.basename(f)}: {os.path.getsize(f) / 1e6:.1f} MB")
