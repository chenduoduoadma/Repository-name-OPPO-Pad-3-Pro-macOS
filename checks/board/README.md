# OPD2401 的 macOS 移植准备记录

2026-12-30　｜　国行 OPPO Pad 3 Pro　｜　OP5D76L1 / 23926　｜　16 GB + 512 GB　｜　v01

**进度到电脑端的硬件适配验证。平板仍运行 ColorOS 16.0.5.1201，B 槽、Bootloader 锁定、验证状态 green。此目录没有安装器、完整设备树、系统镜像或可启动固件。**

## 先看哪些文件

- [机器可读的对照结果](results/board/opd2401.json)记录 OPD2401 身份、触控范围、显示模式、传感器、音频端点和未确认条件。此 JSON 只供离线工具使用，未接入 UniXNU 构建。
- [CPU 设备树片段](results/opd2401-cpu.dtsi)根据本机 8 个 CPU 的型号和节点顺序生成。需要带对应 CPU 标签的基础树。本机环境没有找到 dtc，只做了结构和生成一致性检查。未覆盖启动、供电、中断和保留内存配置。
- [显示时序](results/board/timings.csv)、[显示指令组](results/board/programs.csv)和[功放映射](results/board/audio.csv)可用 Excel 打开。
- [测试日志](results/tests.txt)记录 18 项离线自动测试。[源码定位表](sources.csv)列出固定版本与文件标识。

## 两个 macOS 项目与本机的关系

