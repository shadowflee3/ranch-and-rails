# For one minute of a .sparkprofile: group the server thread's time by the nearest mod frame and nearest game frame above each sample.
# Usage: sparkblame.py file HH:MM
import sys,collections,datetime
exec(open('/root/ranchandrails/tools/sparkread.py').read().split("for f,t,v in top:\n    if f!=2: continue")[0])
wins=[w for f,t,v in top if f==6 for w in packed_varints(v)]
ts=lambda w: datetime.datetime.utcfromtimestamp(w*60).strftime('%H:%M')
k=[i for i,w in enumerate(wins) if ts(w)==sys.argv[2]][0]
INFRA=('java','java-libs','?','neoforge','netty')
for f,t,v in top:
    if f!=2: continue
    nodes=[]; roots=[]
    for ff,tt,x in fields(v):
        if ff==3:
            d=collections.defaultdict(list)
            for a,b,c in fields(x): d[a].append(c)
            tms=[y for c in d.get(8,[]) for y in packed_doubles(c)]
            ch=[r for c in d.get(9,[]) for r in packed_varints(c)]
            nodes.append((s(d[3][0]) if d.get(3) else '?', s(d[4][0]) if d.get(4) else '?', tms[k] if k<len(tms) else 0, ch))
        if ff==5: roots+=packed_varints(x)
    par={c:i for i,n in enumerate(nodes) for c in n[3]}
    total=sum(nodes[r][2] for r in roots)
    mod=collections.Counter(); game=collections.Counter(); both=collections.Counter()
    for i,(cls,meth,tm,ch) in enumerate(nodes):
        st=tm-sum(nodes[c][2] for c in ch)
        if st<=0: continue
        j=i; m=g=None
        while j is not None:
            c,me,_,_=nodes[j]; o=owner(c)
            if m is None and o not in INFRA+('minecraft',): m=o+' '+c.split('.')[-1]+'.'+me
            if g is None and o=='minecraft': g=c.split('.')[-1]+'.'+me
            j=par.get(j)
        mod[m or '-']+=st; game[g or '-']+=st; both[(m or '-').split(' ')[0]]+=st
    print('minute',sys.argv[2],'UTC  total',round(total),'ms')
    print('by mod:',[(a,round(b)) for a,b in both.most_common(10)])
    print('nearest mod frame:'); [print('  %6.0f ms %s'%(b,a)) for a,b in mod.most_common(12)]
    print('nearest game frame:'); [print('  %6.0f ms %s'%(b,a)) for a,b in game.most_common(10)]
