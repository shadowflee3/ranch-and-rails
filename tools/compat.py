import json, zipfile, io, re, sys, tomllib
LOCK='/home/claude/ranch-and-rails/pack/mods.lock.json'; CACHE='/home/claude/ranch-and-rails/cache/'
def vkey(v):
    v=re.split(r'[+]',v)[0]
    parts=re.split(r'[.\-_]',v); k=[]
    for p in parts:
        m=re.match(r'(\d+)(.*)',p)
        if m: k.append((1,int(m.group(1)),m.group(2)))
        elif p: k.append((0,0,p))
    return k
def cmp(a,b):
    ka,kb=vkey(a),vkey(b)
    # pre-release words (alpha/beta/rc/pre) sort below release
    for x,y in zip(ka,kb):
        if x!=y: return -1 if x<y else 1
    if len(ka)==len(kb): return 0
    longer=ka if len(ka)>len(kb) else kb; extra=longer[min(len(ka),len(kb))]
    pre = extra[0]==0 and re.match(r'(alpha|beta|rc|pre|snapshot)',extra[2],re.I)
    r = -1 if pre else 1
    return r if len(ka)>len(kb) else -r
def inrange(v,rng):
    rng=rng.strip()
    if rng in ('','*'): return True
    for part in re.findall(r'[\[\(][^\]\)]*[\]\)]',rng) or [rng]:
        if part[0] not in '[(':
            if cmp(v,part)>=0: return True
            continue
        lo,_,hi=part[1:-1].partition(',')
        if ',' not in part:  # exact [x]
            if cmp(v,lo)==0: return True
            continue
        ok=True
        if lo.strip():
            c=cmp(v,lo.strip()); ok&= c>0 or (c==0 and part[0]=='[')
        if hi.strip():
            c=cmp(v,hi.strip()); ok&= c<0 or (c==0 and part[-1]==']')
        if ok: return True
    return False
def mods_in(zb,src,out,depth=0):
    z=zipfile.ZipFile(io.BytesIO(zb))
    names=z.namelist()
    mf=z.read('META-INF/MANIFEST.MF').decode('utf8','replace') if 'META-INF/MANIFEST.MF' in names else ''
    implv=(re.search(r'Implementation-Version: *(\S+)',mf) or [None,None])[1]
    for tn in ('META-INF/neoforge.mods.toml',):
        if tn in names:
            try: t=tomllib.loads(z.read(tn).decode('utf8','replace'))
            except Exception as e: print('!! toml',src,e); continue
            for m in t.get('mods',[]):
                v=str(m.get('version','0'))
                if '${file.jarVersion}' in v: v=implv or '0'
                mid=m['modId']; deps=t.get('dependencies',{}).get(mid,[])
                out.append(dict(id=mid,ver=v,src=src,deps=deps,nested=depth>0))
    for n in names:
        if n.startswith('META-INF/jarjar/') and n.endswith('.jar'):
            mods_in(z.read(n),src+' > '+n.split('/')[-1],out,depth+1)
def collect(side):
    out=[]
    for m in json.load(open(LOCK))['mods']:
        if side=='server' and m['side']=='client': continue
        if side=='client' and m['side']=='server': continue
        mods_in(open(CACHE+m['file'],'rb').read(),m['file'],out)
    best={}
    for m in out:  # jarjar: highest version wins
        if m['id'] not in best or cmp(m['ver'],best[m['id']]['ver'])>0: best[m['id']]=m
    best.setdefault('minecraft',dict(id='minecraft',ver='1.21.1',src='game',deps=[]))
    best.setdefault('neoforge',dict(id='neoforge',ver='21.1.268',src='game',deps=[]))
    best.setdefault('java',dict(id='java',ver='21',src='game',deps=[]))
    return best,out
for side in ('client','server'):
    best,allm=collect(side); probs=[]
    for m in best.values():
        for d in m['deps']:
            did=d.get('modId'); typ=str(d.get('type','required' if d.get('mandatory') else 'optional')).lower()
            dside=str(d.get('side','BOTH')).upper()
            if side=='server' and dside=='CLIENT': continue
            if side=='client' and dside=='SERVER': continue
            rng=str(d.get('versionRange','*')); have=best.get(did)
            if typ=='required':
                if not have: probs.append(f"MISSING  {m['id']} ({m['src']}) needs {did} {rng}")
                elif not inrange(have['ver'],rng): probs.append(f"VERSION  {m['id']} ({m['src']}) needs {did} {rng}, have {have['ver']} ({have['src']})")
            elif typ in ('incompatible','discouraged') and have and inrange(have['ver'],rng):
                probs.append(f"{typ.upper():9}{m['id']} vs {did} {have['ver']} (range {rng}) {d.get('reason','')[:90]}")
            elif typ=='optional' and have and not inrange(have['ver'],rng):
                probs.append(f"OPTIONAL {m['id']} wants {did} {rng}, have {have['ver']} ({have['src']})")
    dup={}
    for m in allm:
        if not m['nested']: dup.setdefault(m['id'],[]).append(m['src'])
    for k,v in dup.items():
        if len(v)>1: probs.append(f"DUPLICATE {k}: {v}")
    print(f"== {side}: {len(best)} mod ids, {len(probs)} findings")
    for p in sorted(set(probs)): print('  ',p)
