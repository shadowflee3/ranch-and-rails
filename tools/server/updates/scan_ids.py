# Count exact ids in all region/entity/poi files and every .dat/.nbt file under a world (read-only).
# Usage: scan_ids.py WORLD id1 id2 ...   (covers placed blocks, chests, mobs, player inventories, AE2 and backpack data)
import sys,zlib,struct,glob,gzip,re,collections,os
root=sys.argv[1]; ids=sys.argv[2:]
pat=re.compile(b'(?:'+b'|'.join(re.escape(i.encode()) for i in ids)+b')(?![a-z0-9_/])')
c=collections.Counter(); where=collections.Counter(); files=0
for f in glob.glob(root+'/**/*.mca',recursive=True):
    data=open(f,'rb').read(); files+=1
    if len(data)<8192: continue
    for i in range(1024):
        off=struct.unpack('>I',b'\0'+data[i*4:i*4+3])[0]
        if not off: continue
        p=off*4096; ln=struct.unpack('>I',data[p:p+4])[0]; ct=data[p+4]; raw=data[p+5:p+4+ln]
        try: d=zlib.decompress(raw) if ct==2 else (gzip.decompress(raw) if ct==1 else raw)
        except Exception: continue
        for m in pat.findall(d): c[m.decode()]+=1; where[os.path.relpath(f,root)]+=1
for f in glob.glob(root+'/**/*.dat',recursive=True)+glob.glob(root+'/**/*.nbt',recursive=True)+glob.glob(root+'/**/*.dat_old',recursive=True):
    try: b=open(f,'rb').read(); b=gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b
    except Exception: continue
    files+=1
    for m in pat.findall(b): c[m.decode()]+=1; where[os.path.relpath(f,root)]+=1
print('files',files,'hits',sum(c.values())); print(c.most_common()); print(where.most_common(20))
