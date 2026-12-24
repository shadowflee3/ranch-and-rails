# Print the call chains that hold the most time in a .sparkprofile (server thread). Usage: sparkpaths.py file [n]
import sys,collections
exec(open('/root/ranchandrails/tools/sparkread.py').read().split("for f,t,v in top:\n    if f!=2: continue")[0])
n=int(sys.argv[2]) if len(sys.argv)>2 else 8
for f,t,v in top:
    if f!=2: continue
    th=fields(v); nodes=[]; roots=[]
    for ff,tt,x in th:
        if ff==3:
            d=collections.defaultdict(list)
            for a,b,c in fields(x): d[a].append(c)
            tm=sum(sum(packed_doubles(c)) for c in d.get(8,[]))+sum(struct.unpack('<d',c)[0] for c in d.get(1,[]) if len(c)==8)
            ch=[r for c in d.get(9,[]) for r in packed_varints(c)]
            nodes.append((s(d[3][0]) if d.get(3) else '?', s(d[4][0]) if d.get(4) else '?', tm, ch))
        if ff==5: roots+=packed_varints(x)
    par={}
    for i,(a,b,tm,ch) in enumerate(nodes):
        for c in ch: par[c]=i
    total=sum(nodes[r][2] for r in roots)
    selft=[(nodes[i][2]-sum(nodes[c][2] for c in nodes[i][3]),i) for i in range(len(nodes))]
    selft.sort(reverse=True)
    for st,i in selft[:n]:
        chain=[]; j=i
        while j is not None:
            cls,meth,_,_=nodes[j]; chain.append(cls.split('.')[-1]+'.'+meth+' ['+owner(cls)+']'); j=par.get(j)
        print('%.1f%% (%d ms)'%(100*st/total,st))
        keep=[c for c in chain if not c.endswith('[java]')][:14]
        print('   '+'\n   '.join(keep))
