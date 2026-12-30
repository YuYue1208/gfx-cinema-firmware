# `frw2dng` (`v15.0.0 APEX LEAP`) — FUJIFILM GFX100 & GFX100S 硬件 `LSRAW` (`.FRW` / 双卡 RAID-0 / DOL-HDR) → CinemaDNG 1.4+ & Gyroflow `.gcsv` 工作流工具

> **上游项目致谢与来源声明（Upstream Attribution & Thanks）**
> 本项目硬件 `LSRAW` 内录与 PC 转码工作流在逆向探索与架构演进过程中，深受并参考了以下开源先驱项目的贡献，特此郑重提名与致谢：
> - **[`Riho-He/open-gfx100ii`](https://github.com/Riho-He/open-gfx100ii)** 与 **[`fraw-tool`](https://github.com/Riho-He/open-gfx100ii)**（作者 **Riho-He**）：率先开源揭示了富士 Topaz / X-Processor 硬件压缩 RAW 编码链与 `.FRW` 转 CinemaDNG 思路，为本仓一代机 GFX100 / GFX100S 独立实现与持续超越奠定了关键启发；同时也感谢 Riho-He 及时指出并协助修正了一代机与二代机（GFX100 II）的色彩矩阵差异！
> - **[`YutingXu/GFX100SFirmwarePatch`](https://github.com/YutingXu/GFX100SFirmwarePatch)** 与 **[`xlxsui/gfx100s-firmware`](https://github.com/xlxsui/gfx100s-firmware)**：在 GFX100S 原生 UI、对焦优化与混合启动架构上的重要参考。
> - **[`LibRaw`](https://www.libraw.org/)**（`fuji_compressed.cpp`）：提供了 100% 比特级标准的富士压缩 Bayer 解码数学规范与官方 GFX100 / GFX100S 一代机 D65 色彩标定矩阵。

---

`frw2dng v15.0.0` 是专为 **`gfx-cinema-firmware`**（GFX100 `5.12` & GFX100S `2.13`）打造的**零依赖单文件 C11 多线程转换器**，可将机内 Topaz XP4 硬件 Super-Block DMA 录制的单卡或双卡 RAID-0 `.FRW` 流（兼容新版独立命名 **`A:\GX0001.FRW` / `GX0001A.FRW` + `B:\GX0001B.FRW` / `OX0001.BIN`** 以及旧版 **`G5xxxx.FRW` / `O5xxxx.BIN`**）一键高速解码为 **一代机真实 D65 色彩标定 CinemaDNG 1.4+ (`.dng`)** 序列 + **Gyroflow `gyro.gcsv`**，直接拖入 **DaVinci Resolve**、**Adobe Premiere Pro** 与 **Gyroflow** 调色剪辑。

---

## 一、`v15.0.0` 核心升级（专为一代机 GFX100 / GFX100S 深度超越）

1. **彻底修正一代机真实色彩科学（告别二代机矩阵偏色）**：
   - 自动识别 `model_id == 100` (GFX100) 与 `model_id == 101` (GFX100S)，默认写入 **LibRaw / Adobe 官方一代机 D65 `ColorMatrix1`**（`[16212, -8423, -1583, -4336, 12583, 1937, -195, 726, 6199] / 10000`，`CalibrationIlluminant1 = 21`）与精确一代机 D65 **`AsShotNeutral = [32625/65536, 1.0, 45198/65536]`**，并设置标准 `UniqueCameraModel = "FUJIFILM GFX100"` / `"FUJIFILM GFX100S"`；
   - 保留二代机 GFX100 II 双光源矩阵供 `--model gfx100ii`（或 `model_id == 102`）独立调用，两代机型严格分轨、互不污染！
2. **机内实时元数据直通 ExifIFD & SMPTE 时间码**：
   - 机内 `v15.0.0` 固件从 `movie_ctx` 实时读取每帧的 **ISO**、**快门速度 (`shutter_us`)** 与 **一代机标定白平衡 (`wb_rg_q16 / wb_bg_q16`)** 写入 `FR2F` 帧头；
   - `frw2dng v15.0.0` 将其无损写入 CinemaDNG 1.4+ 的 **ExifIFD**（`ExposureTime`、`ISOSpeedRatings`、`RecommendedExposureIndex`）、**SMPTE 12M `TimeCodes`**、`FrameRate` 与 `BaselineExposure`。
3. **原生多线程并行解码（`--threads N`，提速 6×–16×）**：
   - Windows 使用 Win32 线程池（POSIX 使用 `pthread`），每个线程独立持有 64-bit `FILE*` 句柄零锁竞争，彻底释放多核 CPU，同时提供中英双语实时进度条（帧数 / FPS / MB/s / 预计剩余时间）。
4. **整张 SD 卡一键批处理（`--batch`）+ 中文双击工作流脚本**：
   - Windows 用户直接将 SD 卡盘符或 `.FRW` 文件拖到同目录的 **[`GFX_RAW工作流工具.bat`](GFX_RAW工作流工具.bat)** 上即可自动完成扫描、双卡 RAID-0 自动合流与转码；
   - 完整兼容独立命名 **`GX0001..GX9999.FRW` / `OX0001.BIN`** 及历史 **`G5xxxx.FRW` / `O5xxxx.BIN`** 素材。
5. **进阶调色与画质工具箱**：
   - **`--wb` 白平衡覆盖**：支持 `camera`（默认读机内实时 WB）、`daylight` (5500K)、`tungsten` (3200K)、`cloudy` (6500K)、`shade` (7500K)、`auto-gray`（基于首帧 Bayer 灰世界自动测算并全片锁定零闪烁）、任意色温（如 `5600K`）或自定义 `R:B` 比例；
   - **升级版 `--dol-hdr`**：基于中灰区 `[5%..35%]` 自动标定 R/Gr/Gb/B 四通道真实 HCG/LCG 增益比 + 三次 Hermite 平滑滚降 `[62%..88%]` + 相对/绝对双阈值运动去重影，直接输出 **真 16-bit 线性 HDR CinemaDNG**；
   - **可选 `--denoise-fpn`**：按需开启 OB 行偏置微调与孤立热噪点清理（默认关闭，100% 保持原始像素纯净）。

---

## 二、Windows 中文快速上手

### 方式 A：零命令行一键使用（推荐）
直接将整张 SD 卡文件夹（或单个 `.FRW` 文件）拖到 **`GFX_RAW工作流工具.bat`** 图标上，或双击运行按中文菜单指引选择即可。

### 方式 B：命令行高级用法
```powershell
# 1. 批量转码整张 SD 卡（自动配对同目录 GXxxxxA/B.FRW 与 G5xxxxA/B.FRW，自动多线程）
.\frw2dng.exe --batch D:\ .\CinemaDNG_输出

# 2. 双卡槽分别插在 D:\ (槽 A) 与 E:\ (槽 B) 的 RAID-0 批量转码（免先手动拷贝！）
.\frw2dng.exe --batch D:\ .\CinemaDNG_输出 --sd-b E:\

# 3. 单条素材转码（同目录存在 *B.FRW 会自动合并；支持 --pack12 省 25% 空间）
.\frw2dng.exe GX0001A.FRW .\out_clip01 --pack12

# 4. 指定白平衡覆盖（如 5600K 日光或全片首帧自动灰世界 auto-gray）
.\frw2dng.exe GX0001.FRW .\out_clip01 --wb auto-gray

# 5. 视频交错双增益 DOL-HDR 融合（自动标定真实 HCG/LCG 增益比 -> 16-bit 线性 HDR DNG）
.\frw2dng.exe GX0001A.FRW .\out_hdr --raid0 GX0001B.FRW --dol-hdr

# 6. 开启可选热噪点/OB 行偏置清理，或指定线程数 / 强制机型矩阵
.\frw2dng.exe GX0001.FRW .\out_clip01 --denoise-fpn --threads 8 --model gfx100

# 7. 运行内置 LibRaw-exact 有损/无损往返自检
.\frw2dng.exe --self-test-lossy
```

---

## 三、`v15.0.0` 机内 9 档 12-bit Super-Block RAW 规格一览

在相机 **`电影设置 → 第 1 页 → 录制格式 MOV/RAW` (`REC MOV / RAW`)** 中选择模式 `13..21`（全部采用 **12-bit `T[6]` + 240 线 PDAF @ 23.98/24P** + **4–6 MiB Super-Block 多帧聚拢 DMA** + **`LSRAW_ENC_START(0)` 去全缓存清洗** + **3 Mbps 超微代理** + **环形占空自适应背压 CBR**）：

| 菜单档位 | 中文菜单显示 | 分辨率与画幅（水平视野） | 校准预算 (`budget`) | 实测写入（含 3M 代理） | 推荐 SD 卡 | SD 写入文件 |
| :---: | --- | --- | :---: | :---: | :---: | --- |
| `13` | `2.3K全开门 12b 39M RAW` | `2304×1728` (4:3, 3 条带) | `1880` (`q=1`) | `~39.4 MB/s` | **单张 V60 零丢帧** | `A:\GXxxxx.FRW` + `OXxxxx.BIN` |
| `14` | `3K宽银幕 12b 39M RAW` | `3072×1296` (2.37:1, 4 条带) | `1880` (`q=1`) | `~39.4 MB/s` | **单张 V60 零丢帧** | `A:\GXxxxx.FRW` + `OXxxxx.BIN` |
| `15` | `4K宽幅XPAN 12b 45M RAW` *(新增)* | **`3840×1428` (65:24 满幅 44mm 零裁切, 5 条带)** | `1650` (`q=1`) | `~45.4 MB/s` | **单张 V60 满幅宽景** | `A:\GXxxxx.FRW` + `OXxxxx.BIN` |
| `16` | `4K 2.39宽幕 12b 51M RAW` *(新增)* | **`3840×1608` (2.39:1 满幅 44mm 电影宽银幕, 5 条带)** | `1650` (`q=1`) | `~51.4 MB/s` | **高速单 V60 / V90** | `A:\GXxxxx.FRW` + `OXxxxx.BIN` |
| `17` | `3K全开门 12b 62M RAW` | `3072×2304` (4:3, 4 条带) | `1681` | `~62.4 MB/s` | 高速单 V60 / V90 | `A:\GXxxxx.FRW` + `OXxxxx.BIN` |
| `18` | `4K全开门 12b 95M RAW` | `3840×2880` (4:3, 5 条带) | `1649` | `~95.4 MB/s` | 单张 V90 | `A:\GXxxxx.FRW` + `OXxxxx.BIN` |
| `19` | `4K全开门 12b 106M双RAW` | `3840×2880` (4:3, 5 条带) | `1840` (`q=1`) | `~106.4 MB/s` (~53 MB/s/卡) | **2×V60 双卡 RAID-0** | `A:\GXxxxxA.FRW` + `B:\GXxxxxB.FRW` + `A:\OXxxxx.BIN` |
| `20` | `4K全开门 12b 133M双RAW` | `3840×2880` (4:3, 5 条带) | `2304` (4.00 bpp) | `~133.4 MB/s` (~67 MB/s/卡) | **2×V90 双卡 RAID-0** | `A:\GXxxxxA.FRW` + `B:\GXxxxxB.FRW` + `A:\OXxxxx.BIN` |
| `21` | `4K全开门 12b 无损双RAW` | `3840×2880` (4:3, 5 条带) | `lossless=1` | 硬件无损（缺 B 卡自动安全降级） | **2×V90 双卡 RAID-0** | `A:\GXxxxxA.FRW` + `B:\GXxxxxB.FRW` + `A:\OXxxxx.BIN` |

### 伴随文件说明
- **`A:\GXxxxx.FRW` / `A:\GXxxxxA.FRW` + `B:\GXxxxxB.FRW`**：512B 对齐 Super-Block 连续硬件 LSRAW 视频流，每帧含 `128 B` `FR2F` v1.5 帧头（IEEE CRC32 + 实时 ISO/快门/一代机 WB + `GYR1` 陀螺仪遥测）。
- **`A:\OXxxxx.BIN`**：`512 B` 剪辑总览遥测文件（含 IEEE CRC32、总帧数、编码帧、落盘帧、掉帧统计与单/双卡标识 `'A'/'B'/'R'`）。
- **`X:\DCIM\...\DSCFxxxx.MOV`**：同步录制的 **`3 Mbps` 超微代理 `.MOV`**（相对 `v14` 8M 代理减少 `62.5%` SD 随机寻道干扰），保留完整立体声音轨、时间码与机内快速回放。

---

## 四、DaVinci Resolve 推荐调色流程

1. 将输出目录中的素材子文件夹（如 `GX0001/`）直接拖入媒体池，Resolve 自动识别为单条 **FUJIFILM GFX100 / GFX100S CinemaDNG** 视频剪辑；
2. 在「Camera RAW」面板选择 **`Decode Using = Clip`**，直接继承机内实时白平衡与一代机 D65 色彩矩阵，零偏色自由调节色温、色调、曝光与高光恢复；
3. 从 `DCIM` 导入对应 `DSCFxxxx.MOV` 代理文件的音轨对齐（帧数 1:1 精确同步）；
4. 如需后期防抖，将子目录内的 `gyro.gcsv` 拖入 **Gyroflow** 即可按机身实测 IMU 曲线做超稳增稳。

---

## 五、从源码零依赖编译（Windows / Linux / macOS）

仅依赖标准库与系统线程 API，`-Wall -Wextra` 零警告：

```bash
# Windows (Zig / Clang / GCC):
zig cc -O2 -Wall -Wextra frw2dng.c -o frw2dng.exe

# Linux / macOS:
cc -O2 -Wall -Wextra frw2dng.c -lpthread -lm -o frw2dng
```
