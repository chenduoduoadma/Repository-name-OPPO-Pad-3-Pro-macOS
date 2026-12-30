"""OPD2401 / UniXNU hardware data adapter. Only reads files. Never opens a device."""
import argparse
import csv
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
RATES = {30, 48, 50, 60, 90, 120, 144}
PROGRAMS = {"On","Off","CabcOff","CabcUi","CabcVideo","CabcStillImage"} | {"Hz"+str(x) for x in RATES}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def one(pattern, text):
    found = re.findall(pattern, text, re.M)
    require(len(found) == 1, "Expected one field: " + pattern)
    return found[0]

def packet_rows(block):
    """Normalize the lengths, command type, wait and payload retained in PadDpuPanelData."""
    blob = bytes.fromhex(block["bytes"])
    require(block["mode"] in ("dsi_lp_mode","dsi_hs_mode"), "display command transport")
    offset, rows = 0, []
    while offset < len(blob):
        header = blob[offset:offset+7]
        require(len(header) == 7, "truncated DSI header")
        kind, last, vc, flags, delay, high, low = header
        size = high * 256 + low
        offset += 7
        require(last in (0,1) and vc == 0 and flags in (0,64), "unrecognized DSI framing")
        require(kind == 57 or (kind == 21 and size == 2), "unrecognized DSI packet")
        require(1 <= size <= 24 and offset + size <= len(blob), "DSI payload length")
        rows.append([kind, delay, size, *blob[offset:offset+size]])
        offset += size
    require(0 < len(rows) <= 255, "program size")
    return rows

def panel_compare(sources, log):
    a, b = sources["panel"], sources["uni"]
    rates = [float(x) for x in one(r"^supportedRefreshRates \[([0-9., ]+)\]", log).split(",")]
    require(all(abs(x-round(x)) < .01 for x in rates), "non-integer display mode")
    android = {round(x) for x in rates}
    require(len(rates)==len(RATES) and android == RATES, "Android display modes")
    require(set(a["times"]) == set(b["times"]) == set(map(str,RATES)), "source display modes")
    require(a["ctrl"] == [0,1] and a["reset"] == b["reset"], "DSI order or reset sequence")
    require(a["dsc"] == {"version":18,"slice-width":750,"slice-height":20,"slice-per-pkt":2,
                         "bit-per-component":8,"bit-per-pixel":8}, "DSC parameters")
    width, height = map(int, one(r"Display WxH: (\d+)x(\d+)", log))
    split = list(map(int, one(r"Left Split:(\d+) Right Split:(\d+)", log)))
    require(split == [a["halfWidth"]]*2 and [sum(split),a["height"]] == [width,height] == [3000,2120], "display split")
    times = []
    for hz in sorted(RATES):
        row = a["times"][str(hz)]
        require(len(row)==6 and all(type(v)==int and v>=0 for v in row), "bad porch")
        times.append([hz,*row,row==b["times"][str(hz)]])
    require(set(a["commands"]) == set(b["commands"]) == PROGRAMS, "program set")
    groups = []
    for key in sorted(PROGRAMS):
        left, right = a["commands"][key], b["commands"][key]
        rows = packet_rows(left)
        same_link = (left["mode"]=="dsi_lp_mode") == right["lp"]
        groups.append([key,len(rows),len(right["packets"]),same_link,rows==right["packets"]])
    return {"pixels":[width,height],"split":split,"timing":times,"programs":groups,
            "same_timing":all(r[-1] for r in times),"same_programs":all(x[-1] and x[-2] for x in groups),
            "panel_id_read":False}

def read_range(name, log):
    return tuple(map(int,one(r"^\s*"+name+r": (-?\d+)\.\.(-?\d+)$",log)))

def touch_compare(ref, log):
    require(re.search(r"spi0\.0/driver -> .*/novatek,nf_nt36532$",log,re.M), "touch SPI driver")
    require("spi@"+ref["spi"]+"/nt36532@0" in log, "touch SPI address")
    require(ref["mapping"]=="y,max_x-x" and ref["tilt_mapping"]=="ty,-tx","unsupported HID transform")
    for name,k in (("X","width"),("Y","height")):
        require(read_range("ABS_MT_POSITION_"+name,log)==read_range("ABS_"+name,log)==(0,ref[k]-1),"touch or pen "+name)
    require(read_range("ABS_MT_SLOT",log)==(0,ref["max_contacts"]-1),"finger slots")
    require(read_range("ABS_PRESSURE",log)==(0,ref["levels"]-1),"pressure")
    require(read_range("ABS_TILT_X",log)==read_range("ABS_TILT_Y",log)==(-ref["tilt"],ref["tilt"]),"tilt")
    return dict(ref)

def desktop(t,x,y):
    require(type(x) is int and type(y) is int and 0<=x<t["width"] and 0<=y<t["height"], "touch range")
    return y,t["width"]-1-x

def touch_frame(t, contacts):
    require(len(contacts)<=t["max_contacts"],"too many contacts")
    seen, result = set(), []
    for ident,x,y in contacts:
        require(type(ident) is int and 1<=ident<=t["max_contacts"] and ident not in seen, "contact ID")
        seen.add(ident)
        result.append((ident,*desktop(t,x,y)))
    return result

def pen(t,x,y,pressure,tx,ty):
    require(all(type(v) is int for v in (pressure,tx,ty)), "pen integer range")
    require(0<=pressure<t["levels"] and max(abs(tx),abs(ty))<=t["tilt"], "pen range")
    return *desktop(t,x,y),pressure,ty,-tx

