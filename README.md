# GFX Cinema Firmware (`v9.2.1`) — Fujifilm GFX100 (5.12) & GFX100S (2.13)

非破坏性 SD 卡 RAM 启动（Non-destructive SD RAM Boot）中画幅电影机固件增强套件：**零刷写机内 Flash / NOR，断电或拔卡即 100% 恢复原厂固件**。

> [!CAUTION]
> **严禁跨机型混用 SD 卡文件！**
> - **`gfx100/`** 仅适用于 **Fujifilm GFX100（原厂固件 5.12 / `GXUP0003.DAT`）**
> - **`gfx100s/`** 仅适用于 **Fujifilm GFX100S（原厂固件 2.13 / `GXUP0004.DAT`）**
> - 本仓库两个机型目录**完全独立隔离**，构建脚本同时执行 `DAT SHA-256` + 机型配置 + 模块原字节三重防砖硬锁。

---

## 目录导航 / Model Directories

| 机型 | 原厂基线 | 独立目录 | 预编译包（GitHub Releases） | 开机触发组合键 |
| --- | --- | --- | --- | --- |
| **Fujifilm GFX100** | `5.12` (`GXUP0003.DAT`) | [`gfx100/`](gfx100/README.md) | [`GFX100-5.12-v9.2.1-*`](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v9.2.1) | Topaz XP4 双键触发（后拨轮向内 + `AF-ON` / `Fn1`） |
| **Fujifilm GFX100S** | `2.13` (`GXUP0004.DAT`) | [`gfx100s/`](gfx100s/README.md) | [`GFX100S-2.13-v9.2.1-*`](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v9.2.1) | 按住 **后拨轮向内 + `AF-ON`** 开机，出现画面后松开 |

---

## v9.2.1 重大修复（F-Log2C 真 -3.00 EV 全 4 谓词 HLG-AE + 原生基准 ISO 1250 + GFX100 真机实拍验收）

在 `v9.1.0` 已打通真实 LIVE F-Log2C 曲线与动态 CDAF/240 线 PDAF 的基础上，针对真机实拍反馈（F-Log2C 套用官方 0 EV LUT 高光过曝约 `+0.8~+1.0 EV`、待机与录制间偶发曝光跳变）完成了底层 AE 执行链路根因定位与双机身同步根治（`v9.2.1` 进一步修正 `IS_HLG` 调用方 `r1=[r7,#0x77]` 独立 HLG 字段判断，实现全部 4 处纯 AE 谓词零遗漏、非命中快路径零压栈）：

1. **移除旧 `SV_pulldown` 钩子，全 4 处纯 AE 谓词路由至原厂 HLG-AE（`-2.98 ~ -3.00 EV` 真低曝）**
   - 根因：旧版 `v9.1.0` 仅 Hook `SV_pulldown`（GFX100 `0x0242A86C` / GFX100S `0x0239BE34`）强行压低传感器增益，但视频连续测光环路仍停留在 F-Log1 目标（`meanAe ≈ 60`），自动拉长快门把 `+0.8~+1.0 EV` 压暗抵消，M 档测光表也反向引导过曝 `+1.0 EV`。
   - 修复：在视频 `F-Log2C (val=11)` 下将全部 4 处**纯 AE 谓词**（`FLOG_raw → 0`、`HLG_raw → 1`、`IS_FLOG(1,2,1) → 0`、`IS_HLG(1,*,1) → 1`；GFX100 `0x025290D0/0x025291A0/0x024293D8/0x02429440`，GFX100S `0x0249A788/0x0249A858/0x0239A9A0/0x0239AA08`）精准路由至原厂 HLG-AE 测光曲线（与 ISP 色彩管线 `[ISP_ctx+0x142]==1` 完全解耦）。**GFX100 真机实拍验证**：原生 `EXIF_ISO=1250`、`3840×2880` 10-bit BT.2020 HEVC、`MN_0x3803=0x10 (F-Log)`、`colr=(9,2,9)`，亮度均值 `405.8 (39.7% IRE)` 精准贴合官方 F-Log2C `18%` 中灰标准（`400 / 39.1%`），`0.0 EV` 直接还原无高光溢出。
2. **自动与手动统一原生基准 `ISO 1250`（传感器原生 1× 增益，最低底噪）**
   - 配合 HLG-AE 原生 `ISO A 1250` 测光，将 `CONSTRAIN_ISO` 手动下限（GFX100 `0x01085FD0` / GFX100S `0x01025F94`）与中英 FDL 菜单备注同步调整为官方 F-Log2 / F-Log2C 标准基准 **`ISO 1250`**（`code 21`，对应传感器原生 unity 模拟增益 `iso_hw=100`，消除原 ISO 1600 额外 `+0.20 EV` 增益底噪）。