| 参考项目 | 适配范围 | OPD2401 情况 |
|---|---|---|
| [breezeczz/UniXNU-caihong](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/README.md#L99-L102)，61f63c4 | 维护者实测 OPD2404 的 16 GiB 版本。[板级配置](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/board.toml#L5-L12)指定 opd2404 | 本机 RAM 规格接近，机型、代号和项目号不同 |
| [xin1104/oneplus-pad-pro-macos](https://github.com/xin1104/oneplus-pad-pro-macos/blob/82db2fbf6e2a7c4197e783d547521de8cbdf7e15/board.toml#L209-L226)，82db2fb | 支持型号列出 OPD2404、OPD2403。项目号列表包含 23926 | 项目号匹配，型号仍未被支持 |

两个项目中的 [8 GiB 连续内存模板](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/dts/opd2404.dts#L17-L22) 和 [6 GiB 动态配置起始模板](https://github.com/xin1104/oneplus-pad-pro-macos/blob/82db2fbf6e2a7c4197e783d547521de8cbdf7e15/dts/opd2404.dts#L17-L22)都不能从整机 16 GB 直接推导。后者源码注释说明实际装配时会调整。未将任何模板内存范围写入 OPD2401 片段。

## 已得到的实际结果

**1. CPU**　[本机读取](inputs/cpu.txt)得到 CPU 0、1 为 0xd80，CPU 2–6 为 0xd81，CPU 7 为 0xd82。根据 [Linux ARM64 型号表](https://github.com/torvalds/linux/blob/master/arch/arm64/include/asm/cputype.h#L85-L96)，分别是 Cortex-A520、A720、X4。顺序与 [UniXNU 的一加设备树](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/dts/opd2404.dts#L24-L33)相符。CPU 节点名另与 [OPPO 公布的设备树](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/kernel_platform/qcom/proprietary/devicetree/qcom/pineapple.dtsi#L57-L203)核对。片段中的 E/P 分组沿用一加参考值，XNU 调度与多核启动尚未测试。

**2. 显示**　程序把 [OPPO CSOT NT36532 候选面板](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/vendor/qcom/proprietary/display-devicetree/oplus/panel/dsi-panel-caihong-csot-nt36532-2120-3000-dual-dsc-144Hz-vid.dtsi)与 [UniXNU 一加面板数据](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/package/PadDpuPanelData.h#L47-L188)对照。七档刷新率的行、场同步宽度及前后沿共 42 个时序值相同。13 组指令合计 153 个包，包括开屏 125、关屏 2、七档切换 14 和四组内容自适应背光 12。按 [上游生成器](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/scripts/prepare_pad_dpu.py#L29-L46)保留的类型、等待时间、有效载荷、顺序及组传输模式对照，全部相同。原始 DSI 包头中的 last、VC、flags 仅作格式校验。以上是源码比对，未向屏幕发送任何指令。真机已报告 3000 × 2120、双分幅和七档刷新率，LCD 的实际料号与开屏效果仍未确认。

**3. 触控和笔**　将 Android 的 X 0–21199、Y 0–29999 按 [一加触控驱动](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/package/PadTouchHid.cpp#L258-L276)映射成横屏坐标 (Y, 21199 − X)。逐轴检查 51,200 个取值的可逆性，并覆盖四角、十点、重复触点、越界和[手写笔](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/package/PadPanelPen.inc#L79-L92)压力与倾角。未遍历所有二维组合，也未采集个人触摸轨迹或验证真实输入延迟。

**4. 音频**　[OPPO 音频配置](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/vendor/qcom/proprietary/audio-devicetree/oplus/caihong-23926-audio-pineapple-overlay.dtsi#L77-L185)与[控制器定义](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/kernel_platform/qcom/proprietary/devicetree/qcom/pineapple-qupv3.dtsi#L1104-L1165)说明 Android 总线编号与设备树标签会不同。根据[一加控制器表](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/package/PadAudio.cpp#L97)和[功放通道表](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/package/PadAw882xx.c#L4-L15)，用物理控制器加 I²C 地址匹配，六条记录对应如下。

| Android 总线 | 控制器 | DTS 标签 | 一加驱动索引 | 0x34、0x35、0x37 对应声道 |
|---|---|---|---|---|
| 4 | 0x99c000 | qupv3_hub_i2c7 | 1 | 1、3、5 |
| 7 | 0x990000 | qupv3_hub_i2c4 | 0 | 0、2、6 |

本机只读到 AW882xx 系列驱动。没有验证具体功放芯片 ID、物理左右声道和扬声器校准。没有驱动扬声器或写入功放参数。

**5. 内存与存储**　新检查可列出 [56 个保留内存子目录](inputs/memory_status.txt)，但当前权限下，主内存和这 56 个目录均未取得可读的 reg 值。部分区域可能使用动态分配。目录名、MemTotal 或目录数量都不能替代完整的地址与长度。UFS 仍缺逻辑扇区大小、分区起止位置等数据。只读探测结果见 [availability.txt](inputs/availability.txt)，unavailable 可能代表节点不存在或当前不可读取。

## 如何复现

在本目录用 Python 3.12 运行，下列命令不访问 USB、不联网，不需要管理员权限。

```powershell
python.exe -B -X utf8 opd2401.py
python.exe -B -X utf8 -m unittest -v
python.exe -B -X utf8 cpu_profile.py
```

输入为同一台平板的 [Android 只读记录](inputs/android.txt)、CPU 读数及本次从固定版本提取的 [源码字段](inputs/source_facts.json) 和 [CPU 对照表](inputs/cpu_reference.json)。测试重算提取后的数据，不会重新下载源码。需要新的结果目录时，可给第一个命令另加 `--output results/recheck_01`，仅支持新目录。单独指定 `--snapshot` 只会更新硬件比对输入，CPU 生成器仍使用原有这组配套记录。

## 仍缺的证据

1. [OPD2401 讨论](https://github.com/breezeczz/UniXNU-caihong/issues/4)中尚未确认可用的厂商支持启动入口。本次 ADB 授权只用于读取 Android 信息，未再次重启，也没有核实 Bootloader 的解锁许可值。
2. 需要 OPD2401 对应版本的实际内存分布、保留区域与 UFS 几何信息，才能验证具体的板级定义。若取得合法公开的对应版本设备树或厂商开发资料，应与本机记录再对照。
3. 尚未编译整套 UniXNU，未进行点屏、触控、GPU、存储、睡眠或音频的 macOS 真机测试。所有通过项仅描述电脑端结果。该平板不在 [Apple 官方 macOS 27 兼容机型](https://support.apple.com/en-ca/127255)内。
