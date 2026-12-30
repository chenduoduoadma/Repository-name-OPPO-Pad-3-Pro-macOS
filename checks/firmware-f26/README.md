# OPD2401 F.26 原厂 OTA 设备树离线核对（2026-12-30）

## 1. 固件来源与验证
- 实机：OPD2401 / OP5D76L1 / 项目号 23926；国行 16GB+512GB；ColorOS OPD2401_16.0.5.1201(CN01C20P01)；OTA OPD2401_11.F.26_2260_202608061906；内核 6.1.141；安全补丁 2026-08-01。
- 对应的 [FindMyROM 固件条目](https://findmyrom.com/devices/oppo-op5d76l1/firmware/CN/OPD2401_16.0.5.1201_CN01_-b6a29aadd755?variant=OPD2401)，日期 2026-08-06，文件 5dceb7378e364b8280ab36ea9f8e7506.zip，目录记录 7.30 GiB、MD5 902d0447cd7e8eba5e64c7a5bff5e669；[第二索引](https://romprovider.com/firmware/oppo/OPD2401/) 的 MD5 相同。索引显示官方 OTA 来源，不等同于独立验证原厂签名。
- [在线分区检查](https://findmyrom.com/extractor/package/fw_FoscsI7zRkGf) 读取包元数据，显示设备 OP5D76L1、补丁 2026-08-01、内部版本 U.3a3d38b-151c1e6-155d236、47 个镜像（41 个可单独提取）。整包没有下载，故整包 MD5 **未实际计算**。
- 实际下载两份未执行的二进制，用 SHA-256 与提取器公布完整哈希逐字核对：
  - vendor_boot.img：201326592 字节 (192 MiB)，498b039c200514cb3a6fafa6964a1648197b1220c875b827da6ae2932ccb4f92。
  - dtbo.img：25165824 字节 (24 MiB)，3b98e45fc731cb74abf76b52ba0f720812c9723ca84366c47f83c86da92226a4。
- 两份均相符。未取得实机分区哈希、未独立验证 AVB 签名，不能声称已证明与实机两个分区逐字节一致。
- F.88 回退包与本次 F.26 OTA 区分。另一台实机报告 F.88 回退后安装版本为 F.26，不能据此假设两个 ZIP 完全相同。

## 2. 二进制结构
vendor_boot 具有 VNDRBOOT 标识、v4 头、4096 字节页、4017487 字节 DTB 数据区；按页对齐定位 DTB 区，识别 8 枚连续合法 FDT。dtbo 具有 d7b7ab1e 标识和版本 0 分区头，8 项有效表项，逐项读取 FDT。完整清单见 image_inventory.json。
其中 4 枚 DTBO（表项索引从 0 起：3、4、5、6）明确列出项目号 23926（0x5d76）及 23927（0x5d77）。根据 qcom,msm-id 的二元组，4 枚 Pineapple/PineappleP 基础 DTB（索引 2、3、4、5）与上述覆盖层构成 8 个候选匹配组合。其他基础 DTB/覆盖层不作为本机候选。尚未取得实机精确 SoC/硬件修订 ID，故保留全部 8 个候选。

## 3. 静态保留内存核对
以 FDT 的 __symbols__ 和 __fixups__ 解出覆盖层 fragment 的目标节点；仅投影 memory、reserved-memory 和 UFS 的静态属性，并不生成可启动 DTB，不解析所有 phandle 或动态启动修改。
- 8 个候选组合的所选保留节点及属性完全相同，且每一组合 56/56 节点名称与之前真机只读快照一致。
- 先前公开设备树记录的 reg、size、status、alignment、alloc-ranges 均与本次二进制静态投影一致。额外附属属性如 hwlocks、label、ramoops 的 console-size 等先前未记录。
- 41 个 reg 项中有 36 个启用、非零的固定区候选（并集 412590080 字节；约393.48 MiB），另有 3 个禁用、2 个零长度占位；15 个动态申请项共 451153920 字节（约430.26 MiB）。这些不是实际运行时保留内存总量。
- 参考一加的 13 段 PadRam 地址，36 个固定区按 16 KiB 页边界外扩后无交集。不能证明它们对 OPD2401 可用，因为动态分配、引导程序修正与实际物理 RAM 仍未知。
- **所有 8 枚基础 DTB 的 /memory/reg 均为 0 起始、0 长度占位。8 个板级候选投影同样为零。** 因此本次确实取得固件证据但仍未能恢复实机可分配物理 RAM 地址表；需要厂商可验证的运行时设备树/内存报告。
- UFS 候选配置：ufsphy_mem@1d80000，ufshc@1d84000，mcq_sqd@1da5000，mcq_vs@1da4000；所有 8 个组合一致；既不是 GPT，也不是实机 UFS 扇区大小或真实分区首尾地址。

## 4. 与上次的差别
先前只对照公开的 6.1.118 内核设备树源码和 Android 可读节点；现在取得与实机显示版本匹配的 OTA 提取镜像，证实 23926/23927 共享板级候选、静态保留区参数与之前对照一致。这是更直接的固件层证据，不是 macOS 真机验证。
BL 仍锁定，Bootloader Fastboot 未建立。没有连接或改动平板、没有重启、刷写、解锁、修改 GPT、安装或运行任何镜像。不能据此将一加镜像直接刷入 OPD2401。

## 5. 复查
不附带厂商二进制、签名链接或原始账号设备唯一标识。取得同两份镜像后，在本目录运行：
```sh
python inspect_fdt.py <vendor_boot.img> <dtbo.img>
python compare_reserved.py <vendor_boot.img> <dtbo.img>
```
- image_inventory.json：16 枚 FDT 清单、字段及哈希。
- candidate_summary.json：8 个候选对照结果。
- reserved_candidates.csv：8×56 项所选静态属性。
- source_regions.json、reference_banks.json、live_device.txt：来自[已有公开研究仓库](https://github.com/chenduoduoadma/Repository-name-OPPO-Pad-3-Pro-macOS)，用于复查。
- 格式参考：[AOSP vendor_boot](https://source.android.com/docs/core/architecture/partitions/vendor-boot-partitions)、[AOSP DTBO](https://source.android.com/docs/core/architecture/dto/partitions)、[Devicetree 规范](https://devicetree-specification.readthedocs.io/en/stable/flattened-format.html)。
