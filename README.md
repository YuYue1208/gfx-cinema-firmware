# GFX Cinema Firmware (`v9.0.0`) — Fujifilm GFX100 (5.12) & GFX100S (2.13)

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
| **Fujifilm GFX100** | `5.12` (`GXUP0003.DAT`) | [`gfx100/`](gfx100/README.md) | [`GFX100-5.12-v9.0.0-*`](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v9.0.0) | Topaz XP4 双键触发（后拨轮向内 + `AF-ON` / `Fn1`） |
| **Fujifilm GFX100S** | `2.13` (`GXUP0004.DAT`) | [`gfx100s/`](gfx100s/README.md) | [`GFX100S-2.13-v9.0.0-*`](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v9.0.0) | 按住 **后拨轮向内 + `AF-ON`** 开机，出现画面后松开 |

---

## v9.0.0 核心特性总览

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
4. **独立 F-Log2C（BT.2020 / Base ISO 1600）与画质管线优化**
   - 独立 F-Log2C 档位（GFX100S 完整适配物理 `C1..C6` 转盘映射与 7 处 `FLOG8B`），Movie 专属权限防切档死机，Base ISO 1600，ISO 自适应 2D 降噪与锐度曲线，180° 快门优先，以及 NOR 双级防砖清洗（回原厂开机零崩溃）。
5. **电影机实时监看 OSD**
   - 瞬时 12px 全包围红色录制框（轮询实时 `boMovieRecFlag`）、7.5Hz 实时亮度波形图、黑白细框 `[F-Log2C]` 标识与原厂对齐 HUD 图标。
   - 如需极简零 OSD 排障或高码率需求，各机型均提供 `noosd-v60`、`og-only-v60`、`v90-720m`（720Mbps ALL-I / 360Mbps LongGOP）、`full-ra-v60`（叠装 REALA ACE / FORTE CHROME / 36 窗眼控）共 5 档组合。

---

## 快速上手

### 方式 A：直接下载预编译 SD 包（推荐）

前往 [**Releases `v9.0.0`**](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v9.0.0)，按机身型号下载对应 ZIP（新手首选带 `-DEFAULT` 后缀的 V60 安全默认版）：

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

- **静态与单元测试**：双目录全部模块通过原字节核验、零越界写、零低端内存侵入、跨机型防砖拦截、与 `RA/FC/EYE` 零字节重叠测试。
- **ARM Unicorn 冷启动解包与关键 Hook 验证**：GFX100 5.12 与 GFX100S 2.13 全部 10 份预编译 SD 包通过完整 ARM Cortex-A7 `FFBOOT.BIN` 冷启动还原一致性校验（字节级完全匹配）。
- **GFX100S 2.13 硬件模拟器实机全链路验收（6/6 门禁全绿）**：7.19s 稳定冷启动、Mode 4 & Mode 5 真 `3840×2880` 10-bit BT.2020 HEVC 录制、Mode 5 24/24 满幅 PDAF、Thumb 缩略图解码零报错、Live 25fps 全彩流畅回放（`+126` 帧 0 错误）、原厂 4K 16:9 零退化，以及原厂 NVRAM 冷启动恢复（6.64s 零崩溃）。

---

## 开源许可与致谢

本项目以 **GNU General Public License v2.0** 发布，详情见 [LICENSE](LICENSE) 与 [UPSTREAM.md](UPSTREAM.md)。
