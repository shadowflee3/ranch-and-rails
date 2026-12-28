# For one minute of a .sparkprofile: group server-thread time by the first 3 frames above each sample that are not
# DataFixerUpper / serialization / java internals, so you can see WHAT asked for the data conversion.
# Usage: sparkcaller.py file HH:MM [n] [depth]
import sys,collections,datetime
exec(open('/root/ranchandrails/tools/sparkread.py').read().split("for f,t,v in top:\n    if f!=2: continue")[0])
wins=[w for f,t,v in top if f==6 for w in packed_varints(v)]
ts=lambda w: datetime.datetime.utcfromtimestamp(w*60).strftime('%H:%M')
k=[i for i,w in enumerate(wins) if ts(w)==sys.argv[2]][0]
n=int(sys.argv[3]) if len(sys.argv)>3 else 15
D=int(sys.argv[4]) if len(sys.argv)>4 else 3
SKIP=('com.mojang.datafixers','com.mojang.serialization','java.','jdk.','sun.','it.unimi','com.google','net.minecraft.util.datafix','net.minecraft.nbt')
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
    par={c:i for i,nd in enumerate(nodes) for c in nd[3]}
    total=sum(nodes[r][2] for r in roots); cnt=collections.Counter()
    for i,(cls,meth,tm,ch) in enumerate(nodes):
        st=tm-sum(nodes[c][2] for c in ch)
        if st<=0: continue
        j=i; got=[]
        while j is not None and len(got)<D:
            c,me,_,_=nodes[j]
            if not c.startswith(SKIP) and '$$Lambda' not in c: got.append(c+'.'+me)
            j=par.get(j)
        cnt[' <- '.join(got)]+=st
    print('minute',sys.argv[2],'UTC total',round(total),'ms')
    for a,b in cnt.most_common(n): print('%6.0f ms  %s'%(b,a))
