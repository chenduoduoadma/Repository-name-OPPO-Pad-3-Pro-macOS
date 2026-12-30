"""Project only static reserved-memory properties through matching board overlays.
Not a bootable FDT or full libfdt overlay implementation."""
from inspect_fdt import *
import csv,re
vb,db=map(pathlib.Path,sys.argv[1:3])
blobs=list(get_blobs(vb.read_bytes(),db.read_bytes()))
bases=[parse(b)[0] for k,o,b,x in blobs if k=='base']
overlays=[parse(b)[0] for k,o,b,x in blobs if k=='overlay']
def scalar(b,default=0):
    return int.from_bytes(b,'big') if b is not None else default
def ranges(b,ac,sc):
    if not b:return []
    step=4*(ac+sc)
    assert len(b)%step==0
    return [(int.from_bytes(b[i:i+4*ac],'big'),int.from_bytes(b[i+4*ac:i+step],'big')) for i in range(0,len(b),step)]
def static_projection(base,overlay):
    nodes={k:dict(v) for k,v in base.items()}
    syms=nodes['/__symbols__']; fixes=overlay['/__fixups__']
    targets={}
    for symbol,references in fixes.items():
        for ref in strings(references) or []:
            if ref.endswith(':target:0'):
                fragment=ref.rsplit(':',2)[0]
                assert fragment not in targets
                targets[fragment]=(strings(syms[symbol]) or [''])[0] if symbol in syms else None
    phandles={p.get('phandle'):n for n,p in base.items() if 'phandle' in p}
    fragments=[n for n in overlay if n.startswith('/fragment@') and n.count('/')==1]
    missing=[]
    for f in fragments:
        prop=overlay[f]
        target=targets.get(f) or (strings(prop['target-path'])[0] if 'target-path' in prop else phandles.get(prop.get('target')))
        if target is None or target not in nodes:missing.append(f);continue
        prefix=f+'/__overlay__'
        for n,p in overlay.items():
            if n!=prefix and not n.startswith(prefix+'/'):continue
            dest=(target.rstrip('/')+n[len(prefix):]) or '/'
            # only project memory, reserved-memory and UFS scalar properties; phandles not interpreted
            if dest=='/' or dest=='/memory' or dest.startswith('/memory@') or dest=='/reserved-memory' or dest.startswith('/reserved-memory/') or dest.startswith('/soc/ufshc@') or dest.startswith('/soc/ufsphy_mem@'):
                nodes.setdefault(dest,{}).update({k:v for k,v in p.items() if k not in ('phandle','linux,phandle')})
    return nodes,missing
def record(nodes):
    rm=nodes['/reserved-memory']
    ac=scalar(rm.get('#address-cells'),2);sc=scalar(rm.get('#size-cells'),2)
    out={}
    for n,p in nodes.items():
        if n.startswith('/reserved-memory/') and n.count('/')==2:
            name=n.split('/')[-1]
            status=(strings(p.get('status',b'')) or ['okay'])[0]
            out[name]={'name':name,'reg':ranges(p.get('reg'),ac,sc),'size':scalar(p.get('size')) if 'size' in p else None,'status':status,'alignment':scalar(p.get('alignment')) if 'alignment' in p else None,'alloc_ranges':ranges(p.get('alloc-ranges'),ac,sc),'props':sorted(k for k in p if k not in ('phandle','linux,phandle'))}
    return out
live=set(re.findall(r'^node=reserved-memory/(.*)$',pathlib.Path('live_device.txt').read_text(),re.M))
source={r['name']:r for r in json.loads(pathlib.Path('source_regions.json').read_text())}
banks=[r for r in json.loads(pathlib.Path('reference_banks.json').read_text()) if r['name'].startswith('PadRam')]
sums=[];allrows=[];differences=[]
for bi,base in enumerate(bases):
    model=strings(base['/']['model'])[0]
    if 'Pineapple' not in model:continue
    msm=cells(base['/']['qcom,msm-id'])
    for oi,ov in enumerate(overlays):
        r=ov['/']; ids=cells(r['oplus,project-id'])
        msms=cells(r['qcom,msm-id'])
        if 23926 not in ids or msm not in [msms[i:i+2] for i in range(0,len(msms),2)]:continue
        merged,missing=static_projection(base,ov)
        rs=record(merged)
        observed=live & rs.keys()
        changes=[]
        for name,x in rs.items():
            s=source.get(name)
            if not s:changes.append((name,'not in prior source'));continue
            flags=['reg'] if x['reg'] else []
            addr=s.get('addr');size=s.get('bytes')
            if 'reg' in s['flags']:
                exp=[(int(addr,16),int(size,16))] if addr is not None and size is not None else []
                if x['reg']!=exp:changes.append((name,'reg',exp,x['reg']))
            elif s.get('bytes') and x['size']!=int(s['bytes'],16):changes.append((name,'size',s['bytes'],x['size']))
            if (s.get('status') or 'okay')!=x['status']:changes.append((name,'status',s.get('status'),x['status']))
        active=[(x['name'],a,l) for x in rs.values() if x['status'] not in ('disabled','fail','failed') for a,l in x['reg'] if l]
        overlap=[]
        for n,a,l in active:
            for bk in banks:
                b=int(bk['addr'],16); bl=int(bk['bytes'],16)
                if max(a,b)<min(a+l,b+bl):overlap.append((n,bk['name'],min(a+l,b+bl)-max(a,b)))
        memory=[(n,ranges(p.get('reg'),2,2)) for n,p in merged.items() if n=='/memory' or n.startswith('/memory@')]
        info={'base':bi,'overlay':oi,'model':model,'msm':msm,'hardware_ids':cells(r['oplus,hw-id']),'fragments_unresolved':missing,'reserved_count':len(rs),'live_matches':len(observed),'live_missing':sorted(live-observed),'extra':sorted(rs.keys()-live),'source_changes':changes,'fixed_active_count':len(active),'dynamic_count':sum(x['size'] is not None and not x['reg'] for x in rs.values()),'reference_bank_overlaps':overlap,'memory':memory}
        sums.append(info)
        for x in rs.values():allrows.append({'base':bi,'overlay':oi,**x})
        print('base',bi,'overlay',oi,'reserved',len(rs),'live',len(observed),'unresolved',len(missing),'fixed',len(active),'dynamic',info['dynamic_count'],'changes',len(changes),'overlaps',len(overlap),'memory',memory,'extras',info['extra'],'missing_live',info['live_missing'])
        print('changes',changes[:18]); print('overlaps',overlap)
pathlib.Path('candidate_summary.json').write_text(json.dumps(sums,indent=2))
with open('reserved_candidates.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=allrows[0].keys());w.writeheader();w.writerows(allrows)
