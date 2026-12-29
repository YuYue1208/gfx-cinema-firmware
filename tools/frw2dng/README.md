# `frw2dng` (`LSRAW-V14` / `v14.4.0`) — FUJIFILM GFX100 & GFX100S Hardware `LSRAW` (`.FRW` / Dual-SD RAID-0 / DOL-HDR) → CinemaDNG 1.4+ & Gyroflow `.gcsv` 转换器

`frw2dng` 是专为 `gfx-cinema-firmware` (`v11.0.0 – v14.4.0`) 打造的**零依赖单文件 C11 工具**，可将机内 Topaz XP4 硬件编码录制的单卡或双卡 RAID-0 `.FRW` 流（`A:\G50000.FRW` 或双槽 `A:\G50000A.FRW` + `B:\G50000B.FRW`，`FRW2`/`FR2F` 容器，支持 64-bit 逐帧流式解包，无 2 GiB 文件大小上限）及单帧 `.LSRAW` 一键解码为 **Sony IMX461 色彩标定 CinemaDNG 1.4+ (`.dng`)** 序列 + **Gyroflow `gyro.gcsv`** 陀螺仪增稳日志，直接拖入 **DaVinci Resolve**、**Adobe Premiere Pro** 与 **Gyroflow** 剪辑调色。

---

## 一、Windows 快速使用

```powershell
# 1. 单卡 RAW 或双卡 RAID-0（只要 G50000A.FRW 与 G50000B.FRW 在同一文件夹，会自动识别合并！）
.\frw2dng.exe G50000A.FRW .\out_clip0

# 2. 显式指定两张 SD 卡上的双卡 RAID-0 文件（免先拷贝到同一目录）
.\frw2dng.exe A:\G50000A.FRW .\out_clip0 --raid0 B:\G50000B.FRW

# 3. 节省 25% 硬盘空间的 12-bit MSB-packed CinemaDNG（DaVinci Resolve 原生支持）
.\frw2dng.exe G50000.FRW .\out_clip0_12b --pack12

# 4. 视频交错双增益 DOL-HDR 融合（去重影 LCG+HCG → 16-bit HDR CinemaDNG）
.\frw2dng.exe G50000A.FRW .\out_hdr --raid0 G50000B.FRW --dol-hdr

# 5. 快速抽检前 N 帧（用于现场快速看图验证）
.\frw2dng.exe G50000A.FRW .\preview --raid0 G50000B.FRW --max-frames 10

# 6. 解码单帧 .LSRAW 测试图
.\frw2dng.exe frame.LSRAW frame.dng

# 7. 运行内置 LibRaw-exact 有损/无损往返自检
.\frw2dng.exe --self-test-lossy
```

---

## 二、`v14.4.0` 机内 12-bit RAW 档位与 SD 卡文件对应表

在相机 **`电影设置 → 第 1 页 → 录制格式 MOV/RAW` (`REC MOV / RAW`)** 中选择模式 `11..17`（全部默认升级为 **12-bit `T[6]` + 240 线 PDAF @ 23.98/24P**，相比 10-bit `T[8]` 实测暗部噪声再降 ~30%）：

| 菜单档位 | 中文菜单显示 | 分辨率与条带 | 校准预算 (`budget`) | 实测写入（含 8M 代理） | 推荐 SD 卡 | 写入文件位置 |
| :---: | --- | --- | :---: | :---: | --- | --- |
| `11` | `2.3K全开门 12b 40M RAW` | `2304×1728` (4:3, 3 条带) | `1880` (`q=1`) | `~40.3 MB/s` | **单张 V60 零丢帧** | `A:\G5xxxx.FRW` + `O5xxxx.BIN` |
| `12` | `3K宽银幕 12b 40M RAW` | `3072×1296` (2.37:1, 4 条带) | `1880` (`q=1`) | `~40.3 MB/s` | **单张 V60 零丢帧** | `A:\G5xxxx.FRW` + `O5xxxx.BIN` |
| `13` | `3K全开门 12b 62M RAW` | `3072×2304` (4:3, 4 条带) | `1681` | `~63 MB/s` | 高速单 V60 / V90 | `A:\G5xxxx.FRW` + `O5xxxx.BIN` |
| `14` | `4K全开门 12b 95M RAW` | `3840×2880` (4:3, 5 条带) | `1600+` | `~96 MB/s` | 单张 V90 | `A:\G5xxxx.FRW` + `O5xxxx.BIN` |
| `15` | `4K全开门 12b 106M双RAW` | `3840×2880` (4:3, 5 条带) | `1840` | `~107 MB/s` (~53 MB/s/卡) | **2×V60 双卡 RAID-0** | `A:\G5xxxxA.FRW` + `B:\G5xxxxB.FRW` + `A:\O5xxxx.BIN` |
| `16` | `4K全开门 12b 133M双RAW` | `3840×2880` (4:3, 5 条带) | `2304` (4.00 bpp) | `~134 MB/s` (~67 MB/s/卡) | **2×V90 双卡 RAID-0** | `A:\G5xxxxA.FRW` + `B:\G5xxxxB.FRW` + `A:\O5xxxx.BIN` |
| `17` | `4K全开门 12b 无损双RAW` | `3840×2880` (4:3, 5 条带) | `lossless=1` | 硬件无损（缺 B 卡自动安全降级） | **2×V90 双卡 RAID-0** | `A:\G5xxxxA.FRW` + `B:\G5xxxxB.FRW` + `A:\O5xxxx.BIN` |

