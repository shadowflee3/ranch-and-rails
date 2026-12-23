# Read a spark .sparkprofile (protobuf SamplerData) without the schema files and print where slow-tick time went.
import sys,struct,collections
def varint(b,i):
    r=s=0
    while True:
        c=b[i]; i+=1; r|=(c&0x7f)<<s; s+=7
        if c<0x80: return r,i
def fields(b):
    i=0; out=[]
    while i<len(b):
        k,i=varint(b,i); f,t=k>>3,k&7
        if t==0: v,i=varint(b,i)
        elif t==1: v=b[i:i+8]; i+=8
        elif t==5: v=b[i:i+4]; i+=4
        elif t==2:
            n,i=varint(b,i); v=b[i:i+n]; i+=n
        else: raise ValueError(t)
        out.append((f,t,v))
    return out
def s(v):
    try: return v.decode()
    except: return None
data=open(sys.argv[1],'rb').read()
top=fields(data)
if '--dump' in sys.argv:
    for f,t,v in top: print(f,t,len(v) if t==2 else v)
    sys.exit()
def packed_doubles(v): return list(struct.unpack('<%dd'%(len(v)//8),v))
def packed_varints(v):
    i=0; r=[]
    while i<len(v): x,i=varint(v,i); r.append(x)
    return r
src={}
for f,t,v in top:
    if f==3:
        d={ff:vv for ff,tt,vv in fields(v)}
        src[s(d.get(1,b''))]=s(d.get(2,b''))
def owner(cls):
    if cls in src: return src[cls]
    for p,m in (('net.minecraft.','minecraft'),('com.mojang.','minecraft'),('java.','java'),('jdk.','java'),('sun.','java'),('net.neoforged.','neoforge'),('it.unimi.','java-libs'),('io.netty','netty')):
        if cls.startswith(p): return m
    return '?'
for f,t,v in top:
    if f!=2: continue
    th=fields(v); name=s([x for ff,tt,x in th if ff==1][0])
    nodes=[]; roots=[]
    for ff,tt,x in th:
        if ff==3:
            d=collections.defaultdict(list)
            for a,b,c in fields(x): d[a].append(c)
            tm=sum(sum(packed_doubles(c)) for c in d.get(8,[]))+sum(struct.unpack('<d',c)[0] for c in d.get(1,[]) if len(c)==8)
            ch=[r for c in d.get(9,[]) for r in packed_varints(c)]
            nodes.append((s(d[3][0]) if d.get(3) else '?', s(d[4][0]) if d.get(4) else '?', tm, ch))
        if ff==5: roots+=packed_varints(x)
    total=sum(nodes[r][2] for r in roots) or 1
    selfm=collections.Counter(); selfc=collections.Counter(); incl=collections.Counter()
    for cls,meth,tm,ch in nodes:
        st=tm-sum(nodes[c][2] for c in ch)
        selfm[owner(cls)]+=st; selfc[cls+'.'+meth]+=st
    # inclusive by mod: walk tree, count time of the first non-minecraft/java frame closest to root
    def walk(i,firstmod):
        cls,meth,tm,ch=nodes[i]; o=owner(cls)
        fm=firstmod
        if fm is None and o not in ('minecraft','java','neoforge','java-libs','netty','?'): fm=o; incl[o]+=tm
        for c in ch: walk(c,fm)
    import sys as _s; _s.setrecursionlimit(100000)
    for r in roots: walk(r,None)
    print('thread',name,'total ms',round(total))
    print(' self time by mod:',[(m,round(100*v/total,1)) for m,v in selfm.most_common(12)])
    print(' time inside each mod (inclusive, %):',[(m,round(100*v/total,1)) for m,v in incl.most_common(12)])
    print(' top self methods:'); [print('   %5.1f%% %s'%(100*v/total,k)) for k,v in selfc.most_common(12)]
if not any(f==2 for f,t,v in top): print("no slow ticks recorded in this profile")