3. **完整保留 `v9.1.0` 全部核心根治修复**
   - 真 LIVE 31-pt Gamma + 40-pt LUT 管线（`ctx[0x142]==1` + `is_flog2c_eq()` 门控）、动态 `can_use_pdaf()` + CDAF 兜底安全网（Mode 4 待机/录制原生 CDAF、Mode 5 待机 CDAF + 录制 240 线 PDAF、原厂 4K/拍照满血 PDAF）、全局 19 处 `#0x8E` + 7 处 `#0x2B` 直调 `CONSTRAIN_*` 归一化、128M Thumb DPB 机内回放与外录 4K 10-bit 4:2:2 `1.333×` Open Gate。

> [!TIP]
> **F-Log2C 监看与后期还原建议**：
> - **“预览闪一下”说明**：若机内开启了 **F-Log 辅助视图（F-Log View Assist）**，机身在切档/开录重建显示 LUT 时会出现 1–2 帧原厂灰片闪现，属原厂正常行为；如需全程所见即所得灰片监看，可关闭「F-Log 辅助视图」。`v9.2.0` 已彻底消除旧版切录时的曝光跳变。
> - **DaVinci Resolve / LUT 还原**：`v9.2.0` 录制的 F-Log2C 素材请使用 **Color Space Transform（Input: `Fujifilm F-Gamut C` / `Fujifilm F-Log2` → Output: `Rec.709` + 电影感高光滚降 / Tone Mapping）** 或富士官方 `F-Log2C_FGamutC_to_WDR_BT.709` LUT，**曝光偏移设为 `0.0 EV`** 即可准确还原（旧版 `v9.1.0` 拍摄的素材需在 CST 前先压 **`-1.0 EV`**）。

---

## v9.2.1 核心特性总览

双机型（GFX100 5.12 与 GFX100S 2.13）已实现全量特性对齐：

1. **双引擎 4433 全片门 `3840×2880` 4:3 Open Gate（11.06 MP，60×45 HEVC CTU）**
   - **Mode 4（10-bit 30p 甜点档）**：`3840×2880` 4:3 Open Gate，IMX461 10-bit 23.98 / 24 / 25 / 29.97p，低果冻、60.07 fps 流畅待机预览、零跳视角、2896→2880 抗横纹。
   - **Mode 5（12-bit 25p 电影档 + 24p 满幅相位对焦）**：IMX461 12-bit 23.98 / 24 / 25p，覆盖全部 16 处调用方与 7 处 240 线满幅 PDAF 窗口。
   - **原厂 4K 16:9 / DCI 4K / FHD / 静态拍照 100% 零干扰**，原厂对齐中英菜单备注（`FDL` 与 `RA/FC/EYE` 零冲突）。
2. **真根因 128 MiB 缩略图 DPB 机内回放修复**
   - 彻底解决 `3840×2880` 4:3 Open Gate 视频机内缩略图加载报错与无法播放的根因：将缩略图硬解器（`SMDEC1_S`）参考帧 DPB 由原厂 `2×8 MiB = 16 MiB`（不足以容纳 2 帧 `3840×2880 10-bit` 参考帧）升格为 DDR Bank 1 `2×64 MiB = 128 MiB`（与 Live VDECODE 互斥，零额外常驻内存占用），配合 Live `72 MiB internal_bufs` + `3×36 MiB bs_bufs` + `4×26 MiB` 无重叠帧缓冲与 Thumb `26 MiB` 帧缓冲 / `12 MiB` 码流缓冲 / 高速时钟，实现 25/30fps 全彩流畅机内回放。
3. **外录 4K 10-bit 4:2:2 `1.333×` 满幅 Open Gate**
   - 支持 **纯外录（`SD_NONE_HDMI_4K`）** 与 **内外双录（`SD_4K_HDMI_4K`）**，通过 XP4 硬件 4K 缩放器将 4433 全片门 `3840×2880` 满帧无黑边水平挤压为 `3840×2160` 10-bit 4:2:2 UHD HDMI 输出（兼容 Atomos Ninja V / BMD Video Assist，后期 1.333× 反挤压即还原完整 4:3）。
   - Layer 1 + Layer 2 双层防死机守卫：在 Open Gate 下自动拦截 16:9 专属 HDMI RAW / 双 Gamma / 混合 `4K_OUT=2`，同时保持原厂 4K 16:9 / DCI 4K（含 HDMI RAW）100% 不受影响。
4. **独立 F-Log2C（BT.2020 / 原生基准 ISO 1250 / 真 -3.00 EV HLG-AE）与画质管线优化**
   - 独立 F-Log2C 档位（GFX100S 完整适配物理 `C1..C6` 转盘映射与 7 处 `FLOG8B`），Movie 专属权限防切档死机，原生基准 ISO 1250（自动/手动统一，传感器 1× 增益），4 谓词 HLG-AE 精确测光与待机↔录制零跳变，ISO 自适应 2D 降噪与锐度曲线，180° 快门优先，以及 NOR 双级防砖清洗（回原厂开机零崩溃）。
