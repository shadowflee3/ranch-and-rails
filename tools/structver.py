# List structure template files (.nbt under data/*/structure[s]/) in mod jars, zips and folders with their DataVersion.
# Files with DataVersion below the game's (3955 = 1.21.1) are upgraded by the game on first use, on the server thread.
# A file with no DataVersion counts as 500 (the game's default). Usage: structver.py <path>... (jar/zip/dir)
import sys,os,zipfile,gzip,struct,io,json
CUR=3955
def skip(b,i,t):
    if t in(1,):return i+1
    if t==2:return i+2
    if t in(3,5):return i+4
    if t in(4,6):return i+8
    if t==7:n=struct.unpack('>i',b[i:i+4])[0];return i+4+n
    if t==8:n=struct.unpack('>H',b[i:i+2])[0];return i+2+n
    if t==9:
        et=b[i];n=struct.unpack('>i',b[i+1:i+5])[0];i+=5
        if et in(1,2,3,4,5,6):return i+n*{1:1,2:2,3:4,4:8,5:4,6:8}[et]
        for _ in range(n):i=skip(b,i,et)
        return i
    if t==10:
        while True:
            tt=b[i];i+=1
            if tt==0:return i
            n=struct.unpack('>H',b[i:i+2])[0];i+=2+n;i=skip(b,i,tt)
    if t==11:n=struct.unpack('>i',b[i:i+4])[0];return i+4+4*n
    if t==12:n=struct.unpack('>i',b[i:i+4])[0];return i+4+8*n
    raise ValueError(t)
def info(raw):
    try:b=gzip.decompress(raw)
    except Exception:b=raw
    assert b[0]==10; n=struct.unpack('>H',b[1:3])[0]; i=3+n; dv=None; blocks=ents=0
    while True:
        tt=b[i];i+=1
        if tt==0:break
        nl=struct.unpack('>H',b[i:i+2])[0];name=b[i+2:i+2+nl].decode();i+=2+nl
        if name=='DataVersion' and tt==3:dv=struct.unpack('>i',b[i:i+4])[0]
        if name in('blocks','entities') and tt==9:
            c=struct.unpack('>i',b[i+1:i+5])[0]
            if name=='blocks':blocks=c
            else:ents=c
        i=skip(b,i,tt)
    return dv,blocks,ents,len(b)
def files(p):
    if os.path.isdir(p):
        for r,_,fs in os.walk(p):
            for f in fs:
                fp=os.path.join(r,f)
                if f.endswith(('.jar','.zip')):yield from files(fp)
                elif f.endswith('.nbt'):yield p,os.path.relpath(fp,p),open(fp,'rb').read()
    else:
        try:z=zipfile.ZipFile(p)
        except Exception:return
        for n in z.namelist():
            if n.endswith('.nbt') and n.startswith('data/') and ('/structure/' in n or '/structures/' in n):yield p,n,z.read(n)
for p in sys.argv[1:]:
    for src,n,raw in files(p):
        try:dv,bl,en,sz=info(raw)
        except Exception as e:print(json.dumps({'src':os.path.basename(src),'file':n,'error':str(e)}));continue
        print(json.dumps({'src':os.path.basename(src),'file':n,'dv':dv if dv is not None else 500,'blocks':bl,'entities':en,'bytes':sz}))
