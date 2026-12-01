#!/usr/bin/env python3
"""Add only NEW mods to pack/mods.lock.json, leaving every already-locked mod untouched.

build.py resolve re-resolves the whole list (and would bump existing mods to newer builds).
This resolves just the mods.json entries that are not in the lock yet, plus any required
Modrinth dependencies that are not already locked, and appends them.

Usage: python3 tools/add_mods.py            (then: python3 tools/build.py download / check)
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

LOCK = os.path.join(build.PACK, "mods.lock.json")


def main():
    spec = json.load(open(os.path.join(build.PACK, "mods.json")))
    lock = json.load(open(LOCK))
    have = {(m["source"], str(m["id"])) for m in lock["mods"]}
    have_slugs = {str(m["id"]) for m in lock["mods"] if m["source"] == "modrinth"}
    queue = [dict(m, wanted_by="pack") for m in spec["mods"] if (m["source"], str(m["id"])) not in have]
    added = []
    while queue:
        m = queue.pop(0)
        key = (m["source"], str(m["id"]))
        if key in have:
            continue
        have.add(key)
        if m["source"] == "modrinth":
            v = build.pick(build.mr_versions(m["id"]), m.get("pin"))
            if not v:
                print(f"!! {m['name']}: no 1.21.1 NeoForge build"); continue
            f = next((x for x in v["files"] if x.get("primary")), v["files"][0])
            entry = {"name": m["name"], "group": m.get("group", "Libraries"), "source": "modrinth",
                     "id": m["id"], "version": v["version_number"], "type": v["version_type"],
                     "date": v["date_published"][:10], "file": f["filename"], "url": f["url"],
                     "sha1": f["hashes"]["sha1"], "side": m.get("side", "both"), "wanted_by": m["wanted_by"]}
            for d in v["dependencies"]:
                if d["dependency_type"] == "required" and d.get("project_id"):
                    p = build.mr_project(d["project_id"])
                    if p["slug"] in have_slugs:
                        continue
                    queue.append({"name": p["title"], "source": "modrinth", "id": p["slug"],
                                  "side": m.get("side", "both"), "group": "Libraries", "wanted_by": m["name"]})
        else:
            files = build.cf_files(m["id"])
            if m.get("pin"):
                files = [x for x in files if x["id"] == m["pin"]]
            rel = [x for x in files if x.get("releaseType") == 1] or files
            if not rel:
                print(f"!! {m['name']}: no 1.21.1 NeoForge file on CurseForge"); continue
            f = sorted(rel, key=lambda x: x["dateCreated"], reverse=True)[0]
            fid = f["id"]
            entry = {"name": m["name"], "group": m.get("group", "Libraries"), "source": "curseforge",
                     "id": m["id"], "version": str(fid),
                     "type": {1: "release", 2: "beta", 3: "alpha"}.get(f.get("releaseType"), "?"),
                     "date": f["dateCreated"][:10], "file": f["fileName"],
                     "url": f"https://edge.forgecdn.net/files/{fid // 1000}/{fid % 1000}/{build.urllib.parse.quote(f['fileName'])}",
                     "sha1": None, "side": m.get("side", "both"), "wanted_by": m["wanted_by"]}
        lock["mods"].append(entry)
        added.append(entry)
        print(f"  + {entry['name']:34} {entry['version'][:30]:30} {entry['date']} {entry['type']}")
    json.dump(lock, open(LOCK, "w"), indent=1)
    print(f"added {len(added)}; lock now {len(lock['mods'])} files")


if __name__ == "__main__":
    main()
