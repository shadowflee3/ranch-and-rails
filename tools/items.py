#!/usr/bin/env python3
"""List mod ids and English item/block names from every cached jar (including nested jar-in-jar files).
Writes pack/item-index.json: {namespace: {id: english name}} used to check ids in scripts and quests."""
import io, json, os, re, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "cache")
index = {}


def walk(zf, depth=0):
    for n in zf.namelist():
        m = re.match(r"assets/([a-z0-9_.-]+)/lang/en_us\.json$", n)
        if m:
            try:
                d = json.loads(zf.read(n).decode("utf-8", "replace"))
            except Exception:
                continue
            for k, v in d.items():
                km = re.match(r"(item|block)\.([a-z0-9_.-]+)\.([a-z0-9_/.-]+)$", k)
                if km and isinstance(v, str):
                    index.setdefault(km.group(2), {})[km.group(3)] = v
        if depth < 2 and n.startswith("META-INF/jarjar/") and n.endswith(".jar"):
            try:
                walk(zipfile.ZipFile(io.BytesIO(zf.read(n))), depth + 1)
            except Exception:
                pass


for f in sorted(os.listdir(CACHE)):
    if f.endswith(".jar"):
        walk(zipfile.ZipFile(os.path.join(CACHE, f)))
json.dump(index, open(os.path.join(ROOT, "pack", "item-index.json"), "w"), indent=0, sort_keys=True)
if len(sys.argv) > 1:
    for ns in sys.argv[1:]:
        print(f"== {ns}: {len(index.get(ns, {}))}")
        for k, v in sorted(index.get(ns, {}).items()):
            print(f"   {ns}:{k} = {v}")
else:
    for ns, items in sorted(index.items()):
        print(f"{ns:28} {len(items)}")
