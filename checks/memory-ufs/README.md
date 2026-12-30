# OPPO Pad 3 Pro 国行 16 GB 版的 macOS 内存及 UFS 适配核对

2026-12-30　｜　OPD2401 / OP5D76L1 / 项目 23926　｜　16 GB + 512 GB（用户提供）　｜　v02

**可以沿用一加平板 Pro 的硬件定义做开发参考。现有数据不足以确定本机可供 XNU 使用的完整物理内存，也不足以确定 UFS 上可用于 macOS 的空间。** 不建议用一加的内存表或分区参数生成本机安装镜像。

本次只读检查沿用已授权的 Android ADB。设备运行 ColorOS 16.0.5.1201，OTA 为 `OPD2401_11.F.26_2260_202608061906`，B 槽，锁定状态为 1，Verified Boot 为 green。未重启、解锁、修改系统配置或读写原始分区。工程不包含启动镜像、安装器或刷写脚本。

后续的[分区与别名核对](../../storage/README.md)补充了 139 个节点的清单和 super 内部布局。外层 GPT 的起止位置仍待核实。

## 1. 证据范围

| 证据 | 能确认的内容 | 无法据此确认的内容 |
|---|---|---|
| [平板读数](inputs/device.txt)及[驱动绑定](inputs/drivers.txt) | 运行内核 6.1.141，内存目录与选定属性名、设备节点、UFS 逻辑单元和部分分区别名 | 主内存及保留区的真实 reg 数值、分区边界、逻辑块大小 |
| [OPPO 设备树](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/kernel_platform/qcom/proprietary/devicetree/qcom/pineapple.dtsi#L22-L49)及[23926 板级入口](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/kernel_platform/qcom/proprietary/devicetree/oplus/caihong-23926-pineapple-overlay.dts#L1-L19) | SoC 和板级公开配置，23926、23927 使用同一组入口 | 固件启动时对设备树做出的修改 |
| OPPO [内核主仓](https://github.com/oppo-source/android_kernel_oppo_sm8650/blob/db970dc17f54f9238bbe54cb55e7b8bc6aa0847e/Makefile#L1-L5)和 [common 仓](https://github.com/oppo-source/android_kernel_common_oppo_sm8650/blob/18b486e01821a6cfb49d354903114f4ff57dcabf/Makefile#L1-L5) | 同名 Android 16 平板分支的 Makefile 均标 6.1.118 | 与实机 6.1.141 的逐行一致性。未取得与设备后缀 g5cdab3b518c1 对应的完整构建 |
| [UniXNU 一加参考表](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/firmware/Platforms/OnePlus/caihongPkg/Library/MemoryMapLib/MemoryMapLib.c#L35-L83) | OPD2404 的 13 段 PadRam 及相邻保留边界。[板级构建配置](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/firmware/Platforms/OnePlus/caihongPkg/caihong.dsc#L80)启用所采集的内存段 | OPD2401 是否可以安全采用这些范围 |

[31 个固定来源](sources.csv)列出文件链接和 Git blob 标识。其中 OPPO 与 OnePlus Android 16 的 SoC、MTP、OPLUS 公共配置、caihong 项目入口、caihong 公共配置、显示定义这六对文件的 Git blob 分别相同。它们与 macOS 项目属于不同来源。

## 2. 56 个保留内存节点

主内存节点 [memory/reg](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/kernel_platform/qcom/proprietary/devicetree/qcom/pineapple.dtsi#L23-L27) 在公开 SoC 源码中是四个 0，不能从这里算出实机 16 GB 的分布。两次读取平板的 reserved-memory 子目录和选定属性名，结果相同。用 [SoC 表](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/kernel_platform/qcom/proprietary/devicetree/qcom/pineapple.dtsi#L3285-L3612)、[OPLUS 公共覆盖](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/kernel_platform/qcom/proprietary/devicetree/oplus/pineapple_overlay_common.dtsi#L55-L80)、[调试](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/kernel_platform/qcom/proprietary/devicetree/qcom/pineapple-debug.dtsi#L3-L16)、[显示](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/vendor/qcom/proprietary/display-devicetree/display/pineapple-sde-display.dtsi#L67-L85)、[WLAN](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/vendor/qcom/proprietary/wlan-devicetree/oplus/caihong-23926-wlan-pineapple-overlay.dtsi#L35-L44) 和 [caihong 状态覆盖](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/kernel_platform/qcom/proprietary/devicetree/oplus/caihong_overlay_common.dtsi#L132-L144)进行离线逐项对照，56 个名称和所筛选的属性名集合均相符。

| 分类 | 数量 | 对移植的影响 |
|---|---:|---|
| 源码中非零、未被这里的板级配置禁用的固定段 | 36 | 作为优先排除的候选地址。去除一处重复覆盖后合计约 393.48 MiB |
| 板级源码设为 disabled 的固定段 | 3 | 两个 MPSS DSM 区域和一个 MPSS 区域。真机只能确认存在 status 属性，不能据此认定可回收 |
| reg 为零长度占位 | 2 | demura_region_0 和 demura_region_1。开机后是否被赋值待查 |
| 通过 size 请求的区域 | 15 | 请求合计约 430.25 MiB。部分可复用，位置受分配约束和运行环境影响 |
| 合计 | **56** | 其中 41 个有 reg，15 个有 size。[逐项数据表](results/tables/regions.csv) |

**两个总量不能直接从 16 GB 中相减。** [设备树规范](https://devicetree-specification.readthedocs.io/en/latest/chapter3-devicenodes.html)区分定址保留与动态分配。[Linux FDT 处理](https://github.com/oppo-source/android_kernel_common_oppo_sm8650/blob/18b486e01821a6cfb49d354903114f4ff57dcabf/drivers/of/fdt.c#L574-L596)会检查节点是否启用，[按大小分配的处理](https://github.com/oppo-source/android_kernel_common_oppo_sm8650/blob/18b486e01821a6cfb49d354903114f4ff57dcabf/drivers/of/of_reserved_mem.c#L81-L143)还会使用对齐和分配范围约束。Android 动态池的最终位置也不能直接套给 XNU。

### 三处值得保留的边界证据

下表中的区间均包含起点，不包含终点，均来自公开源码。

| 区域 | 参考区间 | 验证结果 |
|---|---|---|
| 固件日志 | 0x81CE4000 至 0x81CF4000 | [OPLUS 的 64 KiB 日志](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/kernel_platform/qcom/proprietary/devicetree/oplus/pineapple_overlay_common.dtsi#L55-L67)完全落在 [SoC 合并区](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/kernel_platform/qcom/proprietary/devicetree/qcom/pineapple.dtsi#L3320-L3329)内。按区间并集计算可避免重复扣除 |
| 传感器与音频 DSP | 0x9DF00000 至 0xA3180000 | [实际生效的源码行](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/kernel_platform/qcom/proprietary/devicetree/qcom/pineapple.dtsi#L3491-L3499)给出 0x5280000，前面的较小值在注释中。一加 PadRam03 恰从终点开始 |
| 开机显示 | 0xD5100000 至 0xD7C00000 | [显示保留区](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/vendor/qcom/proprietary/display-devicetree/display/pineapple-sde-display.dtsi#L67-L72)长 43 MiB，和 [UniXNU 显示表](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/package/PadDpuTables.inc#L9-L14)相符，PadRam06 恰从终点开始 |

把 36 个固定候选段分别按原边界和向外扩至 16 KiB 页边界处理，再与一加的 13 个 PadRam 区间做交集检查。两组均无交集。把 3 个禁用项也纳入保守检查，仍无交集。详见 [逐段比对](results/tables/banks.csv)。这个结果无法覆盖运行时追加的保留、动态池、实际固件占用或完整内存银行的缺口。

## 3. 279 号目录为何缺失

实机可见 126 个内存块目录，编号为 16–26、28–31、272–278、280–383。实机内核为 4 KiB 页。OPPO [common 分支定义](https://github.com/oppo-source/android_kernel_common_oppo_sm8650/blob/18b486e01821a6cfb49d354903114f4ff57dcabf/arch/arm64/include/asm/sparsemem.h#L15-L27)、[最小块定义](https://github.com/oppo-source/android_kernel_common_oppo_sm8650/blob/18b486e01821a6cfb49d354903114f4ff57dcabf/include/linux/memory.h#L21-L25)及[默认块大小实现](https://github.com/oppo-source/android_kernel_common_oppo_sm8650/blob/18b486e01821a6cfb49d354903114f4ff57dcabf/drivers/base/memory.c#L112-L116)支持采用 128 MiB 作假设。另一份 [ARM64 配置](https://github.com/oppo-source/android_kernel_oppo_sm8650/blob/db970dc17f54f9238bbe54cb55e7b8bc6aa0847e/arch/arm64/include/asm/sparsemem.h#L15-L34)还存在不同的编译分支，且 memory_block_size_bytes 是可覆盖的弱符号。未读到本机 block_size_bytes。

| 在每块 128 MiB 的假设下 | 一加参考覆盖 | 未被一加参考覆盖 |
|---|---:|---:|
| 277 号，OPPO 可见 | 119 MiB | 9 MiB |
| 278 号，OPPO 可见 | 95 MiB | 33 MiB |
| 279 号，OPPO 未见 | 0 MiB | 128 MiB |

将一加 PadRam09–12 投影到这些编号，得到 272–278、280–383，与本机高编号的 111 项全部相符。[不同块大小的对照](results/tables/block_hypotheses.csv)及[逐块计算](results/tables/high_blocks_128.csv)均已保存。

**反例**　111 × 128 MiB 为 14,208 MiB，一加四段高地址范围仅覆盖 14,166 MiB。若将可见的 111 块一律按整块可用处理，会比参考表多算 42 MiB。该差额是模型演算，无法当作 OPD2401 实测损失。[Linux 内存块说明](https://docs.kernel.org/admin-guide/mm/memory-hotplug.html)也指出一个目录对应的范围可以包含空洞。

## 4. UFS 的两层证据

### 4.1 控制器及驱动

[SoC 层](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/kernel_platform/qcom/proprietary/devicetree/qcom/pineapple.dtsi#L1429-L1490)中的 PHY 和 HCI 初始状态为 disabled。由 [MTP 覆盖入口](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/kernel_platform/qcom/proprietary/devicetree/qcom/pineapple-mtp-overlay.dts#L1-L10)纳入的 [板级配置](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/kernel_platform/qcom/proprietary/devicetree/qcom/pineapple-mtp.dtsi#L47-L99)提供电源、复位和使能。实机可见对应控制器及驱动绑定，不能只读基础 dtsi 就判定 UFS 未启用。

| 硬件字段 | OPPO 与 UniXNU 源码 | 实机证据 |
|---|---|---|
| UFS PHY | 0x01D80000，长度 0x2000 | 节点基址对应，驱动模块 phy_qcom_ufs_qmp_v4_pineapple |
| UFS HCI | 0x01D84000，长度 0x3000 | 节点基址对应，控制器驱动 ufshcd-qcom，模块 ufs_qcom |
| MCQ SQD 与 VS | 分别为 0x01DA5000、0x01DA4000，长度分别为 0x2000 和 0x10 | 仅源码比对，未进行寄存器读写 |
| SMMU Stream ID | 两边均为 0x60 | Android 下观察到控制器属于 iommu_groups/2。这个编号不等于 Stream ID，不能推断引导交接时的映射状态 |

对照来源为 [OPPO IOMMU 描述](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/kernel_platform/qcom/proprietary/devicetree/qcom/pineapple.dtsi#L1585-L1597)、[一加固件映射](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/firmware/Platforms/OnePlus/caihongPkg/Library/MemoryMapLib/MemoryMapLib.c#L96-L105)、[MCQ 驱动](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/package/PadUfsMcq.inc#L255-L261)及 [SMMU 状态检查](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/package/PadUfsSmmu.h#L11-L17)。本机 /proc/config.gz 的内建配置没有启用部分 Qualcomm 驱动，但 [sysfs 实际绑定](inputs/drivers.txt)显示外部模块已加载。应以运行状态判断设备是否存在。

### 4.2 逻辑单元、分区与扇区

| LUN | 磁盘 | 可见分区节点数 | 本次核对到的用途 |
|---:|---|---:|---|
| 0 | sda | 14 | persist 为 sda2，metadata 为 sda10，super 为 sda13，userdata 为 sda14 |
| 1、2、3 | sdb、sdc、sdd | 6、6、8 | 未进一步判定用途 |
| 4 | sde | 91 | 可见 Android A/B 启动、恢复、设备树等分区别名 |
| 5 | sdf | 14 | 未进一步判定用途 |

共 139 个 Linux 分区节点。[逐 LUN 清单](results/tables/lun.csv)记录选取的别名。未读取 GPT，也没有证据表明磁盘存在可用于 macOS 的未分配空间。

[UniXNU 的数据路径](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/package/DirectUfsData.inc#L1134-L1140)按 4096 字节计算扇区，[块设备配置](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/package/DirectUfsData.inc#L1250-L1257)也使用该值。Android 报告的 4096 是 CPU 内存页大小。**本机 UFS 逻辑块大小、容量和分区首尾尚未验证。** 不能依据 512 GB 商品规格、userdata 的文件系统剩余空间或 Linux 分区编号推断这些参数。

## 5. OPD2401 的适配顺序

1. **单独维护板级数据。** 可选用一加的 SoC、UFS 控制器和屏幕定义作为核对起点。OPD2401 的实际内存表和磁盘边界保留为空，当前仅输出[分析摘要](results/tables/summary.json)。
2. **先核对内存。** 如能从厂商开发资料或受支持的诊断环境取得与该 OTA 对应的运行时 FDT、固件内存描述和保留表，逐段核对主内存、动态区、固件占用及显示区域。只有实际可用区间可以用于 XNU 页边界校验。
3. **再核对存储。** 在有厂商支持的启动条件后，以只读方式核对 UFS 逻辑块大小、LUN 容量、GPT 主备表及分区范围。验证驱动识别与休眠恢复之前，不将内部存储作为可写目标。
4. **独立验证启动条件。** 这轮工作没有解决 Bootloader 入口。没有在 OPD2401 上运行 UEFI、XNU 或 macOS。本报告不能用于证明设备可刷或启动成功。

## 复查方法

[离线程序](audit.py)只读本目录保存的实机记录和从固定源码提取的字段，不会连接平板或网络。Python 3.12 下可执行以下命令。

```powershell
python.exe -B -X utf8 audit.py
python.exe -B -X utf8 -m unittest -v
```

需新建一份计算结果时给第一条命令增加 `--save results/recheck`，目标目录必须尚不存在。已保存[测试日志](results/tests.txt)。[读取记录](inputs/read_commands.txt)用于说明采集范围。源码提取值在 [regions.json](inputs/regions.json)、[oneplus_map.json](inputs/oneplus_map.json)、[ufs.json](inputs/ufs.json)。前两份文件的地址和长度为十六进制字符串，第三份为十进制字节值。脚本不重建编译后的 DTB，结果限定于所列来源和字段。
