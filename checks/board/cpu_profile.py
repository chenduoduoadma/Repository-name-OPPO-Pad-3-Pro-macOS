"""Produce an isolated CPU description fragment from USB readouts, for review only."""
import json
import re
from pathlib import Path
from opd2401 import HERE, require, load_inputs, analyze

def cpu_profile(text, source, report, ota):
    lines=text.splitlines()
    require(lines[:4] == [report["device"],report["code"],report["project"],ota],"snapshot mismatch")
    require(lines[-3:] == ["1","green","1"],"CPU snapshot state")
    fields = re.findall(r"^processor\s*:\s*(\d+)\nCPU implementer\s*:\s*0x([a-f0-9]+)\nCPU part\s*:\s*0x([a-f0-9]+)$",text,re.M)
    paths = re.findall(r"^/sys/bus/cpu/devices/cpu(\d+)/of_node .*/cpus/cpu@([0-9a-f]+)$",text,re.M)
    require(len(fields)==len(paths)==len(dict(paths))==8,"incomplete CPU inventory")
    require(len(source["types"])==len(source["nodes"])==len(set(source["nodes"]))==8,"bad CPU template")
    records=[]
    for expected,(index,vendor,part) in enumerate(fields):
        require(int(index)==expected and vendor=="41","CPU order or implementer")
        node=dict(paths).get(index)
        require(node==source["nodes"][expected],"CPU path")
        model=source["parts"].get(part)
        target,cluster=source["types"][expected]
        require(model==target and model in {"cortex-a520","cortex-a720","cortex-x4"} and cluster in {"E","P"},"CPU type")
        records.append((index,model,cluster,node))
    return records

def fragment(records):
    # Intentionally no boot, memory, interrupt, power or reserved-memory definitions.
    rows=["/* OPD2401 offline draft. Requires a separate base with cpu0..cpu7 labels.",
          " * Core types from Android; cluster hints from UniXNU-caihong, pending runtime validation.",
          " * See inputs/cpu_reference.json for source revisions. This is not a device tree blob. */"]
    for index,model,cluster,node in records:
        rows += ["",f"/* Android CPU {index}: cpu@{node} */",f"&cpu{index} {{",
                 f'    compatible = "arm,{model}";', f'    unixnu,cluster-type = "{cluster}";', "};"]
    return "\n".join(rows)+"\n"

def generate():
    log,src=load_inputs()
    report=analyze(log,src)
    require(report["display"]["same_timing"] and report["display"]["same_programs"],"check inputs")
    cpu=(HERE/"inputs"/"cpu.txt").read_text(encoding="utf-8-sig")
    ref=json.loads((HERE/"inputs"/"cpu_reference.json").read_text(encoding="utf-8"))
    otas=set(re.findall(r"^ro\.build\.version\.ota=(.+)$",log,re.M))
    require(len(otas)==1,"OTA")
    return fragment(cpu_profile(cpu,ref,report,otas.pop()))

if __name__=="__main__":
    print(generate(),end="")
