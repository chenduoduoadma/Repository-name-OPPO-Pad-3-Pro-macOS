# OPD2401 Fastbootd 与 Bootloader Fastboot 对照（2026-12-31）

国行 OPPO Pad 3 Pro，16 GB + 512 GB，设备代号 OP5D76L1，项目号 23926，SM8650。本次记录是在此前 [ColorOS 16 F.26 的对照](2026-12-30-dot.md)之后完成，未执行 BL 解锁或刷写分区。

## 1. 当前系统与 USB 识别

2026-12-31 北京时间 09:25–09:32，持有者进入 Fastbootd。在 Windows 上首次枚举时，USB 设备名称为 ossi，VID/PID 为 18D1:4EE0，但 fastboot devices 为空。处理 Windows 端驱动后，Fastboot 命令能够正常通信。具体安装的驱动包身份未独立验证。

| 只读查询 | 返回值 |
| --- | --- |
| fastboot getvar is-userspace | yes |
| fastboot getvar unlocked | no |
| fastboot getvar current-slot | a |
| fastboot getvar product | ossi |

依据 [Android 官方文档](https://source.android.com/docs/core/architecture/bootloader/fastbootd)，is-userspace=yes 证明处于用户态 Fastbootd，而不是 Bootloader Fastboot。此时 BL 仍锁定；能够通信不表示具备刷写或解锁权限。

## 2. 从 Fastbootd 重启到 Bootloader 的对照测试

持有者同意后，仅执行一次 fastboot reboot bootloader。命令返回 OKAY；随后约 50 秒内做了 176 次 Fastboot 枚举，未检测到可用的 Bootloader Fastboot 设备。结束时 ADB 恢复，Windows 检测到 Android USB 接口 VID 22D9 / PID 2765。返回系统后读取：

| 属性 | 返回值 |
| --- | --- |
| ro.product.model | OPD2401 |
| ro.build.display.id | OPD2401_17.0.0.101(CN01) |
| ro.build.version.security_patch | 2026-11-01 |
| ro.boot.slot_suffix | _a |
| ro.boot.flash.locked | 1 |
| ro.boot.verifiedbootstate | green |
| ro.boot.bootreason | reboot,fastboot |
| sys.boot_completed | 1 |

此前记录为 ColorOS 16 F.26、B 槽；本次测试前系统已处于 ColorOS 17、A 槽，并非本次查询或重启测试导致的升级。Fastbootd 在同一台 Windows 主机上已可通信，但传统 Bootloader Fastboot 仍未建立。不能仅凭本次结果判断固件中具体哪一项限制导致该现象，也不能证明该机型永久无法解锁。未取得解锁许可值。

## 3. 原厂降级包核对

持有者曾尝试本地安装 ColorOS 15 降级包，界面仅显示安装失败。只读检查 ZIP 的内部元数据如下：

- 目标：OPD2401_15.0.0.1303(CN01)，C.23，项目号 23926，pre-device=OP5D76L1。
- 包内声明 ota-downgrade=yes、wipe=1；目标安全补丁为 2025-09-01。
- 用户报告下载地址属于 downgradefs.coloros.com；[社区归档](https://github.com/daxiaamu/OPLUS_Downgrade_Achive/blob/main/docs/OS16-to-OS15.md)将该目标列为 16→15 降级包。
- 未独立验证包签名、完整哈希或适用源版本；普通 ADB 权限无法读取受限的 update_engine 详细错误日志。因此不能确定失败原因，尤其不能据此断言触发硬件防回滚。

北京时间 09:54，官方 ColorOS 助手 1.4.42 在识别本机 OPPO Pad 3 Pro、ColorOS V17.0 后，展示了 ColorOS 16.0.0 降级选项，下载大小 8.43 G。实际下载文件持续增长，09:55 时仍在下载。**截至这份记录生成时，未确认安装成功、目标完整版本或降级后 BL 状态。** 不应把助手显示可下载等同于已成功回退。

## 4. 当前结论

- 已新增真机 Fastbootd 通信证据（is-userspace=yes），但 BL 仍锁定（unlocked=no）。
- ColorOS 17 下从 Fastbootd 请求进入 Bootloader Fastboot，仍自动返回 Android。
- 下一步：原厂降级完成后再读取真实版本、槽位、锁状态及 USB 枚举，独立比较 16/17；任何写入或解锁都需先备份并确认适配条件。
- 未尝试第三方工程 ABL、9008 写入、解锁、分区修改或移植版 UEFI/XNU/macOS 启动；仓库仍无可刷镜像。

不公开设备序列号、完整系统日志、账号信息或厂商固件。研究记录由持有者与 Dot 协作整理。
