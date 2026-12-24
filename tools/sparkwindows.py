# Per-minute breakdown of a .sparkprofile: which minutes had slow ticks, and the heaviest call chains in a chosen minute.
# Usage: sparkwindows.py file            -> list minutes (UTC) with recorded ms
#        sparkwindows.py file HH:MM      -> top chains in that minute
import sys,collections,datetime
exec(open('/root/ranchandrails/tools/sparkread.py').read().split("for f,t,v in top:\n    if f!=2: continue")[0])
wins=[w for f,t,v in top if f==6 for w in packed_varints(v)]
stats={}
for f,t,v in top:
    if f==7:
        d=dict((a,c) for a,b,c in fields(v)); stats[d.get(1)]=v
def ts(w): return datetime.datetime.utcfromtimestamp(w*60).strftime('%Y-%m-%d %H:%M')
for f,t,v in top:
    if f!=2: continue
    th=fields(v); nodes=[]; roots=[]
    for ff,tt,x in th:
        if ff==3:
            d=collections.defaultdict(list)
            for a,b,c in fields(x): d[a].append(c)
            tms=[y for c in d.get(8,[]) for y in packed_doubles(c)]
            ch=[r for c in d.get(9,[]) for r in packed_varints(c)]
            nodes.append((s(d[3][0]) if d.get(3) else '?', s(d[4][0]) if d.get(4) else '?', tms, ch))
        if ff==5: roots+=packed_varints(x)
    W=len(wins)
    per=[sum(nodes[r][2][k] if k<len(nodes[r][2]) else 0 for r in roots) for k in range(W)]
    if len(sys.argv)<3:
        for k,w in enumerate(wins): print(ts(w), 'UTC', round(per[k]), 'ms')
        sys.exit()
    k=[i for i,w in enumerate(wins) if ts(w).endswith(sys.argv[2])][0]
    par={}
    for i,(a,b,tm,ch) in enumerate(nodes):
        for c in ch: par[c]=i
    T=lambda i: nodes[i][2][k] if k<len(nodes[i][2]) else 0
    selft=sorted(((T(i)-sum(T(c) for c in nodes[i][3]),i) for i in range(len(nodes))),reverse=True)
    print(ts(wins[k]),'total',round(per[k]),'ms')
    for st,i in selft[:int(sys.argv[3]) if len(sys.argv)>3 else 6]:
        chain=[]; j=i
        while j is not None:
            cls,meth,_,_=nodes[j]; chain.append(cls.split('.')[-1]+'.'+meth+' ['+owner(cls)+']'); j=par.get(j)
        keep=[c for c in chain if not c.endswith('[java]') and not c.endswith('[java-libs]')]
        print('%5.0f ms  '%st+' <- '.join(keep[:22]))