def audio_compare(sources, log):
    # Runtime bus numbers and source labels are different namespaces.
    expr = r"^/sys/bus/i2c/drivers/aw882xx_smartpa/(\d+)-00([a-f0-9]{2})/of_node -> .*/i2c@([0-9a-f]+)/aw882xx_smartpa@([a-f0-9]{2})$"
    paths = re.findall(expr, log, re.M)
    def by_address(rows):
        grouped = {(x["mmio"],x["addr"]):x for x in rows}
        require(len(rows)==len(grouped)==6,"expected six unique amplifier endpoints")
        return grouped
    a,b = by_address(sources["amps"]),by_address(sources["oneAmps"])
    require(len(paths)==6 and {(base,addr) for _,addr,base,_ in paths}==set(a)==set(b), "amplifier paths")
    mapped, buses = [], {}
    for bus,addr,base,of_addr in sorted(paths):
        require(addr==of_addr and buses.setdefault(bus,base)==base,"inconsistent I2C endpoint")
        aa,bb = a[(base,addr)], b[(base,addr)]
        require(aa["channel"]==bb["channel"],"amplifier channel")
        mapped.append([int(bus),aa["label"],"0x"+base,"0x"+addr,bb["index"],bb["channel"]])
    require(len(buses)==2 and len(set(buses.values()))==2,"inconsistent buses")
    return mapped

def analyze(log,src):
    def prop(k):
        items=re.findall("^"+re.escape(k)+r"=(.+)$",log,re.M)
        require(len(items)==2 and items[0]==items[1],"missing or changed: "+k)
        return items[0]
    model,device,project,soc=[prop(k) for k in ("ro.product.model","ro.product.device","ro.boot.prjname","ro.soc.model")]
    require((model,device,project,soc)==("OPD2401","OP5D76L1","23926","SM8650"), "not the OPD2401 profile")
    lock=prop("ro.boot.vbmeta.device_state")
    require((prop("ro.boot.flash.locked"),lock,prop("ro.boot.verifiedbootstate"),prop("sys.boot_completed"))==
            ("1","locked","green","1"),"state differs from factory-locked Android snapshot")
    touch=touch_compare(src["touch"],log)
    panel=panel_compare(src,log)
    sensors=[x for x in src["sensors"] if re.search("^"+re.escape(x)+r"\s",log,re.M)]
    require(len(sensors)==4,"sensor names")
    amps=audio_compare(src,log)
    aliases=dict(re.findall(r"^/dev/block/by-name/(super|userdata) -> /dev/block/(sd[a-z]\d+)$",log,re.M))
    require(aliases=={"super":"sda13","userdata":"sda14"},"unexpected storage aliases")
    mem=int(one(r"^MemTotal:\s+(\d+) kB$",log))
    ports=src["ports"]
    return {"scope":"OFFLINE_EVIDENCE_ONLY","device":model,"code":device,"project":project,"soc":soc,
            "build":prop("persist.sys.oplus.ota_ver_display"),"slot":prop("ro.boot.slot_suffix"),"lock":lock,
            "main_model_match":model==ports["primary"]["model"],"fork_model_match":model in ports["fork"]["models"],
            "fork_project_match":project in ports["fork"]["projects"],
            "display":panel,"input":touch,"sensors":sensors,"audio_by_controller":amps,
            "storage_aliases":aliases,"memory_reported_kib":mem,
            "unverified":["bootloader interface","physical memory and reserved regions","UFS geometry",
                          "physical LCD assembly","amp chip IDs and speaker calibration","XNU driver behavior"],
            "bootable":False,"installation_supported":False}

def load_inputs(path=HERE/"inputs"/"android.txt"):
    return path.read_text(encoding="utf-8-sig"),json.loads((HERE/"inputs"/"source_facts.json").read_text(encoding="utf-8"))

def main():
    parser=argparse.ArgumentParser(description="Offline OPD2401 hardware comparison, no USB or boot functions")
    parser.add_argument("--snapshot",type=Path,default=HERE/"inputs"/"android.txt")
    parser.add_argument("--output",type=Path,help="New output directory. Default: print summary only")
    opts=parser.parse_args()
    report=analyze(*load_inputs(opts.snapshot))
    d=report["display"]
    print("OPD2401 |",report["build"],"|",report["lock"])
    print("Display timing:",sum(row[-1] for row in d["timing"]),"/ 7")
    print("Panel programs:",sum(row[-1] and row[-2] for row in d["programs"]),"/ 13")
    print("Touch range, stylus, six amp endpoints and four sensor names matched.")
    print("OFFLINE ONLY | OPD2401 installation unsupported | No boot image generated.")
    if opts.output:
        opts.output.mkdir(parents=True,exist_ok=False)
        (opts.output/"opd2401.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        def table(name,header,rows):
            with (opts.output/name).open("x",encoding="utf-8-sig",newline="") as f:
                csv.writer(f).writerows([header.split(),*rows])
        table("timings.csv","Hz HPW HBP HFP VPW VBP VFP UniXNU一致",d["timing"])
        table("programs.csv","指令组 OPPO包数 UniXNU包数 传输模式一致 归一化数据一致",d["programs"])
        table("audio.csv","Android总线 源码标签 控制器 地址 UniXNU索引 参考声道",report["audio_by_controller"])
    return 0 if d["same_timing"] and d["same_programs"] else 1

if __name__=="__main__":
    raise SystemExit(main())
