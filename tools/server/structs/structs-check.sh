#!/bin/bash
# Check that When Dungeons Arise and Dungeons and Taverns are still the exact jars the pre-converted building files in
# world/generated were made from (2026-12-28). After an update of either mod the old copies would hide its new buildings:
# then remake them on the test copy (tools/zz_test_structs.js.sandbox-only, "rrst convert") or run structs-20261228/undo.sh.
V=/var/lib/pterodactyl/volumes/b37fcff5-1e25-48e2-ae08-ac12a063dbd5; M=/root/ranchandrails/structs-20261228/structs-manifest.json
python3 - "$V" "$M" <<'PY'
import sys,json,hashlib,os
V,M=sys.argv[1],sys.argv[2]; bad=0
for j in json.load(open(M))['jars']:
    if not set(j['namespaces'])&{'dungeons_arise','nova_structures'}: continue
    p=os.path.join(V,'mods',j['jar'])
    if not os.path.exists(p): print('CHANGED: %s is no longer in mods/'%j['jar']); bad=1; continue
    if hashlib.sha1(open(p,'rb').read()).hexdigest()!=j['sha1']: print('CHANGED: %s differs'%j['jar']); bad=1; continue
    print('ok: %s'%j['jar'])
sys.exit(bad)
PY
