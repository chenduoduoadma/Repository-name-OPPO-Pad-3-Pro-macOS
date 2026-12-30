# OPD2401 实际内存和 UFS 分区还要怎样核实

2026-12-30　｜　国行 16 GB + 512 GB　｜　ColorOS 16.0.5.1201 F.26　｜　项目 23926　｜　B 槽

## 当前进展

已经通过 Android USB 调试的标准只读接口取得系统所列的分区节点、别名与 super 动态分区表。完整物理地址和磁盘 GPT 尚未取得。平板未重启、未切槽、未刷写。

- [139 个节点](01_分区节点与别名.csv)来自 /sys/block/sd? 的分区目录。对照 /dev/block/by-name 和 /dev/block/bootdevice/by-name 的链接，135 个名称一致。sdb6、sdc6、sde91、sdf14 在两处均未找到别名，无法判断用途。
- [super 汇总](02_super分区汇总.csv)和[240 个相对区间](03_super相对区间.csv)来自 Android 自带 lpdump。super 对应 sda13，元数据声明 15,032,385,536 字节，即 14 GiB。槽 0、1 均列有 17 个普通动态分区，另分别有 10、6 个 COW 条目。当前 B 槽 17 个普通分区的名称与 mapper 对应，容量与[JSON 输出](04_B槽元数据.json)逐项一致。两套表描述同一个 super，不能相加。COW 条目不能视为可用空间。
- 头部报告元数据槽数 3。槽 2 返回 Failed to read metadata，未判定原因。这个结果不能证明 GPT 有损坏，也不能推断存在第三套可启动系统。
- [采集前后选定字段](05_只读核对状态.txt)保留了当前访问限制。未读取任何用户分区的文件内容。未提取设备序列号。

## 复核命令

将 Android Platform-Tools 加入 PATH，连接已授权的单台平板。在 PowerShell 中，以下命令会把结果显示在终端。lpdump 的 --slot 只选择读取哪份元数据，不改变启动槽。

```powershell
$adb = 'adb'
& $adb -d shell getprop ro.boot.slot_suffix
& $adb -d shell lpdump --slot=1 --json
& $adb -d shell lpdump --slot=1
& $adb -d shell lpdump --slot=0
& $adb -d shell 'ls -l /dev/block/by-name'
```

[AOSP 定义](https://android.googlesource.com/platform/system/core/+/refs/heads/main/fs_mgr/liblp/include/liblp/metadata_format.h#109)中，动态分区表的偏移单位为 512 字节。表 03 使用相对 super 的半开区间。JSON 中的 4096 表示动态分区元数据的逻辑块大小。GPT 分区的 EndingLBA 则包含终点，实际磁盘逻辑块大小未独立验证。禁止据此换算外层 GPT 的写入位置。

## 仍需要的两类资料

1. 内存需要本机、同一版本在启动后实际传给系统的设备树中 /memory/reg、/reserved-memory 子节点及其属性、保留表或固件内存报告。动态申请区要核对实际分配与生命周期。公开设备树的 /memory/reg 为全零占位，无法从 16 GB 容量、目录号或普通 OTA 静态 DTB 推定完整可用范围。
2. UFS 需要 sda 至 sdf 各自的容量、逻辑块大小、GPT 分区名、首尾 LBA、主备 GPT 一致性结果。只需只读报告，不需要 userdata 或整盘镜像。原厂量产表只能作为交叉核对依据。

当前 ADB 身份无法读取主内存范围、磁盘逻辑块大小和分区起止；可向 [OPPO 官方支持](https://www.oppo.com/cn/contact/)询问是否提供此型号的只读诊断报告。没有证据表明售后一定能提供。只核对信息，避免复位、降级、改分区或刷机。参见[设备树规范](https://devicetree-specification.readthedocs.io/en/latest/chapter3-devicenodes.html)与[UEFI GPT 规范](https://uefi.org/specs/UEFI/2.10/05_GUID_Partition_Table_Format.html)。
