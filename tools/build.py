#!/usr/bin/env python3
"""Ranch & Rails pack builder.

resolve  -> pick a 1.21.1 NeoForge file for every mod in pack/mods.json (+ Modrinth required deps),
            write pack/mods.lock.json
download -> fetch every locked file into cache/ and verify its hash
check    -> open every jar, read META-INF/neoforge.mods.toml (and nested jar-in-jar files),
            and report any required dependency no jar provides
"""
import hashlib, io, json, os, re, sys, time, tomllib, urllib.parse, urllib.request, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "pack")
CACHE = os.path.join(ROOT, "cache")
UA = {"User-Agent": "ranch-and-rails-builder/0.1 (private modpack)"}
MC, LOADER = "1.21.1", "neoforge"


def get_json(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as f:
                return json.load(f)
        except Exception as e:
            if attempt == 3:
                raise
            time.sleep(2 + attempt * 3)


def mr_versions(slug):
    q = urllib.parse.urlencode({"loaders": json.dumps([LOADER]), "game_versions": json.dumps([MC])})
    return get_json(f"https://api.modrinth.com/v2/project/{slug}/version?{q}")


def mr_project(pid):
    return get_json(f"https://api.modrinth.com/v2/project/{pid}")


def pick(versions, pin=None):
    if pin:
        for v in versions:
            if v["version_number"] == pin:
                return v
        raise SystemExit(f"pinned version {pin} not found")
    for kind in ("release", "beta", "alpha"):
        for v in versions:  # API returns newest first
            if v["version_type"] == kind:
                return v
    return None


def cf_files(pid):
    d = get_json(f"https://www.curseforge.com/api/v1/mods/{pid}/files?gameVersion={MC}&pageSize=50")["data"]
    # the site filter is loose: keep only files that list exactly 1.21.1 and NeoForge
    return [f for f in d if MC in f.get("gameVersions", []) and "NeoForge" in f.get("gameVersions", [])]


def resolve():
    spec = json.load(open(os.path.join(PACK, "mods.json")))
    lock, seen, queue = [], set(), []
    for m in spec["mods"]:
        queue.append(dict(m, wanted_by="pack"))
    while queue:
        m = queue.pop(0)
        key = (m["source"], str(m["id"]))
        if key in seen:
            continue
        seen.add(key)
        if m["source"] == "modrinth":
            v = pick(mr_versions(m["id"]), m.get("pin"))
            if not v:
                print(f"!! {m['name']}: no 1.21.1 NeoForge build"); continue
            f = next((x for x in v["files"] if x.get("primary")), v["files"][0])
            entry = {"name": m["name"], "group": m.get("group", "Libraries"), "source": "modrinth",
                     "id": m["id"], "version": v["version_number"], "type": v["version_type"],
                     "date": v["date_published"][:10], "file": f["filename"], "url": f["url"],
                     "sha1": f["hashes"]["sha1"], "side": m.get("side", "both"), "wanted_by": m["wanted_by"]}
            for d in v["dependencies"]:
                if d["dependency_type"] == "required" and d.get("project_id"):
                    p = mr_project(d["project_id"])
                    queue.append({"name": p["title"], "source": "modrinth", "id": p["slug"],
                                  "side": m.get("side", "both"), "group": "Libraries", "wanted_by": m["name"]})
        else:
            files = cf_files(m["id"])
            if m.get("pin"):
                files = [x for x in files if x["id"] == m["pin"]]
            if not files:
                print(f"!! {m['name']}: no 1.21.1 NeoForge file on CurseForge"); continue
            files.sort(key=lambda x: (x.get("releaseType", 1), x["dateCreated"][::-1] and ""), reverse=False)
            rel = [x for x in files if x.get("releaseType") == 1] or files
            f = sorted(rel, key=lambda x: x["dateCreated"], reverse=True)[0]
            fid = f["id"]
            entry = {"name": m["name"], "group": m.get("group", "Libraries"), "source": "curseforge",
                     "id": m["id"], "version": str(fid), "type": {1: "release", 2: "beta", 3: "alpha"}.get(f.get("releaseType"), "?"),
                     "date": f["dateCreated"][:10], "file": f["fileName"],
                     "url": f"https://edge.forgecdn.net/files/{fid // 1000}/{fid % 1000}/{urllib.parse.quote(f['fileName'])}",
                     "sha1": None, "side": m.get("side", "both"), "wanted_by": m["wanted_by"]}
        lock.append(entry)
        print(f"   {entry['name']:34} {entry['version'][:30]:30} {entry['date']} {entry['type']}")
    json.dump({"minecraft": MC, "loader": LOADER, "mods": lock}, open(os.path.join(PACK, "mods.lock.json"), "w"), indent=1)
    print(f"locked {len(lock)} files")


def download():
    os.makedirs(CACHE, exist_ok=True)
    lock = json.load(open(os.path.join(PACK, "mods.lock.json")))
    for m in lock["mods"]:
        path = os.path.join(CACHE, m["file"])
        if not os.path.exists(path):
            req = urllib.request.Request(m["url"], headers=UA)
            with urllib.request.urlopen(req, timeout=180) as r:
                data = r.read()
            open(path, "wb").write(data)
        sha1 = hashlib.sha1(open(path, "rb").read()).hexdigest()
        if m["sha1"] and sha1 != m["sha1"]:
            os.remove(path)
            raise SystemExit(f"hash mismatch for {m['file']}")
        m["sha1"] = sha1
    json.dump(lock, open(os.path.join(PACK, "mods.lock.json"), "w"), indent=1)
    print(f"downloaded and verified {len(lock['mods'])} files")


def tomls(zf, depth=0):
    out = []
    names = zf.namelist()
    if "META-INF/neoforge.mods.toml" in names:
        try:
            out.append(tomllib.loads(zf.read("META-INF/neoforge.mods.toml").decode("utf-8", "replace")))
        except Exception as e:
            out.append({"_error": str(e)})
    if depth < 2:
        for n in names:
            if n.startswith("META-INF/jarjar/") and n.endswith(".jar"):
                try:
                    out += tomls(zipfile.ZipFile(io.BytesIO(zf.read(n))), depth + 1)
                except Exception:
                    pass
    return out


def check(side="server"):
    lock = json.load(open(os.path.join(PACK, "mods.lock.json")))
    provided = {"minecraft", "neoforge", "java", "forge", "javafml"}
    deps = []
    for m in lock["mods"]:
        if side == "server" and m["side"] == "client":
            continue
        zf = zipfile.ZipFile(os.path.join(CACHE, m["file"]))
        for t in tomls(zf):
            for mod in t.get("mods", []):
                provided.add(mod.get("modId"))
            for owner, lst in (t.get("dependencies") or {}).items():
                for d in lst if isinstance(lst, list) else []:
                    kind = d.get("type", "required" if d.get("mandatory", False) else "optional")
                    side_d = d.get("side", "BOTH").upper()
                    if kind.lower() == "required" and not (side == "server" and side_d == "CLIENT"):
                        deps.append((m["name"], owner, d.get("modId"), d.get("versionRange", "")))
    missing = [d for d in deps if d[2] not in provided]
    print(f"[{side}] {len(provided)} mod ids provided, {len(deps)} required links checked")
    for d in missing:
        print(f"   MISSING: {d[0]} ({d[1]}) needs {d[2]} {d[3]}")
    if not missing:
        print("   all required dependencies present")
    return missing


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd in ("resolve", "all"):
        resolve()
    if cmd in ("download", "all"):
        download()
    if cmd in ("check", "all"):
        check("server"); check("client")
