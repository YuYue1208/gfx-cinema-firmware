# Fujifilm GFX100 (`5.12`) — Cinema Open Gate & LSRAW Firmware (`v14.5.0`)

> [!CAUTION]
> 本目录**仅适用于 Fujifilm GFX100（目标固件版本 `5.12`，源固件 `GXUP0003.DAT`，兼容机身 5.00 / 5.12 NOR）**。
> **严禁**将本目录产物用于 GFX100S 或其他机型！构建脚本会在提取阶段自动执行 `DAT SHA-256` + 机型标识 + 模块原字节三重防砖硬锁。

---

## 一、`v14.5.0` 推荐档位一览

所有 `v14.5.0` 档位均内置 **电影设置第 1 页实时 `视频码率增强 (BITRATE PRO)`**（默认 `480M/300M/200M V60`，随时可免重刷切至 `600M` / `720M V90` 或回落 `原厂 400M`）、10 项全执行链路深度排障修复与 4 组零冷启侵入菜单/回放提速，并严格通过 **Zero-Seg4 零干扰冷启动门禁** 与 **Stage 0..8H 脏 DRAM 冷启动验证**：

| Profile 名称 | Release 预编译包（[Releases `v14.5.0`](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v14.5.0)） | `FFINIT.BIN` | `FFBOOT.BIN` | 推荐场景与包含能力 |
| --- | --- | :---: | :---: | --- |
| **`gfx100-v14-apex-full-ra-v60`** *(推荐主刷满配)* | `GFX100-5.12-v14.5.0-apex-full-ra-v60-RECOMMENDED.zip` | `41,096 B` | `36,220,928 B` | **`v14.5.0` 全家桶旗舰版**：在全部 `v14.5.0` 电影机/12-bit LSRAW 双卡 RAID-0/双语原生 UI/触屏波形图/无分裂硬件反挤压/四层超级对焦+INT8 主体 CNN/F-Log2C 降噪/10 项排障与菜单回放提速之上，**完整叠装 `REALA ACE` + `FORTE CHROME`（覆盖静态、全部 5 张电影胶片表与 Q 菜单）** |
| **`gfx100-v14-apex-v60`** *(默认纯净主力)* | `GFX100-5.12-v14.5.0-apex-v60-DEFAULT.zip` | `41,096 B` | `35,987,456 B` | 全部 `v14.5.0` 电影机、Open Gate 24–60P、12-bit RAW、F-Log2C 降噪、原生双语菜单、3D LUT/伪色、音频 DSP、四层对焦融合、AI CNN 与全链路提速（不含 `RA/FC`） |
| `gfx100-v14-apex-v90` | `GFX100-5.12-v14.5.0-apex-v90.zip` | `41,096 B` | `35,987,456 B` | 与 `gfx100-v14-apex-v60` 同构（默认 `BITRATE PRO` 支持一键在机内切至 `600M/720M V90`，保留历史命名便于兼容） |

> **历史兼容档位**：`configs/profiles.json` 同时完整保留 `stock`（纯原厂 SD 快启测试）、`gfx100-ra-fc-eye`、`gfx100-v8-cinema-*` (`v9.3.0`)、`gfx100-v10-apex-*`、`gfx100-v11-lsraw-*`、`gfx100-v12-apex-*` 与 `gfx100-v13-apex-*`（已指向 `v14.5.0`）。

---

## 二、GFX100 专属安全架构与冷启动要点

1. **`FFINIT.BIN` 精确 `41,096 B`（兼容机身 5.00 & 5.12 NOR）**：
   - GFX100 默认 `--early-led` 关闭（如需 5ms 尾部绿灯可显式传入 `--early-led`），保持实机 5.00 NOR 已验证的精确 `41,096 B` `FFINIT.BIN` 布局，杜绝早期冷启动阶段与机内 NOR 产生任何时序差异。
2. **Zero-Seg4 零侵入内存地图（0 字节落入 Seg 3/4 活 BSS）**：
   - 严禁触碰原厂低端内存 `0x008B0000..0x00940000`、提示音 PCM 缓冲 `0x0174F980..0x01755000`、R0/R1（`< 0x000A0000`）、早期冷启动 R7/SPI4，以及 Seg 3/4 活 BSS（`0x00EA4D80..0x00EDDA00`、`0x00F80400..0x00FDDA00`）。
   - `v14.5.0` 模块独占纯净未占用 SDRAM 区间：
     - `0x00F00000..0x00F1FFFF`：`v13-native-ui-pro` 48 KiB 双语菜单池 + 代码 + 显式写零 `.bss`
     - `0x00F30000..0x00F38FFF`：`v13-lsraw-raid0` 硬件 LSRAW/RAID-0 代码 + 显式写零状态池
     - `0x00F40000..0x00F487FF`：`v12-cinema-pro` OSD/波形/3D LUT/反挤压/音频代码 + 显式写零 `.bss`
     - `0x00F50000..0x00F5FFFF`：`v13-ultra-formats` 18 档格式遥测/码率/DR-DCG 代码 + 显式写零 `.bss`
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
# 1) 构建推荐满配版（含 RA + FC + 全套 v14.5.0，输出到 gfx100/sd/gfx100-v14-apex-full-ra-v60/）
python scripts/build.py --dat inputs/GXUP0003.DAT --profile gfx100-v14-apex-full-ra-v60

# 2) 构建纯净默认版（输出到 gfx100/sd/gfx100-v14-apex-v60/）
python scripts/build.py --dat inputs/GXUP0003.DAT

# 3) 可选：构建纯原厂 SD 快启验证包
python scripts/build.py --dat inputs/GXUP0003.DAT --profile stock

# 4) 运行本目录全部 15 项独立防砖、Zero-Seg4、MMU 与模块不变量测试（无需 .DAT）
python -m unittest discover -s tests -v
```

---

## 五、GFX100 `v14.5.0` 验收摘要

- **独立单元测试 (`tests/`)**：`15/15 PASS`（覆盖跨机型拒绝、原字节核验、Zero-Seg4、R7→XN-R8 MMU、无 `sys-turbo`/`br-720m` 冲突、无 `0x021F4FC8` 快门 1/4 回归、全部 9 张胶片模拟表、双语字符门限及 `v14.5.0` 全 10 项修复与 4 组加速不变量）。
- **ARMv7 Unicorn 全路径验证**：Gates `0..13` 全绿（含正倒放 8/8 防雪崩、安全 `recbfIsResizeNeeded` 8/8、FHD60 7/7 零劫持、回放 OSD 零残影、HDMI OG+LV 守卫、DR Mode 5/6 隔离、AI/MF/LiveND 清零、7/7 逐位等价加速 + PDAF 曲线护栏）。
- **真机冷启动链（Stages 0..8H）**：`gfx100-v14-apex-v60` 与 `gfx100-v14-apex-full-ra-v60` 均通过 `0xA5A5A5A5` 脏 DRAM 冷启动验签、`0` mid-patch branch 与 `0x025851D8` 原厂 HCG 守卫。

---

## 六、目录结构

- `configs/gfx100-5.12.json` — GFX100 5.12 区段、SHA-256、冷启动修补与加载器地址配方
- `configs/profiles.json` — GFX100 专属功能组合清单
- `assets/modules/` — 全部 GFX100 声明式校验补丁与详细说明（见 [`assets/README.md`](assets/README.md)）
- `src/gfx_sd/` — 提取、原字节核验、DDR 加载器重定位与紧凑打包核心
- `scripts/build.py` / `scripts/package.py` — 独立构建与打包脚本
- `tests/` — 防砖门禁、Zero-Seg4/MMU 与 `v14.5.0` 全不变量单元测试