### 伴随文件说明
- **`A:\G5xxxx.FRW` / `A:\G5xxxxA.FRW` + `B:\G5xxxxB.FRW`**：512B 对齐连续硬件 LSRAW 视频流，每帧含 `128 B` `FR2F` v1.3 帧头（IEEE CRC32 校验 + 实时 `GYR1` 陀螺仪遥测）。
- **`A:\O5xxxx.BIN`**：`512 B` 剪辑总览遥测文件（含 IEEE CRC32、总帧数、编码帧、落盘帧、掉帧统计与单/双卡标识 `'A'/'B'/'R'`）。
- **`X:\DCIM\...\DSCFxxxx.MOV`**：同步录制的 `8 Mbps` 微代理 `.MOV`，包含完整立体声/时间码音轨，方便机内回放及后期在 DaVinci Resolve 中一键同步声音。

---

## 三、解码器、黑电平自动标定与 DaVinci Resolve 工作流

- **100% 比特级对齐 LibRaw 压缩 Bayer 规范**：完整实现 `fuji_compressed.cpp` 无损 (`version=1`) 与有损 (`version=0`) 10/12/14-bit 解码（每条带块 `q_base`、`setup_qlut`、`init_main_qtable`、`qt[1..3]` 精细量化、`lossy_grads[3][5]`、模回绕与 Golomb-Rice 逃逸编码）。
- **`LSRAW-V14` 光学黑边自动黑电平标定**：自动处理 `ActiveArea=(0, 16, 2908, 3888)`（老帧自动裁除左侧 16px OB 边与底边异常行）及光学黑边自动校准（实测精确 `BlackLevel = 254`），消除暗部偏紫/灰雾。
- **色彩矩阵与 DNG 1.4+ 元数据**：写入 `DNGVersion = 1.4.0.0`、`PhotometricInterpretation = CFA (32803)`、`CFAPattern = RGGB`、真实 Sony IMX461 双光源 `ColorMatrix1 (StdA)` & `ColorMatrix2 (D65)` 与精确有理数 `FrameRate`。
- **64-bit 零内存爆炸流式 I/O**：Win32 使用 `_fseeki64`/`_ftelli64`、POSIX 使用 `fseeko`/`ftello`，解码 `>100 GiB` 长素材常驻内存 `<64 MiB`。
- **DaVinci Resolve 推荐流程**：
  1. 将 `out_clip0/` 文件夹直接拖入媒体池，Resolve 会自动识别为单条 CinemaDNG 视频剪辑；
  2. 在「Camera RAW」面板选择 `Decode Using = Clip`，自由无损调节色温、色调、曝光与高光恢复；
  3. 从 `DCIM` 导入对应 `DSCFxxxx.MOV` 代理文件的音轨对齐（帧数 1:1 同步）；
  4. 如需后期防抖，将 `out_clip0/gyro.gcsv` 拖入 **Gyroflow** 即可基于机身实测 IMU 曲线做超稳增稳。

---

## 四、从源码零依赖编译（Windows / Linux / macOS）

仅依赖 C11 标准库，`-Wall -Wextra` 零警告：

```bash
# Windows (Zig / Clang / GCC / MSVC):
zig cc -O2 -Wall -Wextra frw2dng.c -o frw2dng.exe

# Linux / macOS:
cc -O2 -Wall -Wextra frw2dng.c -o frw2dng
```
