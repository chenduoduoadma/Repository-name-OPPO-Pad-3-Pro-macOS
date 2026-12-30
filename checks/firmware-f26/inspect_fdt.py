"""Read-only FDT inspection of verified vendor_boot and dtbo images.
No device access, firmware execution, overlays applied or flash operations."""
import struct, sys, json, hashlib, pathlib
from collections import Counter
BE=lambda b,o=0:struct.unpack_from('>I',b,o)[0]
def cells(b):
    return list(struct.unpack('>'+str(len(b)//4)+'I',b)) if len(b)%4==0 else None
def strings(b):
    if not b or b[-1]!=0:return None
    try:
        s=b[:-1].decode('ascii').split('\0')
        return s if all(x and x.isprintable() for x in s) else None
    except UnicodeDecodeError:return None
def parse(b):
    h=struct.unpack_from('>10I',b)
    magic,total,so,stro,ro,ver,last,boot,ss,sz=h
    assert magic==0xd00dfeed and total<=len(b) and stro+ss<=total and so+sz<=total
    b=b[:total]; names=b[stro:stro+ss]; stack=[]; nodes={}; pos=so
    while pos<so+sz:
        token=BE(b,pos); pos+=4
        if token==1:
            end=b.index(0,pos,so+sz); n=b[pos:end].decode('utf-8');pos=(end+4)//4*4
            stack.append(n);key='/'.join(stack) or '/'; nodes[key]={}
        elif token==2:stack.pop()
        elif token==3:
            l,no=struct.unpack_from('>II',b,pos);pos+=8
            if pos+l>so+sz:raise ValueError('property outside structure')
            end=names.index(0,no);name=names[no:end].decode('ascii')
            nodes['/'.join(stack) or '/'][name]=b[pos:pos+l];pos=(pos+l+3)//4*4
        elif token==4:continue
        elif token==9:
            assert not stack
            break
        else:raise ValueError(f'unknown token {token}')
    else:raise ValueError('no FDT_END')
    reserve=[]
    for off in range(ro, min(so, total)-15,16):
        ad,ln=struct.unpack_from('>QQ',b,off)
        if ad==ln==0:break
        reserve.append([ad,ln])
    return nodes,reserve,total
def pretty(v):
    s=strings(v)
    if s:return s
    if len(v)%4==0:return [f'0x{x:x}' for x in cells(v)]
    return v.hex()
def get_blobs(v,d):
    ver,page,_,_,vsize=struct.unpack_from('<5I',v,8)
    assert v[:8]==b'VNDRBOOT' and ver in (3,4)
    hs,ds,addr=struct.unpack_from('<IIQ',v,2096)
    align=lambda x:((x+page-1)//page)*page
    off=align(hs)+align(vsize)
    data=v[off:off+ds]
    assert len(data)==ds
    while data:
        size=BE(data,4); assert data[:4]==b'\xd0\x0d\xfe\xed' and 40<=size<=len(data)
        yield 'base',off, data[:size], {}
        data=data[size:];off+=size
    magic,total,hs,es,count,eo,page,version=struct.unpack_from('>8I',d)
    assert magic==0xd7b7ab1e and total<=len(d) and es>=32 and version==0
    for i in range(count):
        size,off,ident,rev,*custom=struct.unpack_from('>8I',d,eo+i*es)
        assert off+size<=total
        yield 'overlay',off,d[off:off+size],{'id':ident,'rev':rev,'custom':custom}
if __name__=='__main__':
    vb,db=map(pathlib.Path,sys.argv[1:3])
    info=[]
    for k,off,b,extra in get_blobs(vb.read_bytes(),db.read_bytes()):
        idx=sum(i['kind']==k for i in info);nodes,res,size=parse(b)
        root=nodes['/']
        fields={p:pretty(v) for p,v in root.items() if any(x in p.lower() for x in ['model','compatible','id','project','name','memory','address-cells','size-cells'])}
        print(k,idx,hex(off),size,'nodes',len(nodes),'root',fields)
        print(' memory nodes',[(n,{p:pretty(v) for p,v in props.items() if p in ('reg','device_type','status','#address-cells','#size-cells')}) for n,props in nodes.items() if n=='/memory' or n.startswith('/memory@')]); print(' reserva',res)
        for n,p in nodes.items():
            if n.count('/')<=2 and ('project' in n or 'oplus' in n):
                print(' project node',n,{a:pretty(v) for a,v in p.items() if 'project' in a or 'id' in a})
        if k=='overlay':
            print(' overlay root keys',list(root))
            for n,p in nodes.items():
                if n.count('/')<=1 and n!='/':print(' frag',n,{a:pretty(v) for a,v in p.items() if a in ('target','target-path')})
        info.append({'kind':k,'index':idx,'offset':off,'bytes':size,'sha256':hashlib.sha256(b).hexdigest(),'root':fields,'nodes':len(nodes),'reservations':res,**extra})
    pathlib.Path('image_inventory.json').write_text(json.dumps(info,indent=2,ensure_ascii=False))
