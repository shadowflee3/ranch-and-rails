# Compare each updated jar with the one it replaces: blockstate, item model, world-gen and en_us block/item/entity names
# that disappear, plus dependency and bundled-jar changes. A file that disappears is only a hint; the registry dump decides.
# Run from the work folder that holds pack/, cache/updates.json (from tools/check_updates.py) and new/<jars>.
import json,zipfile,re,sys,os,io
L='/var/lib/pterodactyl/volumes/b37fcff5-1e25-48e2-ae08-ac12a063dbd5/mods'; C='/root/rr-work/client/mc/mods'
u=json.load(open('cache/updates.json')); lock={e['name']:e for e in json.load(open('pack/mods.lock.json'))['mods']}
def facts(path):
    z=zipfile.ZipFile(path); names=z.namelist(); f={'bs':set(),'im':set(),'wg':set(),'lang':set(),'deps':[], 'nested':[]}
    for n in names:
        m=re.match(r'assets/([^/]+)/blockstates/(.+)\.json$',n)
        if m: f['bs'].add(m.group(1)+':'+m.group(2))
        m=re.match(r'assets/([^/]+)/(?:models/item|items)/(.+)\.json$',n)
        if m: f['im'].add(m.group(1)+':'+m.group(2))
        m=re.match(r'data/([^/]+)/worldgen/(.+)\.json$',n)
        if m: f['wg'].add(m.group(1)+':'+m.group(2))
        if re.match(r'data/[^/]+/(structures?)/.+\.nbt$',n): f['wg'].add('nbt:'+n)
        if re.match(r'assets/[^/]+/lang/en_us\.json$',n):
            try: f['lang']|={k for k in json.loads(z.read(n).decode('utf-8','replace')) if re.match(r'(block|item|entity)\.[^.]+\.[^.]+$',k)}
            except Exception: pass
        if n.endswith('META-INF/neoforge.mods.toml'):
            t=z.read(n).decode('utf-8','replace')
            for blk in re.split(r'\[\[dependencies\.',t)[1:]:
                d=dict(re.findall(r'(\w+)\s*=\s*"([^"]*)"',blk))
                if 'modId' in d: f['deps'].append((d['modId'], d.get('versionRange',''), d.get('type','')))
        if n.startswith('META-INF/jarjar/') and n.endswith('.jar'): f['nested'].append(n.split('/')[-1])
    return f
for x in u:
    if x.get('err') or not x['changed'] or x.get('pin'): continue
    e=lock[x['name']]; old=next((p for p in (os.path.join(L,e['file']),os.path.join(C,e['file'])) if os.path.exists(p)),None)
    print('########',x['name'], e['file'],'->',x['new']['file'], '' if old else 'OLD JAR NOT FOUND')
    if not old: continue
    a=facts(old); b=facts('new/'+x['new']['file'])
    for k in ('bs','im','wg','lang'):
        rem=sorted(a[k]-b[k]); add=sorted(b[k]-a[k])
        if rem: print(f'  REMOVED {k} ({len(rem)}):', rem[:40])
        if add: print(f'  added {k} ({len(add)}):', add[:12])
    if a['deps']!=b['deps']: print('  deps old:',[d for d in a['deps'] if d not in b['deps']],'\n  deps new:',[d for d in b['deps'] if d not in a['deps']])
    if a['nested']!=b['nested']: print('  nested old:',a['nested'],'\n  nested new:',b['nested'])
