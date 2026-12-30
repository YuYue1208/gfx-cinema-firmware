# Fujifilm GFX100 (`5.12`) — Cinema Open Gate & LSRAW Firmware (`v15.0.0 APEX LEAP`)

> [!CAUTION]
> 本目录**仅适用于 Fujifilm GFX100（目标固件版本 `5.12`，源固件 `GXUP0003.DAT`，兼容机身 5.00 / 5.12 NOR）**。
> **严禁**将本目录产物用于 GFX100S 或其他机型！构建脚本会在提取阶段自动执行 `DAT SHA-256` + 机型标识 + 模块原字节三重防砖硬锁。

---

## 一、`v15.0.0` 推荐档位一览

所有 `v15.0.0` 档位均内置 **电影设置第 1 页 22 档统一 `录制格式 MOV/RAW`（含 `3.4K OG 50P 3456×2592` 原生机内回放、`2K DCI/FHD 50P 超采` 与 2 档 Full-44mm 宽幅单 V60 RAW）、超级块直写 LSRAW 引擎（`ENC_START(0)` + `3M` 纳米代理 + 实时 ISO/快门/一代机 WB + `GX0001` 命名）、实时 `视频码率增强 (BITRATE PRO)`、后冷启 512-px `CPUKIZ` 提速与已根治的 `FORTE CHROME` 拍照死机修复（`0x012B0834=0x158C`）**，并严格通过 **Zero-Seg4**、**GFX100 RAW 虚拟机（66.3M px 0 mismatch）** 与 **Stage 0..8H 脏 DRAM 冷启动验证**：

| Profile 名称 | Release 预编译包（[Releases `v15.0.0`](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v15.0.0)） | `FFINIT.BIN` | `FFBOOT.BIN` | 推荐场景与包含能力 |
| --- | --- | :---: | :---: | --- |
| **`gfx100-v14-apex-full-ra-v60`** *(推荐主刷满配)* | `GFX100-5.12-v15.0.0-apex-full-ra-v60-RECOMMENDED.zip` | `41,096 B` | `36,220,928 B` | **`v15.0.0` 全家桶旗舰版**：完整叠装已根治静态拍照死机的 **`REALA ACE` + `FORTE CHROME`**（静态 + 5 张电影表 + Q 菜单）与全部 `v15.0.0` 22 档格式、超级块 LSRAW 双卡 RAID-0、双语原生 UI、触屏波形、零分裂硬件反挤压、四层对焦 + INT8 CNN、电影感 DR+ 与 `CPUKIZ` 提速 |
| **`gfx100-v14-apex-v60`** *(默认纯净主力)* | `GFX100-5.12-v15.0.0-apex-v60-DEFAULT.zip` | `41,096 B` | `35,987,456 B` | 全部 `v15.0.0` 电影机、3.4K OG 50P / 2K 50P、超级块 12-bit RAW、F-Log2C 降噪、原生双语菜单、3D LUT/伪色、音频 DSP、四层对焦、AI CNN 与全链路提速（不含 `RA/FC`） |
| `gfx100-v14-apex-v90` | `GFX100-5.12-v15.0.0-apex-v90.zip` | `41,096 B` | `35,987,456 B` | 与 `gfx100-v14-apex-v60` 同构（默认 `BITRATE PRO` 支持一键在机内切至 `600M/720M V90`，保留历史命名便于兼容） |

> **历史兼容档位**：`configs/profiles.json` 同时完整保留 `stock`（纯原厂 SD 快启测试）、`gfx100-ra-fc-eye`、`gfx100-v8-cinema-*` (`v9.3.0`)、`gfx100-v10-apex-*`、`gfx100-v11-lsraw-*`、`gfx100-v12-apex-*` 与 `gfx100-v13-apex-*`（已指向 `v15.0.0`）。

---

## 二、GFX100 专属安全架构与冷启动要点

1. **`FFINIT.BIN` 精确 `41,096 B`（兼容机身 5.00 & 5.12 NOR）**：
   - GFX100 默认 `--early-led` 关闭（如需 5ms 尾部绿灯可显式传入 `--early-led`），保持实机 5.00 NOR 已验证的精确 `41,096 B` `FFINIT.BIN` 布局，杜绝早期冷启动阶段与机内 NOR 产生任何时序差异。
2. **Zero-Seg4 零侵入内存地图（0 字节落入 Seg 3/4 活 BSS）**：
   - 严禁触碰原厂低端内存 `0x008B0000..0x00940000`、提示音 PCM 缓冲 `0x0174F980..0x01755000`、R0/R1（`< 0x000A0000`）、早期冷启动 R7/SPI4，以及 Seg 3/4 活 BSS（`0x00EA4D80..0x00EDDA00`、`0x00F80400..0x00FDDA00`）。
   - `v15.0.0` 模块独占纯净未占用 SDRAM 区间：
     - `0x00F00000..0x00F1FFFF`：`v13-native-ui-pro` 48 KiB 双语菜单池 + 代码 + 显式写零 `.bss`
     - `0x00F30000..0x00F38FFF`：`v13-lsraw-raid0` 硬件 LSRAW/RAID-0 代码 + 显式写零状态池
     - `0x00F40000..0x00F487FF`：`v12-cinema-pro` OSD/波形/3D LUT/反挤压/音频代码 + 显式写零 `.bss`
     - `0x00F50000..0x00F5FFFF`：`v13-ultra-formats` 22 档格式遥测/码率/DR-DCG/`CPUKIZ` 代码 + 显式写零 `.bss`
     - `0x00F60000..0x00F7FFFF`：统一 `V12SharedState`（`0x00F78000`，显式写零）与运行时 3D LUT 缓冲
     - `0x01028000..0x01055FFF`：`v12-subject-ai-cnn` 49,316 B 真实训练 INT8 CNN 权重与推理缓冲
     - `0x55000000..0x59000000`：录影期闲置 102MP 拍照池 `RECMR ch[6]`（`8 × 8 MiB = 64 MiB` LSRAW 乱序环）
