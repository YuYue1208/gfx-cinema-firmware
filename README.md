# GFX Cinema Firmware (`v9.1.0`) — Fujifilm GFX100 (5.12) & GFX100S (2.13)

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
| **Fujifilm GFX100** | `5.12` (`GXUP0003.DAT`) | [`gfx100/`](gfx100/README.md) | [`GFX100-5.12-v9.1.0-*`](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v9.1.0) | Topaz XP4 双键触发（后拨轮向内 + `AF-ON` / `Fn1`） |
| **Fujifilm GFX100S** | `2.13` (`GXUP0004.DAT`) | [`gfx100s/`](gfx100s/README.md) | [`GFX100S-2.13-v9.1.0-*`](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v9.1.0) | 按住 **后拨轮向内 + `AF-ON`** 开机，出现画面后松开 |

---

## v9.1.0 重大修复（双机型全链路审计与真机痛点根治）

在 `v9.0.0` 全量特性基础上，针对真机反馈与全执行链路逆向审计一次性根治 **5 项核心 P0 缺陷**（双机型同步修复）：

1. **真实 F-Log2C 曲线落盘（重挂实机 LIVE 31-pt Gamma + 40-pt LUT 管线）**
   - 修复原 Hook 落在工厂调试支路（`prop 0x00B5==1`）导致实录画面回落为普通 F-Log1 / 仅在切换瞬间闪现 Log 的根因。现直接挂接至 LiveView / 录制主链路（GFX100 `0x0222B71C` / `0x022248C8`；GFX100S `0x0219A508` / `0x021936B4`），严格由 `ctx[0x142]==1`（仅 F-Log 生效，FilmSim / HLG / 静态拍照零干扰）+ `is_flog2c_eq()` 门控。实机模拟器验证：`drGain=[6511, 5787, 3205, 1036, 512]`、`toneSp=['0x76543211', '0x77']`、真 BT.2020 矩阵，录片 10-bit HEVC 黑/白点呈标准 F-Log2C 压缩分布。
2. **修复 Open Gate 下自动对焦失灵（动态 `can_use_pdaf()` + CDAF 兜底安全网）**
   - 根因：原厂在无 PDAF 行模式下进入相位分支后直接冻结退出。现 Hook `can_use_pdaf()`（GFX100 `0x025E1CE4` / GFX100S `0x02554068`）并修补状态机兜底跳转（GFX100 `0x02452838` / GFX100S `0x023C3E30`）：
     - **原厂 4K / 静态拍照**：100% 维持原厂满血 PDAF；
     - **Open Gate Mode 4（10-bit 30p）**：待机与录制均自动走原生反差对焦（CDAF），彻底告别对焦冻死；
     - **Open Gate Mode 5（12-bit 24/25p）**：动态读取实时 `sensor_mode`——待机走原生 CDAF，按下录制立即切换 240 线满幅 PDAF！
3. **全局 19 处直调 `CONSTRAIN_*` `#0x8E` 归一化 + Base ISO 1600 直调锁定**
   - 在全部 19 处 R7 `CONSTRAIN_*` 函数入口前统一将 `val=11`（F-Log2C）归一化为 `0`（F-Log 基线），并在 `CONSTRAIN_ISO` 中保留独立 Base ISO 1600（`22`）下限锁定，彻底修复绕过 `UI_AUTOSET` 直接调用 `CONSTRAIN_ISO / CONSTRAIN_DR / CONSTRAIN_FILMSIM / 4K_OUT` 时的约束表越界与回弹。
4. **全局 7 处直调 `CONSTRAIN_*` `#0x2B` Open Gate 归一化**
   - 统一修补全部 7 处 R7 `CONSTRAIN_*` 读取 `buf[0x2B]`（视频尺寸槽位）的位置，将 Open Gate Mode 4/5 自动映射回 4K 基线（`0`），消除 Open Gate 模式下的隐藏菜单约束越界，与 `#0x8E` 零字节重叠。
5. **全链路反砖与零冲突复核**
   - 验证 GFX100S `is_flog2c_eq`（Main + 物理 `C1..C6` 转盘全 1,584 组合零偏差）、全部 7 处 `FLOG8B`、NOR Main/`C1..C6` 清洗器与 `RA/FC/EYE` 0 字节冲突；全 4 个非 RA 档位严格保持原厂 `FFBOOT.BIN` 零膨胀体积。

---

## v9.1.0 核心特性总览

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

前往 [**Releases `v9.1.0`**](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v9.1.0)，按机身型号下载对应 ZIP（新手首选带 `-DEFAULT` 后缀的 V60 安全默认版）：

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

- **静态与单元测试**：双目录全部模块通过原字节核验、零越界写、零低端内存侵入、跨机型防砖拦截、与 `RA/FC/EYE` 零字节重叠，以及 v9.1.0 全部 5 项修复地址（LIVE 31-pt / 40-pt LUT、动态 AF + CDAF 兜底、19 处 `#0x8E` + 7 处 `#0x2B`）硬断言测试。
- **ARM Unicorn 单元测试与冷启动验签**：GFX100 5.12 与 GFX100S 2.13 均通过 Unicorn LIVE 31-pt/40-pt LUT、直调 `CONSTRAIN_ISO(→ISO 1600)`/`DR`/`FILMSIM`、7 处 `#0x2B` 与动态 `can_use_pdaf()` 全矩阵验证；全部 10 份预编译 SD 包通过完整 ARM Cortex-A7 `FFBOOT.BIN` 冷启动还原一致性校验（字节级完全匹配）。
- **GFX100S 2.13 硬件模拟器实机全链路验收**：`6.94s` 稳定冷启动、F-Log2C 真硬件 ISP 管线生效（`drGain=[6511, 5787, 3205, 1036, 512]`、`toneSp=['0x76543211', '0x77']`、真 BT.2020 矩阵，FilmSim 与 F-Log1 原厂零干扰）、Mode 4 & Mode 5 真 `3840×2880` 10-bit BT.2020 HEVC 录制（像素分布呈标准 Log 曲线）、对焦全矩阵实测通过（4K/拍照满血 PDAF、Mode 4 待机/录制原生 CDAF 正常驱动镜组、Mode 5 待机 CDAF + 录制 240 线 PDAF）、128M Thumb DPB 缩略图解码与 Live 回放零报错（`+132` 帧 `err=0`），以及原厂 NVRAM 冷启动恢复（`7.20s` 零崩溃）。

---

## 开源许可与致谢

本项目以 **GNU General Public License v2.0** 发布，详情见 [LICENSE](LICENSE) 与 [UPSTREAM.md](UPSTREAM.md)。
