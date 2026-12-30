# Fujifilm GFX100S (`2.13`) — Cinema Open Gate & LSRAW Firmware (`v15.0.0 APEX LEAP`)

> [!CAUTION]
> 本目录**仅适用于 Fujifilm GFX100S（目标固件版本 `2.13`，源固件 `GXUP0004.DAT`）**。
> **严禁**将本目录产物用于 GFX100 或其他机型！构建脚本会在提取阶段自动执行 `DAT SHA-256` + 机型标识 + 模块原字节三重防砖硬锁。

---

## 一、`v15.0.0` 推荐档位与启动布局一览

GFX100S 2.13 同时支持两种非破坏性 SD 启动布局（均 **0 闪存写入**，且默认内置 5ms 尾部绿灯开机反馈，可用 `--no-early-led` 关闭）：
- **`--layout packed`（通用独立版，默认）**：自包含完整 RAM 映像，不依赖机身内 NOR 版本，兼容 `RA/FC` 全家桶。
- **`--layout hyb2`（`1.11 MB` 混合 NOR 极速版）**：仅限**机身内置原厂固件已为 `2.13`** 的机器，直接从机身只读 NOR 复用未改动段、`FFBOOT.BIN` 仅 **`1,115,960 B`（~1.06 MiB）**，冷启动仅约 **4–5 秒**（零闪存写入）。

| Profile 名称 | Release 预编译包（[Releases `v15.0.0`](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v15.0.0)） | 布局 (`--layout`) | `FFINIT.BIN` | `FFBOOT.BIN` | 推荐场景与包含能力 |
| --- | --- | :---: | :---: | :---: | --- |
| **`gfx100s-v14-apex-full-ra-v60`** *(推荐满配)* | `GFX100S-2.13-v15.0.0-apex-full-ra-v60-RECOMMENDED.zip` | `packed` | `41,568 B` | `37,924,864 B` | **`v15.0.0` 全家桶旗舰版**：`REALA ACE` + `FORTE CHROME`（静态 + 5 张电影表 + Q 菜单）+ 22 档统一格式（含 **`3.4K OG 50P` 原生回放** + `2K DCI/FHD 50P` + 2 档 Full-44mm 宽幅 RAW）、超级块 LSRAW 双卡 RAID-0（`ENC_START(0)` + `3M` 纳米代理 + `GX0001`）、F-Log2C 抗噪、双语菜单、触屏波形、零分裂反挤压、四层对焦、AI CNN 与 `CPUKIZ` 提速 |
| **`gfx100s-v14-apex-v60`** *(默认纯净主力)* | `GFX100S-2.13-v15.0.0-apex-v60-DEFAULT.zip` | `packed` | `41,568 B` | `37,715,968 B` | 全部 `v15.0.0` 电影机/超级块 RAW/UI/AI/音频/电影感 DR+ 功能与全链路提速（不含 `RA/FC`），内置第 1 页实时 `BITRATE PRO`（480M/600M/720M） |
| **`gfx100s-v14-apex-v60`** *(极速混合版)* | `GFX100S-2.13-v15.0.0-apex-v60-hyb2-FASTBOOT.zip` | **`hyb2`** | `41,568 B` | **`1,115,960 B`** | 与上面功能完全一致，仅限机身内置 `2.13` NOR，约 **4–5 秒极速冷启动**（`2,618` 处编辑，0 gap / 0 Seg3-4） |
| `gfx100s-v14-apex-v90` | `GFX100S-2.13-v15.0.0-apex-v90.zip` / `...-v90-hyb2.zip` | `packed` / `hyb2` | `41,568 B` | 同上 | 同构兼容别名（可在机内实时切至 `600M/720M V90`） |

> **历史兼容档位**：`configs/profiles.json` 同时保留 `stock`、`ra`、`ra-fc`、`ra-fc-eye`、`gfx100s-v9-cinema-*` (`v9.3.0`)、`gfx100s-v10-apex-*`、`gfx100s-v11-lsraw-*`、`gfx100s-v12-apex-*` 与 `gfx100s-v13-apex-*`（已指向 `v15.0.0`）。

---

## 二、GFX100S 专属 Zero-Seg4 内存安全布局

