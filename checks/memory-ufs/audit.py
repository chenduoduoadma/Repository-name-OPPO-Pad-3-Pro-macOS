"""OPD2401 16 GB. Offline cross-check of published tables and Android metadata.
Only reads supplied files. Intervals are half-open. Does not generate any boot data.
"""
import csv
import json
import re
from collections import Counter
from itertools import combinations
from pathlib import Path

ROOT=Path(__file__).resolve().parent
MIB=1024**2
PAGE=16384
def check(test,msg):
    if not test:
        raise ValueError(msg)
def load():
    get=lambda name: (ROOT/'inputs'/name).read_text(encoding='utf-8-sig')
    return get('device.txt'),*[json.loads(get(n+'.json')) for n in ('regions','oneplus_map','ufs')]

def interval(row):
    start=int(row['addr'],16)
    return start,start+int(row['bytes'],16)
def overlap(a,b):
    return max(0,min(a[1],b[1])-max(a[0],b[0]))
def cover_pages(span):
    lo,hi=span
    return lo//PAGE*PAGE,((hi+PAGE-1)//PAGE)*PAGE
def union_length(spans):
    size=end=0
    for lo,hi in sorted(spans):
        check(hi>=lo>=0,'invalid range')
        size+=max(0,hi-max(lo,end))
        end=max(end,hi)
    return size
