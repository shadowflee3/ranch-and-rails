#!/usr/bin/env python3
"""Write the auto-update pack (packwiz format) into packwiz/ and the one-time Prism instance into prism/.

packwiz/pack.toml       what Prism's pre-launch step reads (via packwiz-installer)
packwiz/index.toml      every file with its sha256
packwiz/mods/*.pw.toml  one per mod: download URL + sha1 (jars are never stored here)
packwiz/<overrides>     configs, quests, KubeJS scripts and assets, copied as-is

Usage: python3 tools/packwiz.py <version> <raw base url>
"""
import hashlib, json, os, re, shutil, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "packwiz")
VERSION = sys.argv[1] if len(sys.argv) > 1 else "1.1.0"
BASE = sys.argv[2].rstrip("/") if len(sys.argv) > 2 else "https://raw.githubusercontent.com/shadowflee3/ranch-and-rails/main/packwiz"
NEOFORGE = "21.1.268"
lock = json.load(open(os.path.join(ROOT, "pack", "mods.lock.json")))


def q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


if os.path.exists(OUT):
    shutil.rmtree(OUT)
os.makedirs(os.path.join(OUT, "mods"))

entries = []
slugs = set()
for m in lock["mods"]:
    slug = re.sub(r"[^a-z0-9]+", "-", str(m["id"] if m["source"] == "modrinth" else m["name"]).lower()).strip("-")
    while slug in slugs:
        slug += "-x"
    slugs.add(slug)
    rel = f"mods/{slug}.pw.toml"
    body = (f"name = {q(m['name'])}\nfilename = {q(m['file'])}\nside = {q(m['side'])}\n\n"
            f"[download]\nurl = {q(m['url'])}\nhash-format = \"sha1\"\nhash = {q(m['sha1'])}\n")
    open(os.path.join(OUT, rel), "w").write(body)
    entries.append((rel, True))

# overrides: everything players need (configs, quests, KubeJS scripts and assets)
src = os.path.join(ROOT, "overrides")
for base, _, files in os.walk(src):
    for f in files:
        rel = os.path.relpath(os.path.join(base, f), src).replace(os.sep, "/")
        dst = os.path.join(OUT, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(base, f), dst)
        entries.append((rel, False))

# Files the player may change themselves: installed only if missing, never overwritten on update.
PRESERVE = {"servers.dat"}

idx = 'hash-format = "sha256"\n'
for rel, meta in sorted(entries):
    idx += f"\n[[files]]\nfile = {q(rel)}\nhash = {q(sha256(os.path.join(OUT, rel)))}\n"
    if meta:
        idx += "metafile = true\n"
    if rel in PRESERVE:
        idx += "preserve = true\n"
open(os.path.join(OUT, "index.toml"), "w").write(idx)

pack = (f'name = "Ranch & Rails"\nauthor = "Joshua Doty"\nversion = {q(VERSION)}\npack-format = "packwiz:1.1.0"\n\n'
        f'[index]\nfile = "index.toml"\nhash-format = "sha256"\nhash = {q(sha256(os.path.join(OUT, "index.toml")))}\n\n'
        f'[versions]\nminecraft = "1.21.1"\nneoforge = {q(NEOFORGE)}\n')
open(os.path.join(OUT, "pack.toml"), "w").write(pack)
print(f"packwiz: {len([e for e in entries if e[1]])} mods, {len([e for e in entries if not e[1]])} other files -> {OUT}")

# one-time Prism instance: NeoForge + a pre-launch step that syncs the pack on every launch
boot = os.path.join(ROOT, "cache", "packwiz-installer-bootstrap.jar")
if os.path.exists(boot):
    os.makedirs(os.path.join(ROOT, "prism"), exist_ok=True)
    zpath = os.path.join(ROOT, "prism", "RanchAndRails-Prism-autoupdate.zip")
    cfg = ("InstanceType=OneSix\nname=Ranch & Rails\niconKey=default\n"
           "OverrideCommands=true\n"
           f'PreLaunchCommand="$INST_JAVA" -jar packwiz-installer-bootstrap.jar {BASE}/pack.toml\n'
           "OverrideMemory=true\nMinMemAlloc=2048\nMaxMemAlloc=8192\n")
    mmc = {"components": [{"uid": "net.minecraft", "version": "1.21.1", "important": True},
                          {"uid": "net.neoforged", "version": NEOFORGE}], "formatVersion": 1}
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("Ranch & Rails/instance.cfg", cfg)
        z.writestr("Ranch & Rails/mmc-pack.json", json.dumps(mmc, indent=1))
        z.write(boot, "Ranch & Rails/.minecraft/packwiz-installer-bootstrap.jar")
    print("prism instance:", zpath)
else:
    print("NOTE: cache/packwiz-installer-bootstrap.jar missing; Prism instance not built")