5. **电影机实时监看 OSD**
   - 瞬时 12px 全包围红色录制框（轮询实时 `boMovieRecFlag`）、7.5Hz 实时亮度波形图、黑白细框 `[F-Log2C]` 标识与原厂对齐 HUD 图标。
   - 如需极简零 OSD 排障或高码率需求，各机型均提供 `noosd-v60`、`og-only-v60`、`v90-720m`（720Mbps ALL-I / 360Mbps LongGOP）、`full-ra-v60`（叠装 REALA ACE / FORTE CHROME / 36 窗眼控）共 5 档组合。

---

## 快速上手

### 方式 A：直接下载预编译 SD 包（推荐）

前往 [**Releases `v9.2.1`**](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v9.2.1)，按机身型号下载对应 ZIP（新手首选带 `-DEFAULT` 后缀的 V60 安全默认版）：

1. 准备一张在 Windows 下格式化为 **exFAT**（或 FAT32）的 UHS-II SD 卡（默认版推荐 V60+，`v90-720m` 需 V90）。
2. 将对应机型 ZIP 解压，把根目录的 **`FFINIT.BIN`** 与 **`FFBOOT.BIN`** 一起复制到 SD 卡根目录。
3. 放入卡槽，按住对应机型的 SD 启动组合键开机，屏幕亮起后松手即可进入增强固件；正常电源开机则直接进入原厂固件。

### 方式 B：从官方原厂 `.DAT` 本地从零复现构建（仅需 Python 3 标准库）

```bash
# 1) 构建 GFX100 5.12 旗舰默认版（需自行准备富士官方 GXUP0003.DAT）
cd gfx100
python scripts/build.py --dat inputs/GXUP0003.DAT --profile gfx100-v8-cinema-v60

# 2) 构建 GFX100S 2.13 旗舰默认版（需自行准备富士官方 GXUP0004.DAT）
cd gfx100s
python scripts/build.py --dat inputs/GXUP0004.DAT --profile gfx100s-v9-cinema-v60
```

运行各目录自带的独立单元测试（无需原厂 `.DAT` 即可校验全部模块不变量与防砖门禁）：

```bash
cd gfx100  && python -m unittest discover -s tests -v
cd gfx100s && python -m unittest discover -s tests -v
```

---

## 验证记录摘要

- **静态与单元测试**：双目录全部模块通过原字节核验、零越界写、零低端内存侵入、跨机型防砖拦截、与 `RA/FC/EYE` 零字节重叠，以及 v9.2.0 全部核心修复地址（4 处纯 AE 谓词、移除旧 `SV_pulldown`、LIVE 31-pt / 40-pt LUT、动态 AF + CDAF 兜底、19 处 `#0x8E` + 7 处 `#0x2B`）硬断言测试（GFX100 `11/11`、GFX100S `12/12`）。
- **ARM Unicorn 单元测试与冷启动验签**：GFX100 5.12 与 GFX100S 2.13 均通过 Unicorn LIVE 31-pt/40-pt LUT、直调 `CONSTRAIN_ISO(→ISO 1250 / code 21)`/`DR`/`FILMSIM`、7 处 `#0x2B`、动态 `can_use_pdaf()` 与全部 320 组纯 AE 谓词全矩阵验证；全部 10 份预编译 SD 包通过完整 ARM Cortex-A7 `FFBOOT.BIN` 冷启动还原一致性校验（字节级完全匹配）。
- **GFX100S 2.13 硬件模拟器实机全链路验收**：`6.04s` 稳定冷启动、F-Log2C 真硬件 ISP + HLG-AE 管线生效（相对 F-Log1 实测 `-0.883 EV`、待机/录制/停录 `durNs = 643/643/643` 零跳曝光、`drGain=[6511, 5787, 3205, 1036, 512]`、`toneSp=['0x76543211', '0x77']`、真 BT.2020 矩阵，原厂 FilmSim 与 F-Log1 零干扰）、Mode 4 & Mode 5 真 `3840×2880` 10-bit BT.2020 HEVC 录制（原生 `EXIF_ISO=1250`、`MN_0x3803=0x10`、`colr=(9,2,9)`，`below2160 mean=418.4..418.7, max=739..773` 高光无过曝）、对焦全矩阵实测通过（4K/拍照满血 PDAF、Mode 4 待机/录制原生 CDAF 驱动镜组、Mode 5 待机 CDAF + 录制 240 线 PDAF `+288`）、128M Thumb DPB 缩略图解码与 Live 回放零报错（`+126` 帧 `err=0`），以及原厂 NVRAM 冷启动恢复（`6.51s` 零崩溃）。

---

## 开源许可与致谢

本项目以 **GNU General Public License v2.0** 发布，详情见 [LICENSE](LICENSE) 与 [UPSTREAM.md](UPSTREAM.md)。