def block_ids(spans,step):
    return {i for lo,hi in spans if hi>lo for i in range(lo//step,(hi-1)//step+1)}
def spans_text(ids):
    groups=[]
    for i in sorted(ids):
        if not groups or i!=groups[-1][-1]+1:
            groups.append([i])
        else: groups[-1].append(i)
    return ' / '.join(str(g[0]) if len(g)==1 else f'{g[0]}–{g[-1]}' for g in groups)

def analyze(log, regions, mac, ufs):
    mem,tail=log.split('[UFS]\n')
    disks,tail=tail.split('[BLOCKS]\n')
    blocks,config=tail.split('[KERNEL]\n')
    check(disks.splitlines()[:3]==['OPD2401','OP5D76L1','23926'] and
          blocks.startswith('OPD2401\n23926\n'),'other model')
    check(disks.splitlines()[4:9]==config.splitlines()[-5:]==['_b','1','green','1','mtp,adb'],'state changed')
    props={}
    for raw in mem.split('node=')[1:]:
        path,*flags=raw.strip().splitlines()
        if path=='memory':
            check('reg' in flags,'main reg property name missing')
            continue
        check(path.startswith('reserved-memory/'),'wrong memory path')
        name=path.split('/')[-1]
        check(name not in props,'duplicate node')
        props[name]=set(flags)
    check(len(props)==len(regions)==56 and set(props)=={r['name'] for r in regions},'inventory mismatch')
    out={}
    out['regions']=[['节点','实机可见属性名','公开配置分类','源码基址','源码终点_不含','源码字节数','源码对齐字节','来源索引','起始行','值来自真机']]
    fixed=[];dynamic=[];zero=[];disabled=[];same=0
    for r in regions:
        name=r['name']
        flags=props[name]
        check(set(r['flags'])==flags,'property mismatch: '+name)
        same+=1
        check(('reg' in flags)!=('size' in flags),'unexpected memory schema')
        check(('reg' in flags)==(r['addr'] is not None),'incomplete region')
        size=int(r['bytes'],16)
        lo=hi=''
        if r['addr'] is None:
            kind='按大小请求';dynamic.append(r)
        else:
            start,end=interval(r)
            lo,hi=hex(start),hex(end)
            if not size: kind='零长度占位';zero.append(r)
            elif r['status']=='disabled': kind='板级禁用';disabled.append(r)
            else: kind='非零固定候选';fixed.append(r)
        out['regions'].append([name,' '.join(sorted(flags)),kind,lo,hi,size,int(r['align'],16) if r['align'] else '',r['id'],r['l'],'否'])
    # Check both the default overlay and a conservative scenario retaining disabled declarations.
    spans=[interval(r) for r in fixed]
    duplicates=[]
    for a,b in combinations(fixed,2):
        n=overlap(interval(a),interval(b))
        if n: duplicates.append([a['name'],b['name'],n])
    banks=[r for r in mac if re.fullmatch(r'PadRam\d\d',r['name'])]
    check([r['name'] for r in banks]==[f'PadRam{i:02d}' for i in range(13)],'incomplete reference memory banks')
    check(all(r['class']=='Conv' for r in banks),'reference memory classes')
    check(all(0<=a<b and not (a%PAGE or b%PAGE) for a,b in map(interval,banks)),'reference bank alignment')
    check(not any(overlap(interval(a),interval(b)) for a,b in combinations(banks,2)),'overlapping reference banks')
    out['banks']=[['一加参考段','一加起点','一加终点_不含','对照固定段交集','按16KiB外扩后交集','含禁用项交集','参考行','OPD2401可用性']]
    hits=0
    for r in banks:
        span=interval(r)
        def names(family,round_out=False):
            return ' '.join(a['name'] for a in family if overlap(span,cover_pages(interval(a)) if round_out else interval(a)))
        raw=names(fixed);rounded=names(fixed,True);extra=names(fixed+disabled,True)
        hits+=bool(rounded)
        out['banks'].append([r['name'],hex(span[0]),hex(span[1]),raw or '无',rounded or '无',extra or '无',r['l'],'未知'])
    check('unavailable /sys/devices/system/memory/block_size_bytes' in disks,'revisit memory block size evidence')
    ids=set(map(int,re.findall(r'^memory(\d+)$',blocks,re.M)))
    high=[interval(b) for b in banks if interval(b)[0]>=4*1024**3]
    check(len(high)==4,'high reference group')
    out['block_hypotheses']=[['假设块大小_MiB','参考高地址段覆盖编号','与实机高编号交集个数','参考有_实机无','实机高编号有_参考无','本机块大小已读取']]
    highids={x for x in ids if x>=272}
    unit=128*MIB
    out['high_blocks_128']=[['假设编号','Android目录存在','一加参考覆盖字节','整块未被一加参考覆盖的字节','实机地址段已确认']]
    for n in range(min(lo for lo,_ in high)//unit,(max(hi for _,hi in high)+unit-1)//unit):
        covered=sum(overlap((n*unit,(n+1)*unit),s) for s in high)
        out['high_blocks_128'].append([n,n in ids,covered,unit-covered,'否'])
    for m in (128,256,512):
        predicted=block_ids(high,m*MIB)
        out['block_hypotheses'].append([m,spans_text(predicted),len(highids & predicted),spans_text(predicted-ids) or '无',spans_text(highids-predicted) or '无','否'])
    out['lun']=[['LUN','Linux设备','分区节点数','可见编号','选取的类别别名','逻辑块字节','起止及容量']]
    captured=set()
    aliases=re.findall(r'^([a-z_]+) /dev/block/(sd[a-f]\d+)$',disks,re.M)
    for disk,lun,orig,names in re.findall(r'^disk=/sys/block/(sd[a-f]) .*/0:0:0:(\d+)/block/(sd[a-f])\n([a-z0-9 ]+)$',disks,re.M):
        check(orig==disk and int(lun)==ord(disk[-1])-ord('a'),'unexpected LUN mapping')
        items=names.split();check(len(set(items))==len(items) and all(re.fullmatch(disk+r'\d+',x) for x in items),'partition list')
        check(not captured.intersection(items),'duplicate disk')
        captured.update(items)
        labels=' / '.join(f'{name}={p}' for name,p in aliases if p in items)
        out['lun'].append([int(lun),disk,len(items),spans_text(int(x[3:]) for x in items),labels or '未选取','未读到','未读到'])
    check(len(out['lun'])==7 and all(p in captured for _,p in aliases),'LUN records')
    check(dict(aliases).get('userdata')=='sda14' and dict(aliases).get('super')=='sda13','layout differs')
    check('unavailable /sys/block/sda/queue/logical_block_size' in disks and ufs['oppo_logical_block_size'] is None,'update sector evidence')
    out['ufs']=[['字段','OPPO源码','UniXNU源码','源码对照','实机核验范围']]
    check(set(ufs['pairs'])=={'HCI','PHY','MCQ_SQD','MCQ_VS'},'UFS table incomplete')
    for tag,pair in ufs['pairs'].items():
        show=lambda span: f'{span[0]:#x} + {span[1]:#x}'
        found=False
        if tag in ('HCI','PHY'):
            suffix='ufshc' if tag=='HCI' else 'ufsphy_mem'
            found=f"{suffix}@{pair['oppo'][0]:x}" in disks
            check(found,'missing controller')
        out['ufs'].append([tag,show(pair['oppo']),show(pair['unixnu']),pair['oppo']==pair['unixnu'],'仅节点基址' if found else '未读寄存器'])
    out['ufs'].append(['IOMMU Stream ID',hex(ufs['oppo_stream']),hex(ufs['mac_stream']),ufs['oppo_stream']==ufs['mac_stream'],'未读交接时状态'])
    out['ufs'].append(['数据块字节数','未知',ufs['mac_data_sector'],'未证实','不可从 Android 内核页大小推定'])
    summary=dict(model='OPD2401',project='23926',node_names_matched=len(props),selected_property_sets_matched=same,
        reg=len(fixed)+len(zero)+len(disabled),fixed_nonzero_enabled_candidates=len(fixed),zero_placeholders=len(zero),
        disabled_in_board=len(disabled),dynamic=len(dynamic),fixed_union_bytes=union_length(spans),
        dynamic_requests_bytes=sum(int(x['bytes'],16) for x in dynamic),fixed_overlaps=duplicates,
        reference_banks=len(banks),intersecting_banks_16k=hits,observed_memory_ids=spans_text(ids),memory_id_count=len(ids),
        oneplus_high_bytes=union_length(high),oneplus_high_128_blocks=len(block_ids(high,unit)),
        oneplus_coarse_rounding_excess_bytes=len(block_ids(high,unit))*unit-union_length(high),
        lun_count=len(out['lun'])-1,visible_partitions=len(captured),ufs_pairs_match=all(x[3] for x in out['ufs'][1:-1]),
        actual_memory_reg=None,actual_sector_size=None,actual_gpt_bounds=None,macos_boot_verified=False)
    return out,summary

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description='Offline OPD2401 comparison. No device access.')
    p.add_argument('--save',type=Path,help='create a new directory for the output')
    a=p.parse_args()
    tables,summary=analyze(*load())
    txt=json.dumps(summary,indent=2,ensure_ascii=False)
    print(txt)
    if a.save:
        a.save.mkdir(exist_ok=False)
        for k,rows in tables.items():
            with (a.save/(k+'.csv')).open('x',encoding='utf-8-sig',newline='') as f:
                csv.writer(f).writerows(rows)
        (a.save/'summary.json').write_text(txt+'\n',encoding='utf-8')
