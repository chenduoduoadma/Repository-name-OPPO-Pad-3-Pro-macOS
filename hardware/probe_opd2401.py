r"""用现有 ADB USB 授权读取 OPD2401 的硬件公开信息。仅在本机创建新的 UTF-8 记录。
Python 3.9+，命令示例 python probe_opd2401.py adb
不用 root，不操作分区，不调用 fastboot，不记录序列号或完整 dumpsys。
"""
from datetime import datetime
from pathlib import Path
import re
import subprocess
import sys

ADB = sys.argv[1] if len(sys.argv) == 2 else r"adb"
now = datetime.now().astimezone()
out = Path(__file__).resolve().parent / ("OPD2401_" + now.strftime("%Y%m%d_%H%M%S") + ".txt")
rows = []
def read(command):
    r = subprocess.run([ADB,"-d","shell",command], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       encoding="utf-8", errors="replace",timeout=20)
    return r.stdout.replace("\u200e","").strip()

def add(section, *lines):
    rows.extend(["",f"[{section}]",*lines])

def links(section, patterns):
    cmd = 'for f in ' + patterns + '; do t=$(readlink "$f") && echo "$f -> $t"; done'
    paths = [line for line in read(cmd).splitlines()
             if not line.startswith("/sys/class/input/event") or "/spi0.0/" in line]
    add(section, *(paths or ["(no link visible)"]))

def state():
    props = "ro.product.model ro.product.device ro.boot.prjname ro.soc.model ro.board.platform ro.boot.slot_suffix ro.build.display.id persist.sys.oplus.ota_ver_display ro.build.version.ota ro.build.version.security_patch ro.boot.flash.locked ro.boot.vbmeta.device_state ro.boot.verifiedbootstate ro.boot.bootreason sys.boot_completed sys.usb.state"
    return read('for p in '+props+'; do echo "$p=$(getprop $p)"; done')

first = state()
if "ro.product.model=OPD2401" not in first.splitlines():
    raise SystemExit("An authorized OPD2401 attached via USB is required.")
rows.extend(["OPD2401 / Android hardware observations",now.isoformat(timespec="seconds"),
             "Selected device fields only. No raw input events, account data or device serials."])
add("A | getprop, uname -r, MemTotal, page size, GPU",first,read("uname -r; head -n 1 /proc/meminfo; getconf PAGE_SIZE; cat /sys/class/kgsl/kgsl-3d0/gpu_model"))
def blocks():
    return sorted(map(int,re.findall(r"^memory(\d+)$",read("ls -1 /sys/devices/system/memory"),re.M)))
m1,m2 = blocks(),blocks()
add("B | /sys/devices/system/memory", f"count={len(m1)} / {len(m2)}, repeated list equal={m1==m2}",str(m1),str(m2))
screen = read("dumpsys display | grep -m 1 'DisplayDeviceInfo.*local:'")
rates = re.search(r"supportedRefreshRates \[[0-9., ]+\]",screen)
hwc = read("dumpsys android.hardware.graphics.composer3.IComposer/default | grep -E 'Left Split:|Display WxH:|Mode:Video Primary:true|FPS min:'")
add("C | wm, dumpsys display, HWC composer",read("wm size; wm density"),
    rates[0] if rates else "(no refresh rates parsed)",hwc)
platform="/sys/bus/platform/devices/"
links("D | display and GPU", " ".join(platform+p for p in
      ["*mdss_mdp/of_node","*sde_rscc/of_node","*dsi_ctrl*/of_node","*dsi_phy*/of_node","*dsi_phy*/driver",
       "*dsi-display-primary/driver","*kgsl-3d0/of_node"]))
links("E | touch", "/sys/bus/spi/devices/spi0.0/driver /sys/bus/spi/devices/spi0.0/of_node /sys/class/input/event*")
caps=read("getevent -pl")
devices=[]
for chunk in re.split(r"(?=add device \d+: )",caps):
    name=re.search(r'name:\s+"(touchpanel(?:_pen|_kpd)?)"',chunk)
    if not name: continue
    event=re.search(r"/dev/input/event\d+",chunk)
    devices.append((event[0] if event else "")+" "+name[1])
    for axis,lo,hi in re.findall(r"(ABS_(?:MT_SLOT|MT_POSITION_X|MT_POSITION_Y|PRESSURE|TILT_X|TILT_Y|X|Y))\s*:.*?min (-?\d+), max (-?\d+)",chunk):
        devices.append(f"  {axis}: {lo}..{hi}")
add("F | getevent -pl, capabilities only", *devices)
links("G | audio", "/sys/bus/i2c/drivers/aw882xx_smartpa/*-00*/of_node /sys/bus/i2c/devices/13-000e/driver /sys/bus/i2c/devices/13-000e/of_node /sys/bus/platform/devices/wcd939x-codec/driver /sys/bus/platform/devices/wcd939x-codec/of_node /sys/bus/soundwire/devices/wcd*/driver")
rows.append(read("dumpsys input | grep -o 'pineapple-mtp-snd-card' | sort -u"))
links("H | UFS and logical disk aliases", "/sys/bus/platform/devices/*ufshc/of_node /sys/bus/platform/devices/*ufshc/driver /sys/bus/platform/devices/*ufsphy_mem/of_node /sys/block/sd? /dev/block/by-name/super /dev/block/by-name/userdata")
rows.append("sda entries: "+", ".join(sorted(re.findall(r"^sda\d+$",read("ls /sys/block/sda/"),re.M),key=lambda s:int(s[3:]))))
links("I | USB, WLAN and Bluetooth"," ".join(platform+p+s for p in ["*dwc3","*ssusb","*cnss-kiwi","*bt_kiwi"] for s in ["/of_node","/driver"])+" /sys/bus/pci/devices/*/driver")
sensors=read("dumpsys sensorservice | grep -E 'icm4x607|mmc56x3x|tcs3701|bu52053nvx'")
sensor_names=re.findall(r"(?i)\b(?:icm4x607|mmc56x3x|tcs3701|bu52053nvx) (?:Accelerometer|Gyroscope|Magnetometer|Oplus Ambient Light Sensor|Oplus Hall Effect Sensor) (?:Non-wakeup|Wakeup)",sensors)
add("J | Android sensor names",*sorted(set(sensor_names)))
add("K | Restricted fields (standard shell)")
for source in ["/proc/devinfo/lcd","/sys/devices/system/memory/block_size_bytes",
               "/sys/block/sda/queue/logical_block_size","/sys/block/sda/device/model",
               "/sys/bus/platform/devices/1d84000.ufshc/string_descriptors/manufacturer_name",
               "/sys/bus/platform/devices/1d84000.ufshc/string_descriptors/product_name",
               "/sys/bus/platform/devices/1d84000.ufshc/string_descriptors/product_revision"]:
    status=read("cat "+source+" >/dev/null")
    rows.append(source+" | "+(status if status else "readable, contents withheld"))
last=state()
add("L | final getprop",last,"Selected properties identical: "+str(first==last))
with out.open("x",encoding="utf-8-sig") as f:
    f.write("\n".join(rows)+"\n")
print(out)
