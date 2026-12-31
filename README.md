# OPPO Pad 3 Pro 的 macOS 移植研究

**国行 OPD2401 · 16 GB + 512 GB · 更新至 2026-12-31**

这台平板仍运行 ColorOS，Bootloader 处于锁定状态。已建立 Fastbootd 连接，但尚未建立可用的 Bootloader Fastboot 连接。**目前没有在 OPD2401 上启动 UEFI、XNU 或 macOS，也没有可刷写的镜像。**

本仓库记录一台 OPD2401 与一加平板 Pro 移植项目的硬件差异。公开材料包括 Dot 的测试记录、筛选后的 Android 读数、源码定位表和可在电脑上复查的 Python 脚本。

## 2026-12-31 进展

[新一轮 Fastbootd / Bootloader Fastboot 实测及原厂降级记录](docs/2026-12-31-fastbootd.md)：ColorOS 17.0.0.101(CN01) 的 Fastbootd 已通过 Windows 驱动建立连接，实际查询返回 is-userspace=yes、unlocked=no、current-slot=a。随后从 Fastbootd 请求重启到 Bootloader，176 次 Fastboot 枚举无响应，平板正常返回 Android。官方助手已列出 ColorOS 16 降级选项，目前下载中；未确认降级成功或 BL 解锁。


## 2026-12-30 进展

| 记录 | 已核实 | 还缺什么 |
| --- | --- | --- |
| [Dot 的三次重启测试](docs/2026-12-30-dot.md) | OEM 开关关闭两次、开启一次。共做了 314 次 Fastboot 枚举，后两轮另有 653 次 USB PnP 采样 | 可验证的启动入口及实际解锁许可值 |
| [Android 硬件与官方源码](hardware/README.md) | OPPO 与一加公开源码中选取的 15 对文件逐对相同。实机 12 项字段与参考配置相符 | 实际 LCD 料号、功放子型号、驱动运行效果 |
| [CPU、显示、触控与音频](checks/board/README.md) | 生成 8 核 CPU 设备树片段。候选面板的 7 档时序、13 组共 153 个指令包与一加参考数据相符。核对了触控坐标与 6 个功放端点 | CPU 片段未编译，尚未在 XNU 下验证多核、点屏、触控或外放 |
| [物理内存与 UFS 控制器](checks/memory-ufs/README.md) | 对照 56 个保留内存节点的名称和所选属性名，核对 UFS 控制器、PHY 与驱动绑定 | 启动时的内存地址和保留表，固件占用与动态分配结果 |
| [UFS 分区与 super 布局](storage/README.md) | 6 个逻辑单元可见 139 个分区节点，135 个有对应别名。两份元数据各列 17 个普通动态分区 | 各逻辑单元的容量、逻辑块大小、主备 GPT 及分区首尾 LBA |

## F.26 固件二进制核对（2026-12-30 更新）

已从与实机显示版本相符的 OTA 单独提取 vendor_boot 和 dtbo 镜像，两份 SHA-256 均与提取器公布值匹配。解析出 8 枚基础 DTB 与 8 枚 DTBO，其中含 23926/23927 共用的板级覆盖配置；8 个候选组合的 56 个静态保留内存节点均与此前快照相符。

[完整报告、脚本与对照表](checks/firmware-f26/README.md)包含镜像来源、哈希、16 枚设备树清单和静态内存分析。固件中的 /memory/reg 仍是零值占位，**尚不能确定真实物理内存布局或安全启动配置**；未取得实机分区哈希、未独立验证 AVB 签名，也未进行刷写或 macOS 启动。仓库不包含厂商镜像。

## 这台设备（2026-12-30 F.26 历史基线）

| 项目 | 记录 |
| --- | --- |
| 型号、代号、项目号 | OPD2401 / OP5D76L1 / 23926 |
| 平台 | 骁龙 8 Gen 3 领先版，SM8650，pineapple，Adreno 750 v2 |
| 系统 | Android 16，ColorOS `OPD2401_16.0.5.1201(CN01C20P01)` |
| OTA 与内核 | `OPD2401_11.F.26_2260_202608061906`，Linux 6.1.141 |
| 启动状态 | B 槽，`locked`，Verified Boot 为 `green`，安全补丁 2026-08-01 |

[Android 采集记录](checks/board/inputs/android.txt)来自同一台机器。容量规格由设备持有者提供。Dot 的重启测试先于后续只读采集。后续采集没有再次重启，也未解锁、刷写、降级、切槽或改动分区。

## 为什么还不能沿用一加的配置

- **内存**　公开设备树的主内存地址和长度为占位值。OPPO 公开分支标注 6.1.118，实机为 6.1.141。即使按每块 128 MiB 的假设计算，可见的 111 个高编号目录全部按整块计入，也会比一加参考范围多算 42 MiB。这个差值来自模型，不能用来推算本机可用内存。详见[逐块计算](checks/memory-ufs/results/tables/high_blocks_128.csv)。
- **存储**　`super` 对应 `sda13`，元数据给出的大小为 14 GiB。两份表的 [240 段区间](storage/03_super相对区间.csv)都以同一个 `super` 为起点，不能合并计算空闲空间。内部偏移的 512 字节单位、元数据中的 4096 字节逻辑块均不能直接用作外层 GPT 的扇区参数。
- **启动**　OEM 开关可操作，Android 也记录了 `bootloader` 启动原因，但电脑端没有获得可用的 Fastboot 连接。三轮记录不足以判断其他固件或主机环境的结果。

下一步需要同型号、同版本的运行时设备树与固件内存报告，以及各 UFS 逻辑单元的只读分区报告。[待核对字段和只读命令](storage/README.md)列出了目前能取得的范围。无需提供设备序列号、个人文件、整盘镜像或账号信息。

## 在电脑上复查

在仓库根目录使用 Python 3.12 运行以下命令。测试只读归档数据，无需连接平板或下载源码。

```sh
python -B -X utf8 -m unittest discover -s checks/board -v
python -B -X utf8 -m unittest discover -s checks/memory-ufs -v
python -B -X utf8 -m unittest discover -s storage -v
```

本次通过 31 项离线测试，其中板级数据 18 项、内存及 UFS 控制器 10 项、分区清单 3 项。详情见[板级结果](checks/board/results/board/opd2401.json)、[内存及 UFS 摘要](checks/memory-ufs/results/tables/summary.json)和[分区复核脚本](storage/test_storage.py)。这些测试只覆盖所列数据和计算过程。

## 资料来源与致谢

- [duoduoCh 的原始测试帖](https://github.com/breezeczz/UniXNU-caihong/issues/4#issuecomment-8210226493)，记录 Dot 协助完成的三次测试。
- [s45698331-cmd 的 OPD2401 研究笔记](https://github.com/s45698331-cmd/oppo-pad-3-pro-opd2401-notes)，提供另一台 8 GB 机型的对照。
- [breezeczz/UniXNU-caihong](https://github.com/breezeczz/UniXNU-caihong)、[xin1104/oneplus-pad-pro-macos](https://github.com/xin1104/oneplus-pad-pro-macos) 和 [ABC9118/caihong-UEFI](https://github.com/ABC9118/caihong-UEFI)，提供一加机型的移植参考。
- [OPPO 与一加的 15 对源码文件](hardware/源码对照_15组.csv)、[板级资料](checks/board/sources.csv)、[内存与 UFS 资料](checks/memory-ufs/sources.csv)列出核对的文件及版本。

本仓库为独立研究记录，与 OPPO、一加、Apple 及上述项目维护者无隶属关系。
