# Dump entities (full NBT, arrays shortened) whose id starts with a prefix, from entity region files (read-only).
# Usage: ents.py WORLD bookofdragons: > dragons.json   (tamed ones have an Owner key)
import sys,zlib,struct,glob,json,io
sys.setrecursionlimit(10000)
def tag(f,t):
    if t==1: return struct.unpack('>b',f.read(1))[0]
    if t==2: return struct.unpack('>h',f.read(2))[0]
    if t==3: return struct.unpack('>i',f.read(4))[0]
    if t==4: return struct.unpack('>q',f.read(8))[0]
    if t==5: return round(struct.unpack('>f',f.read(4))[0],4)
    if t==6: return round(struct.unpack('>d',f.read(8))[0],4)
    if t==7: n=struct.unpack('>i',f.read(4))[0]; return 'B[%d]'%len(f.read(n))
    if t==8: n=struct.unpack('>H',f.read(2))[0]; return f.read(n).decode('utf-8','replace')
    if t==9:
        et=f.read(1)[0]; n=struct.unpack('>i',f.read(4))[0]; return [tag(f,et) for _ in range(n)]
    if t==10:
        d={}
        while True:
            tt=f.read(1)[0]
            if tt==0: return d
            nl=struct.unpack('>H',f.read(2))[0]; nm=f.read(nl).decode('utf-8','replace'); d[nm]=tag(f,tt)
    if t==11: n=struct.unpack('>i',f.read(4))[0]; return list(struct.unpack('>%di'%n,f.read(4*n)))
    if t==12: n=struct.unpack('>i',f.read(4))[0]; f.read(8*n); return 'L[%d]'%n
    raise ValueError(t)
root,prefix=sys.argv[1],sys.argv[2]; pb=prefix.encode(); out=[]
for fn in glob.glob(root+'/**/entities/*.mca',recursive=True):
    data=open(fn,'rb').read()
    if len(data)<8192: continue
    for i in range(1024):
        off=struct.unpack('>I',b'\0'+data[i*4:i*4+3])[0]
        if not off: continue
        p=off*4096; ln=struct.unpack('>I',data[p:p+4])[0]
        try: raw=zlib.decompress(data[p+5:p+4+ln])
        except Exception: continue
        if pb not in raw: continue
        f=io.BytesIO(raw); f.read(1); nl=struct.unpack('>H',f.read(2))[0]; f.read(nl); r=tag(f,10)
        def walk(e):
            if isinstance(e,dict):
                if str(e.get('id','')).startswith(prefix) and 'UUID' in e:
                    u=e['UUID']; e['_uuid']='%08x%08x%08x%08x'%tuple(x&0xffffffff for x in u); e['_file']=fn.split('/world/')[1]; out.append(e)
                for k in ('Entities','Passengers'):
                    for c in e.get(k,[]) or []: walk(c)
        walk(r)
json.dump(out,sys.stdout,indent=0,sort_keys=True,default=str)