- 严禁触碰原厂低端内存 `0x00860000..0x00990000`、R0/R1（`< 0x000A0000`）、早期冷启动 R7/SPI4，以及 Seg 3/4 活 BSS（`0x00E44D80..0x00E7D600`、`0x00F20400..0x00F7D600`）。
- `v15.0.0` 模块独占纯净 SDRAM 区间（且完整适配 `HYB2` Slot A `< 0x00F00000` 边界）：
  - `0x00EA0000..0x00EBFFFF`：`v13-native-ui-pro` 48 KiB 双语菜单池 + 代码 + 显式写零 `.bss`
  - `0x00ED0000..0x00ED8FFF`：`v13-lsraw-raid0` 硬件 LSRAW/RAID-0 代码 + 显式写零状态池
  - `0x00EE0000..0x00EE87FF`：`v12-cinema-pro` OSD/波形/3D LUT/反挤压/音频代码 + 显式写零 `.bss`
  - `0x00EF0000..0x00EFFFFF`：`v13-ultra-formats` 22 档格式遥测/码率/DR-DCG/`CPUKIZ` 代码 + 显式写零 `.bss`
  - `0x00F00000..0x00F1FFFF`：统一 `V12SharedState`（`0x00F18000`，显式写零）与运行时 3D LUT 缓冲
  - `0x00FC8000..0x00FF5FFF`：`v12-subject-ai-cnn` 49,316 B 真实训练 INT8 CNN 权重与推理缓冲
  - `0x55000000..0x59000000`：录影期闲置 102MP 拍照池 `RECMR ch[6]`（`8 × 8 MiB = 64 MiB` LSRAW 乱序环）
- 原厂 HCG 迟滞 `0x024F69A4` 保持原厂 `0xE0840000` 零改动，无亮度乱跳隐患；同时完整适配 GFX100S 物理 `C1..C6` 自定义转盘与全部 7 处 `FLOG8B` 映射。

---

## 三、上机安装与安全启动步骤

1. 在 Windows 下将 SD 卡格式化为 **exFAT**（详见 [docs/SD卡准备.md](docs/SD卡准备.md)），或先运行 `chkdsk X:` 确认无卷位图损坏。
2. 将所选档位的 **`FFINIT.BIN`** 与 **`FFBOOT.BIN`** 一次性复制至 SD 卡根目录（建议先删旧版再拷新版以保持 `extents=1` 连续分配），安全弹出硬件。
3. 将 SD 卡插入卡槽，**按住 后拨轮向内 + `AF-ON` 拨动电源开机**，看到尾部绿灯闪亮或屏幕亮起后松开按键。
4. 断电后正常拨动电源开关即 100% 回到机内原厂 `2.13` 固件（零刷写机内 NOR，退出自动执行 NOR 双级防砖清洗）。

---

## 四、Topaz XP4 硬件模拟器 `v15.0.0` 实测验收记录

- **`v15.0.0` 非人类 AI 主体识别端到端实测（`v15_ai_live_receipt.json`, `clean=True, crashes=[], JAVA_LEFT=0`）**：
  - `5.96s` 冷启动后通过实机菜单 `AF/MF -> AI SUBJECT CNN` 选中 `ANIMAL AI`（`ai_mode=2`, `subj_pro=1`, `ai_model_ok=1`, `CRC32 0x8b789122`），在无任何人类面孔的测试场景中 `lcdc1_commit` 实时发布 YYUV（`0x89998000`, `1024×576/2560`），`TSK_EYE` 独立后台推理稳定推进 **`ai_frames_run=21 → 35 (半按 S1 对焦) → 44 (进出回放恢复)`**；右上角 `AI:ANM` 状态胶囊（`932..996, 18..36`）清晰无遮挡（`badge_px=0→275`），切入回放 100% 零残影擦除（`badge_px=0`）。
- **`v15.0.0` 三档新增 50P 规格实录与机内回放全绿（`clean=True, crashes=[], err=0, JAVA_LEFT=0`）**：
  - **`3.4K OG 50P (3456×2592 @ 50.00P)`**：实录 400 帧（`499 MB`, `hvc1`, `v61Err=0`），原生机内回放 **56 帧零错**！
  - **`2K DCI 50P OS (2048×1080 @ 50.00P)`**：实录 200 帧（`160 MB`, `hvc1`, `v61Err=0`），原生机内回放 **63 帧零错**！
  - **`FHD 50P OS (1920×1080 @ 50.00P)`**：实录 150 帧（`78 MB`, `hvc1`, `v61Err=0`），原生机内回放 **66 帧零错**！
- **`v15.0.0` 全链回归与性能对照（`clean=True, crashes=[], err=0, JAVA_LEFT=0`）**：
  - 同场单轮对照（`n=1`）：`v15.0.0` 冷启动 **`6.31s`** / 开菜单 **`389.5ms`** / 关菜单 **`345.6ms`** / 进回放 **`345.8ms`**（对比 `v14.5.0` `6.40s / 421.4ms / 323.3ms / 338.1ms`）；并完整继承 `v14.4.1 → v14.5.0` 系统级提速基线（开菜单 `-19.6%`、退回放 `-30.4%`）。
  - 4 档 `3.2K 60P (3200×2400)` 独跑回放回归（`720M +244f / 600M +246f / 480M +242f / 420M +245f`，`attempts=1` 全 **`err=0`**）与挂接实机 `v15_cpukiz_stock_hook` 的 102MP 拍照连显 + 清晰度三场景矩阵（精确 `2,073,195 B`）100% 通过。

