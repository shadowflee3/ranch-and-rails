#!/usr/bin/env python3
"""Read-only: compare pack/mods.lock.json with the newest 1.21.1 NeoForge file of each mod (same pick rules as
build.py resolve: newest release, else beta, else alpha; pins kept). Writes nothing in pack/.
Output: cache/updates.json and a table. Usage: python3 tools/check_updates.py"""
import json, os, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build
ROOT = build.ROOT
spec = {(m["source"], str(m["id"])): m for m in json.load(open(os.path.join(ROOT, "pack", "mods.json")))["mods"]}
lock = json.load(open(os.path.join(ROOT, "pack", "mods.lock.json")))["mods"]
out = []
for e in lock:
    m = spec.get((e["source"], str(e["id"])), {})
    pin = m.get("pin")
    try:
        if e["source"] == "modrinth":
            vs = build.mr_versions(e["id"]); v = build.pick(vs)
            if not v: raise Exception("no 1.21.1 NeoForge build")
            f = next((x for x in v["files"] if x.get("primary")), v["files"][0])
            new = {"version": v["version_number"], "type": v["version_type"], "date": v["date_published"][:10], "file": f["filename"],
                   "url": f["url"], "sha1": f["hashes"]["sha1"], "changelog": (v.get("changelog") or "")[:6000],
                   "deps": [d.get("project_id") for d in v["dependencies"] if d["dependency_type"] == "required"]}
        else:
            files = build.cf_files(e["id"])
            rel = [x for x in files if x.get("releaseType") == 1] or files
            f = sorted(rel, key=lambda x: x["dateCreated"], reverse=True)[0]
            fid = f["id"]
            new = {"version": str(fid), "type": {1: "release", 2: "beta", 3: "alpha"}.get(f.get("releaseType"), "?"), "date": f["dateCreated"][:10],
                   "file": f["fileName"], "url": f"https://edge.forgecdn.net/files/{fid // 1000}/{fid % 1000}/{urllib.parse.quote(f['fileName'])}", "sha1": None}
    except Exception as ex:
        out.append({"name": e["name"], "err": str(ex)}); print(f"!! {e['name']}: {ex}"); continue
    changed = new["file"] != e["file"]
    out.append({"name": e["name"], "source": e["source"], "id": e["id"], "side": e.get("side"), "pin": pin, "cur": {k: e.get(k) for k in ("version", "file", "date", "type")}, "new": new, "changed": changed})
    if changed: print(f"{'PINNED ' if pin else ''}{e['name']:34} {e['file'][:40]:40} -> {new['file'][:45]:45} {new['date']} {new['type']}")
os.makedirs(os.path.join(ROOT, "cache"), exist_ok=True)
json.dump(out, open(os.path.join(ROOT, "cache", "updates.json"), "w"), indent=1)
print(sum(1 for x in out if x.get("changed")), "changed of", len(out))
