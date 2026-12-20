import gzip,struct,sys,json,io
# typed NBT: values kept as (tag, value)
def r(f,t):
    if t==1: return struct.unpack('>b',f.read(1))[0]
    if t==2: return struct.unpack('>h',f.read(2))[0]
    if t==3: return struct.unpack('>i',f.read(4))[0]
    if t==4: return struct.unpack('>q',f.read(8))[0]
    if t==5: return struct.unpack('>f',f.read(4))[0]
    if t==6: return struct.unpack('>d',f.read(8))[0]
    if t==7: n=struct.unpack('>i',f.read(4))[0]; return f.read(n)
    if t==8: n=struct.unpack('>H',f.read(2))[0]; return f.read(n)
    if t==9: et=f.read(1)[0]; n=struct.unpack('>i',f.read(4))[0]; return (et,[r(f,et) for _ in range(n)])
    if t==10:
        d=[]
        while True:
            tt=f.read(1)[0]
            if tt==0: return d
            nl=struct.unpack('>H',f.read(2))[0]; k=f.read(nl); d.append((k,tt,r(f,tt)))
    if t==11: n=struct.unpack('>i',f.read(4))[0]; return f.read(4*n)
    if t==12: n=struct.unpack('>i',f.read(4))[0]; return f.read(8*n)
def w(o,t,v):
    if t==1: o.write(struct.pack('>b',v))
    elif t==2: o.write(struct.pack('>h',v))
    elif t==3: o.write(struct.pack('>i',v))
    elif t==4: o.write(struct.pack('>q',v))
    elif t==5: o.write(struct.pack('>f',v))
    elif t==6: o.write(struct.pack('>d',v))
    elif t==7: o.write(struct.pack('>i',len(v))); o.write(v)
    elif t==8: o.write(struct.pack('>H',len(v))); o.write(v)
    elif t==9:
        et,items=v; o.write(bytes([et if items else (et or 0)])); o.write(struct.pack('>i',len(items)))
        for x in items: w(o,et,x)
    elif t==10:
        for k,tt,vv in v: o.write(bytes([tt])); o.write(struct.pack('>H',len(k))); o.write(k); w(o,tt,vv)
        o.write(b'\x00')
    elif t==11: o.write(struct.pack('>i',len(v)//4)); o.write(v)
    elif t==12: o.write(struct.pack('>i',len(v)//8)); o.write(v)
def load(p):
    raw=gzip.open(p).read(); f=io.BytesIO(raw); t=f.read(1)[0]; nl=struct.unpack('>H',f.read(2))[0]; name=f.read(nl)
    return raw,t,name,r(f,t)
def dump(t,name,v):
    o=io.BytesIO(); o.write(bytes([t])); o.write(struct.pack('>H',len(name))); o.write(name); w(o,t,v); return o.getvalue()
def get(c,k): 
    for kk,tt,vv in c:
        if kk==k: return tt,vv
    return None,None
def plain(t,v):
    if t in(1,2,3,4,5,6): return v
    if t==8: return v.decode('utf8','replace')
    if t==7: return list(struct.unpack('>%db'%len(v),v))
    if t==11: return list(struct.unpack('>%di'%(len(v)//4),v))
    if t==12: return list(struct.unpack('>%dq'%(len(v)//8),v))
    if t==9: return [plain(v[0],x) for x in v[1]]
    if t==10: return {k.decode():plain(tt,vv) for k,tt,vv in v}
def q(x): return '"'+x.replace('\\','\\\\').replace('"','\\"')+'"'
def snbt(t,v):
    if t==1: return '%db'%v
    if t==2: return '%ds'%v
    if t==3: return '%d'%v
    if t==4: return '%dL'%v
    if t==5: return repr(v)+'f'
    if t==6: return repr(v)+'d'
    if t==8: return q(v.decode('utf8'))
    if t==7: return '[B;'+','.join('%db'%x for x in struct.unpack('>%db'%len(v),v))+']'
    if t==11: return '[I;'+','.join(str(x) for x in struct.unpack('>%di'%(len(v)//4),v))+']'
    if t==12: return '[L;'+','.join('%dL'%x for x in struct.unpack('>%dq'%(len(v)//8),v))+']'
    if t==9: return '['+','.join(snbt(v[0],x) for x in v[1])+']'
    if t==10: return '{'+','.join(q(k.decode())+':'+snbt(tt,vv) for k,tt,vv in v)+'}'
def compargs(comp): return '['+','.join(k.decode()+'='+snbt(tt,vv) for k,tt,vv in comp)+']'
if __name__=='__main__':
    mode,src=sys.argv[1],sys.argv[2]
    raw,t,name,root=load(src)
    if mode=='roundtrip':
        print('roundtrip identical:', dump(t,name,root)==raw); sys.exit()
    targets=set(sys.argv[4].split(','))
    _,data=get(root,b'data'); removed=[]
    for skey,stt,storage in data:
        _,res=get(storage,b'resources')
        keep=[]
        for e in res[1]:
            _,resource=get(e,b'resource'); _,item=get(resource,b'item'); ct,comp=get(resource,b'components')
            iid=item.decode() if item else None
            if iid in targets and comp:
                removed.append({'storage':skey.decode(),'item':iid,'amount':get(e,b'amount')[1],'components':plain(ct,comp),'give':iid+compargs(comp)})
            else: keep.append(e)
        res[1][:]=keep
    out=sys.argv[3]
    with gzip.open(out,'wb') as g: g.write(dump(t,name,root))
    json.dump(removed,open(out+'.removed.json','w'),indent=1)
    print('removed',len(removed)); 
    for x in removed: print(' ',x['item'],x['amount'],json.dumps(x['components'])[:140])