- **`v14.4.0` 历史基线压测记录（完整继承至 `v15.0.0`；注：`v15.0.0` 中 RAW 档位已顺延至 Mode 13..21 并升级为 `GXxxxx/OXxxxx` + `3M` 纳米代理）**：
  - **Phase 1（真实 UI + 5 支实录 `.MOV` + 12-bit 双卡 RAID-0 & 单 V60 RAW）**：
  - 3× 连续冷启动全部稳定（`7.08s / 7.52s / 7.09s`，默认 `SCOPES=1`、`BITRATE_PRO=1`，0 Data/Prefetch Abort）+ 10× 菜单高速压测流畅通过（`31.88s`, `dseq=1773`）。
  - 实录 5 支 10-bit HEVC 全部解码核验通过：`DSCF0004.MOV`（`3840×2160` 59.94P 515.6 Mbps `comb=0.016`）、`DSCF0005.MOV`（`3200×2400` 59.94P 513.5 Mbps `comb=0.009`，**底边 20 行零噪斑**）、`DSCF0006.MOV`（`3840×2880` 23.98P 440.5 Mbps `comb=0.029`）及 2 支同步 8M RAW 代理。
  - **从真实 60fps 待机态（`s1_h=1468`）无缝开录 12-bit RAW**：
    - Mode 15（双卡 RAID-0 `3840×2880 b=1840`）：`G50000A.FRW` + `G50000B.FRW` + `O50000.BIN`，**`38/38` 帧 0 丢帧 `err=0x00`** → `frw2dng --raid0` 解码 `crc_fail=0 hdr_fail=0`；
    - Mode 11（单 V60 40M `2304×1728 b=1880`）：`G50001.FRW` + `O50001.BIN`，**`38/38` 帧 0 丢帧 `err=0x00`** → `frw2dng` 解码 `crc_fail=0 hdr_fail=0`。
  - `BITRATE PRO` (`2→3→1`) 与正交 `DR/DCG PRO` (`dr0: 870→1305→1609→870`) 实测实时生效。
- **Phase 2（真实 `v12_cinema_pro.c` OSD / 波形拖动 / 零分裂反挤压 / 实时中文 / 原厂恢复）**：
  - `SCOPES=1` 待机零浮窗、录时 `red_border_ratio=1.0`、停录 `0.0`；`SCOPES=2` 波形图停靠 `(700,552)` 零遮挡底部 ISO 栏（`iso_bar_green_ratio=0.0`）；原厂单色 `F-Log2C` 标牌 `(860,520)`（`white_px=506, yellow_px=0`）；拖动至 `(120,140)` / 标牌 `(280,108)` 后原位置零残影（`old_rect_green=0.0, old_pill_white=0`）。
  - `LCDC1 PIC1` 硬件 Q12 变形反挤压：1.33X（`pos=0x00A80000, sz=0x01B00400, scale=0x15551000`, 线性度 `13/13 <=5px`）与 1.50X（`pos=0x00C00000, sz=0x01800400, scale=0x18001000`, 线性度 `10/11 <=1px`）对称纯黑信箱（`top=0.0, bot=0.0`），关闭按位恢复 `0x00600000 / 0x02400400 / 0x10001000`。
  - 实时切换简体中文 `FONT_GB.FDL 5→2` 并捕获 6 张中英文菜单截图，视觉子 Agent 审核全部无截断/无错字；随后切回原厂 `2.13` 固件 `5.94s` 冷恢复零崩溃。

---

## 五、从官方原厂 `GXUP0004.DAT` 本地复现构建（仅需 Python 3 标准库）

1. 从富士官网下载 GFX100S `2.13` 官方固件 `GXUP0004.DAT`：
   - 文件大小：`50,197,040` 字节
   - SHA-256：`ea997915ac5accc79699392b47909bb29506f66ec8d571e5804dd1fb0408fd12`
   - 放入 `gfx100s/inputs/GXUP0004.DAT`
2. 在 `gfx100s/` 目录执行：

```bash
# 1) 构建推荐满配版（含 RA + FC + 全套 v15.0.0，输出到 gfx100s/sd/gfx100s-v14-apex-full-ra-v60/）
python scripts/build.py --dat inputs/GXUP0004.DAT --profile gfx100s-v14-apex-full-ra-v60

# 2) 构建纯净默认版（packed 通用布局）
python scripts/build.py --dat inputs/GXUP0004.DAT

# 3) 构建 <1.1 MB 混合 NOR 极速版（仅限机身内置原厂 2.13！）
python scripts/build.py --dat inputs/GXUP0004.DAT --profile gfx100s-v14-apex-v60 --layout hyb2

# 4) 运行本目录全部 16 项独立防砖、Zero-Seg4、HYB2 与 v15.0.0 单元测试（无需 .DAT）
python -m unittest discover -s tests -v
```