3. **显式 `.bss` 写零防冷启动花屏/伪色**：全部 5 个 C 模块均在冷启动包内显式写入全零 `.bss` 与 `V12_STATE`，在 **Stage 8H `0xA5A5A5A5` 全内存投毒模拟** 下达成 `0` 字节脏残留。
4. **严格保留原厂 HCG 迟滞**：`0x025851D8` 保持原厂 `0xE0840000` 零改动，避免待机/半按快门时亮度乱跳。

---

## 三、上机安装与安全启动步骤（Stage 9 实机铁律）

1. **准备干净的 exFAT SD 卡**：
   - 在 Windows 下格式化为 **exFAT**（不要使用带脏位图的旧卡；XP4 BootROM 遇到 exFAT 损坏位图会静默 `ffinit_halt` 表现为黑屏不开机）。
   - 如在已有素材的卡上更新固件，先运行 `chkdsk D:` 确认 `0` 错误，**无需删除 `DCIM/` 等个人文件**，仅先删旧的 `FFINIT.BIN` / `FFBOOT.BIN` 再一次性拷入新版即可确保连续分配（`extents=1`）。
2. **写入根目录**：将所选档位的 **`FFINIT.BIN`** 与 **`FFBOOT.BIN`** 复制到 SD 卡根目录并执行「安全弹出硬件」。
3. **双键进入增强固件**：将 SD 卡插入卡槽，按住 **后拨轮向内 + `AF-ON`**（或 **后拨轮向内 + `Fn1`**）拨动电源开机，屏幕亮起后松开按键。
4. **随时无痕回原厂**：断电后直接正常拨动电源开关，即 100% 回到机内原厂固件；全程零刷写机内 NOR，退出自动执行 NOR 双级防砖清洗。

---

## 四、从官方原厂 `GXUP0003.DAT` 本地复现构建（仅需 Python 3 标准库）

1. 从富士官网下载 GFX100 `5.12` 官方固件 `GXUP0003.DAT`：
   - 文件大小：`110,744,016` 字节
   - SHA-256：`c24a410267ffe2d254caa58f9d54eb28945dad0eec69c630ca904a5479aa066a`
   - 放入 `gfx100/inputs/GXUP0003.DAT`
2. 在 `gfx100/` 目录执行：

```bash
# 1) 构建推荐满配版（含 RA + FC + 全套 v15.0.0，输出到 gfx100/sd/gfx100-v14-apex-full-ra-v60/）
python scripts/build.py --dat inputs/GXUP0003.DAT --profile gfx100-v14-apex-full-ra-v60

# 2) 构建纯净默认版（输出到 gfx100/sd/gfx100-v14-apex-v60/）
python scripts/build.py --dat inputs/GXUP0003.DAT

# 3) 可选：构建纯原厂 SD 快启验证包
python scripts/build.py --dat inputs/GXUP0003.DAT --profile stock

# 4) 运行本目录全部 15 项独立防砖、Zero-Seg4、MMU 与模块不变量测试（无需 .DAT）
python -m unittest discover -s tests -v
```

---

## 五、GFX100 `v15.0.0` 验收摘要

- **独立单元测试 (`tests/`)**：`15/15 PASS`（覆盖跨机型拒绝、原字节核验、Zero-Seg4、R7→XN-R8 MMU、GFX100 FC `0x012B0834=0x158C` + RA `r3=0` 永久防回归、512-px `CPUKIZ`、Playback 3456 表及全部 `v15.0.0` 不变量）。
- **GFX100 RAW + Still/FC + CPUKIZ 虚拟机 (`verify_gfx100_raw_vm.py`)**：全 4 套套件 100% PASS（Full-44mm XPAN + 4K OG RAID-0 + 无损降级 + `frw2dng v15` `5.04×` 多线程 + 66.3M+ 像素 **0 mismatch**）。
- **ARMv7 Unicorn 全路径验证**：Gates `0..15` 全绿（含 22 档统一格式、`3.4K OG 50P` / `2K DCI 50P` / `FHD 50P`、Super-Block 双卡并发 + `ENC_START(0)` + `GX0001/OX0001`、电影感 DR+ 曲线、实时 `CPUKIZ` 及 **Gate 15 非人类 AI 主体识别 `TSK_EYE` 50ms 环 + `face_get_result` 原生 AF 注入**）。
- **真机冷启动链（Stages 0..8H）**：`gfx100-v14-apex-v60`（`35,987,456 B <= D1`）与 `gfx100-v14-apex-full-ra-v60`（`36,220,928 B`）均通过 `0xA5A5A5A5` 脏 DRAM 冷启动验签、`0` mid-patch branch、`0` 冷启 BFS 命中与 `0x025851D8` 原厂 HCG 守卫。

---

## 六、目录结构

- `configs/gfx100-5.12.json` — GFX100 5.12 区段、SHA-256、冷启动修补与加载器地址配方
- `configs/profiles.json` — GFX100 专属功能组合清单
- `assets/modules/` — 全部 GFX100 声明式校验补丁与详细说明（见 [`assets/README.md`](assets/README.md)）
- `src/gfx_sd/` — 提取、原字节核验、DDR 加载器重定位与紧凑打包核心
- `scripts/build.py` / `scripts/package.py` — 独立构建与打包脚本
- `tests/` — 防砖门禁、Zero-Seg4/MMU 与 `v15.0.0` 全不变量单元测试
