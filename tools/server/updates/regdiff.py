# Diff two rr_regdump.json files: every registry id that is gone or new. Usage: regdiff.py before.json after.json
import json,sys
a=json.load(open(sys.argv[1]))['registries']; b=json.load(open(sys.argv[2]))['registries']
for k in sorted(set(a)|set(b)):
    ra=set(a.get(k,[])); rb=set(b.get(k,[])); rem=sorted(ra-rb); add=sorted(rb-ra)
    if rem or add: print(f'{k}: REMOVED {len(rem)} {rem[:30]} | added {len(add)} {add[:15]}')
