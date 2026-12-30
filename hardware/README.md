# OPPO Pad 3 Pro 国行 16 GB 版与一加平板 Pro 硬件对照

**OPD2401 · OP5D76L1 · 23926 · 16 GB + 512 GB（用户提供的容量规格）**
2026-12-30 13:02–13:04（北京时间）　｜　ColorOS 16.0.5　｜　Android 16　｜　B 槽　｜　v01

## 结论

可以把一加平板 Pro 的触控、显示、音频和传感器配置作为 OPD2401 的移植参考。两家公开源树中本次选取的 **15 对文件内容相同**。将本机 Android 报告的字段与公开配置逐项对照，**12 项相符**。这些核对只涉及硬件识别和配置，不能据此判定一加的系统镜像能在本机安全启动。

本次三轮采集前后均为 `locked`、`green`、`sys.boot_completed=1` 和 `mtp,adb`。使用现有 USB ADB 授权，未重启、提权、刷写、解锁、切槽或修改系统设置。未测试 Windows、macOS、UEFI 或其他系统驱动。

## 真机与公开资料

| 部件 | 这台 OPD2401 的读数 | 与一加平板 Pro 对照及证据限制 |
|---|---|---|
| 平台 | SM8650、pineapple、Adreno750v2。MemTotal 为 15,894,432 kB | [一加基线](https://github.com/ABC9118/caihong-UEFI/blob/018b40761be07e3134665846d07f5013208d89ac/docs/hardware-baseline.md#L8-L21)记录 15,894,320 kB。相差 112 KiB，无法推出两机可用物理地址相同 |
| 显示 | Android 为 2120 × 3000，硬件合成器为 3000 × 2120，左右各 1500。报告 30、48、50、60、90、120、144 Hz 七档 | 与 [CSOT NT36532 配置](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/vendor/qcom/proprietary/display-devicetree/oplus/panel/dsi-panel-caihong-csot-nt36532-2120-3000-dual-dsc-144Hz-vid.dtsi#L227-L260)相符。[显示配置](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/vendor/qcom/proprietary/display-devicetree/oplus/caihong-23926-display-pineapple-overlay.dtsi#L1-L13)列出多个候选面板。未读到本机 LCD 厂商标识，不能仅凭触控型号确认面板料号 |
| 触控 | `spi@a90000/nt36532@0`，`spi0.0` 绑定 `novatek,nf_nt36532`，10 个触点槽位 | [一加实机路径](https://github.com/ABC9118/caihong-UEFI/blob/018b40761be07e3134665846d07f5013208d89ac/docs/stage3-caihong-device-facts.md#L19-L26)与本机一致。[两机共用的触控源码](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/kernel_platform/qcom/proprietary/devicetree/oplus/tp/caihong-oplus-tp-23926.dtsi#L16-L60)列出 SPI 上限 12 MHz、IRQ 162、复位 161 和片选 51。以上电气参数尚未从本机运行配置逐项读回 |
| 手写笔 | `touchpanel_pen` 报告 X 0–21199、Y 0–29999、压力 0–16383、倾角 −60 至 +60 | 与源码输入范围相符。系统注册了笔设备，本次没有实笔书写或压感线性测试 |
| 音频 | `wcd939x_codec`、两个 WCD939x SoundWire 从设备，声卡名 `pineapple-mtp-snd-card` | 对应一加的 WCD939x 系列。OPPO 的 `13-000e` 节点名为 `wcd939x_i2c@e`，实际绑定 `wcd-usbss-i2c-driver`。仅凭此处不能指定为 WCD9395 |
| 功放 | AW882xx 驱动绑定 6 个设备，I²C-4 与 I²C-7 各有 0x34、0x35、0x37 | [音频设备树](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/vendor/qcom/proprietary/audio-devicetree/oplus/caihong-23926-audio-pineapple-overlay.dtsi#L94-L195)中的总线和地址完全对应。未验证具体子型号、喇叭位置、校准或实际外放 |
| 存储 | `ufshc@1d84000`、`ufsphy_mem@1d80000`，sda 至 sdf 分别对应 LUN 0–5。super → sda13，userdata → sda14 | [一加存储记录](https://github.com/ABC9118/caihong-UEFI/blob/018b40761be07e3134665846d07f5013208d89ac/docs/stage3-caihong-device-facts.md#L5-L14)有相同的两处分区别名，但它还记录了 sda15 和 sda17。本机 sda 仅见 1–14。**不能照搬分区表**。未读出 UFS 厂商、料号、扇区大小及分区起止位置 |
| 传感器 | icm4x607 加速度计和陀螺仪、mmc56x3x 磁力计、tcs3701 环境光、bu52053nvx 霍尔开关 | 四组名称与 [UniXNU 一加传感器驱动](https://github.com/breezeczz/UniXNU-caihong/blob/61f63c4f2547f3c8ce738542640aa856c62b3d65/package/PadSensors.cpp#L7-L12)相同。未测试坐标方向、采样精度、校准或唤醒 |
| USB 与无线 | USB `a600000.dwc3`，Wi-Fi `cnss-kiwi`、PCI 0000:01:00.0，蓝牙 `bt_kiwi` | 对应一加的控制器及平台名称。PCI 型号、无线固件和 Bootloader USB 行为未确认 |
| 内存 | 三轮各读取两次，均见 126 个目录。编号 16–26、28–31、272–278、280–383 | [另一台 8 GB 的记录](https://github.com/s45698331-cmd/oppo-pad-3-pro-opd2401-notes)在 ColorOS 17 可见 memory279，本机 16.0.5 不可见。系统版本与容量同时不同，无法判断原因。[目录不能直接表示完整可用内存](https://docs.kernel.org/admin-guide/mm/memory-hotplug.html) |

## 显示地址核对

本机 sysfs 名称含 `ae95000`、`ae97000`，对应的 `of_node` 链接却指向 `ae95500`、`ae97500`。查阅 [两套 PHY 的寄存器定义](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/blob/99e3447041a14fdbf7573aeeeefb431838298e31/vendor/qcom/proprietary/display-devicetree/display/pineapple-sde-common.dtsi#L387-L432) 后可见，前一对是 DSI PHY 基址，后一对是 PLL 基址并出现在设备树节点名里，二者同时存在。这一处与一加文档可对应。尚未通过本机读取完整设备树或验证全部寄存器。

## 离线核对明细

下表按本机采集值和参考配置逐项比较。档位按最接近的整数 Hz 显示，输入范围按最大值减最小值再加 1 换算。计数没有赋予各部件权重，不能当作系统兼容率。

| 字段 | 实机值 | 参考值 | 记录段落及源码编号 |
|---|---|---|---|
| 项目号纳入板级、显示、音频配置 | 是、是、是 | 是、是、是 | A · S01/14/15 |
| 刷新率档位 Hz | 30、48、50、60、90、120、144 | 30、48、50、60、90、120、144 | C · S07 |
| 左右分幅及 HWC 高度 | 1500、1500、2120 | 1500、1500、2120 | C · S07 |
| DSI PHY 设备树节点名 | ae95500、ae97500 | ae95500、ae97500 | D · S09 |
| 触控驱动名 | novatek,nf_nt36532 | novatek,nf_nt36532 | E · S10 |
| 触控槽位数 | 10 | 10 | F · S10 |
| 触控坐标范围点数 | 21200、30000 | 21200、30000 | F · S10 |
| 手写笔坐标范围点数 | 21200、30000 | 21200、30000 | F · S10 |
| 手写笔压力码值个数 | 16384 | 16384 | F · S10 |
| 功放 I²C 总线与地址（十六进制） | 4-34、4-35、4-37、7-34、7-35、7-37 | 4-34、4-35、4-37、7-34、7-35、7-37 | G · S04 |
| UFS 控制器和物理层 | ufshc@1d84000、ufsphy_mem@1d80000 | ufshc@1d84000、ufsphy_mem@1d80000 | H · S08 |
| 传感器型号名 | bu52053nvx、icm4x607、mmc56x3x、tcs3701 | bu52053nvx、icm4x607、mmc56x3x、tcs3701 | J · PadSensors.cpp |

## 如何复查

- [第三轮采集记录](../checks/board/inputs/android.txt)的 A–L 段包含复核字段。J 段列出霍尔传感器名称，K 段记录访问限制。三轮采集在同一次 Android 开机期间完成，公开版保留字段最全的第三轮。此前 Dot 的三次重启测试另见[单独记录](../docs/2026-12-30-dot.md)。
- [15 组文件对照表](源码对照_15组.csv) 给出两侧 Git blob 标识及固定链接。OPPO 版本为 [99e3447041](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650/tree/99e3447041a14fdbf7573aeeeefb431838298e31)，一加版本为 [0a4a245d27](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8650/tree/0a4a245d2786bf25a9683cfc3839d6ee5b8562e4)。逐对检查了返回的文件正文和 Git blob 标识。未证明公开源树与本机 OTA 的编译产物完全相同。
- [只读采集脚本](probe_opd2401.py) 使用 Python 标准库。重复运行将按时间在电脑生成新记录。脚本检查目标型号，不调用 fastboot。硬件编号及系统输出格式可能随版本和外接设备变化。

## 启动条件和下一步

本机 OTA 为 `OPD2401_11.F.26_2260_202608061906`。上次启动原因仍为 `bootloader`，本轮没有发出重启请求。按 [Android 启动原因说明](https://source.android.com/docs/core/architecture/bootloader/boot-reason?hl=zh-cn)，该字段不能证明已经建立 Fastboot 通信。前面三次重启的过程以[已发布的测试记录](https://github.com/breezeczz/UniXNU-caihong/issues/4#issuecomment-8210226493)为准。

现有证据最适合交给项目维护者复核触控、功放和传感器配置。启动方面仍待有确切型号与版本的厂商支持证据。若后续具备受支持的测试条件，还需核实运行时内存保留区、屏幕初始化和存储布局。本次没有生成可刷镜像。
