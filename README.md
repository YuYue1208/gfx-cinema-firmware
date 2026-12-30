# GFX Cinema Firmware (`v15.0.0 APEX LEAP`) — Fujifilm GFX100 (5.12) & GFX100S (2.13)

非破坏性 SD 卡 RAM 启动（**Non-destructive SD RAM Boot**）中画幅电影机固件增强套件：把 **Fujifilm GFX100 (5.12)** 与 **Fujifilm GFX100S (2.13)** 升级为支持 **44×33 全片门 Open Gate 24/25/30P + 3.4K OG 50P (`3456×2592`) + 3.2K OG 60P + 2K DCI/FHD 50P 超采、机内硬件 12-bit LSRAW 超级块直写/双卡 RAID-0 内录 RAW（含 Full-44mm XPAN 65:24 & 2.39:1 单 V60 宽幅 RAW 与真实一代机 LibRaw 色彩管线）、真彩 F-Gamut C / 真 -3.00 EV F-Log2C、0% CPU 硬件 16³ 3D LUT 与 ARRI 14 分区伪色、无分裂硬件变形反挤压、触屏可拖动波形图、全菜单双语（简体中文/英文）与全触控、四层超级对焦 + INT8 主体识别 CNN、正交 7 档动态范围/DCG 增强与专业音频 DSP** 的完整电影机系统。

> **安全边界**：全程 **0 字节刷写机内 NOR/Flash、0 字节非法写入 BKUP NVRAM**，断电正常开机或拔出 SD 卡即 **100% 瞬间恢复原厂固件**；全部编译模块严格遵循 Topaz XP4 Cortex-A7 硅安全规范（**0 NEON、0 D16..D31、0 `*UND*`**，全部 `v11–v15` 非 VFP 任务 C 模块严格 **0 VFP**，仅 `v10-af-super-fusion` 在原厂 VFPv4-D16 `TSK_CHASE` 任务内合法使用 `D0..D15` 寄存器）与 **Zero-Seg4 零干扰冷启动架构**。

> [!CAUTION]
> **严禁跨机型混用 SD 卡文件！**
> - **`gfx100/`** 仅适用于 **Fujifilm GFX100（目标固件 `5.12` / `GXUP0003.DAT`，兼容机身 5.00/5.12 NOR）**
> - **`gfx100s/`** 仅适用于 **Fujifilm GFX100S（目标固件 `2.13` / `GXUP0004.DAT`）**
> - 两个机型目录完全独立隔离，构建脚本内置 **`DAT SHA-256` + 机型配方 + 模块原字节核验** 三重防砖硬锁，任何错配均直接拒绝构建。

---

## 目录导航 / Quick Navigation

| 机型 / 模块 | 原厂基线 | 独立目录与详细手册 | 预编译固件包（GitHub Releases） | 开机触发组合键 | 推荐主力 Profile |
| --- | --- | --- | --- | --- | --- |
| **Fujifilm GFX100** | `5.12` (`GXUP0003.DAT`) | [`gfx100/README.md`](gfx100/README.md) | [**`GFX100-5.12-v15.0.0-*`**](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v15.0.0) | 按住 **后拨轮向内 + `AF-ON`**（或 `Fn1`）开机，亮屏后松手 | `gfx100-v14-apex-full-ra-v60` *(满配含 RA/FC，已修拍照死机)*<br>`gfx100-v14-apex-v60` *(纯净主力)* |
| **Fujifilm GFX100S** | `2.13` (`GXUP0004.DAT`) | [`gfx100s/README.md`](gfx100s/README.md) | [**`GFX100S-2.13-v15.0.0-*`**](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v15.0.0) | 按住 **后拨轮向内 + `AF-ON`** 开机，尾部绿灯闪亮/亮屏后松手 | `gfx100s-v14-apex-full-ra-v60` *(满配含 RA/FC)*<br>`gfx100s-v14-apex-v60` *(支持 `packed` 与 `1.11 MB` `hyb2` 极速启动)* |
| **RAW 转码工具** | 零依赖 C11 / Win64 | [`tools/frw2dng/README.md`](tools/frw2dng/README.md) | [**`frw2dng-v15.0.0-win64-and-ai-tools.zip`**](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v15.0.0) | 双击 `GFX_RAW工作流工具.bat` 或 `frw2dng --batch` | 一代机 LibRaw 矩阵 + 5× 多线程 + 实时 EXIF/时间码 + Gyroflow `.gcsv` |
| **版本演进日志** | `v9.0.0 → v15.0.0` | [`CHANGELOG.md`](CHANGELOG.md) | — | — | 完整工程架构与缺陷根治记录 |
| **开源致谢与许可** | GPL-2.0 | [`UPSTREAM.md`](UPSTREAM.md) / [`LICENSE`](LICENSE) | — | — | 特别致谢 `Riho-He/open-gfx100ii`、`YutingXu`、`xlxsui` 与 `LibRaw` |

---

## 一、`v15.0.0 APEX LEAP` 旗舰能力全景

### 1. 单页整合 22 档 `录制格式 MOV/RAW`（电影设置第 1 页置顶）

在 **`电影设置` 第 1 页** 第一行自定义入口 **`录制格式 MOV/RAW`（`REC MOV / RAW`）** 中，一页即可直选所有超采 MOV 与 12-bit 机内 RAW 规格（`v15.0.0` 新增 **`3.4K 全开门 50P`（`3456×2592`，像素较 3.2K 提升 `+16.6%` 且支持原生机内回放）**、**`2K DCI 50P 超采`**、**`FHD 50P 超采`** 与 **2 档 Full-44mm 无裁切单 V60 宽幅 RAW**），底层自动联动传感器读出模式、帧率、画幅、码率与 RAW 引擎，并带 **全自动防呆互斥保护**：

| 序号 | 简体中文菜单 | 英文菜单 | 实际分辨率与画幅 | 传感器读出 / ADC / 对焦 | 目标码率 / 存储策略 | 推荐 SD 卡 | RAW 兼容 |
| :---: | --- | --- | --- | --- | --- | --- | :---: |
| `0` | `原厂手动 (动画模式) MOV` | `Manual (Stock) MOV` | 跟随原厂 `动画模式` | 原厂直通（自动关闭 RAW） | 跟随 `视频码率增强` | V60+ | 关 RAW |
| `1` | `4K全开门 24P 10b MOV` | `4K OG 24P OS 10b MOV` | `3840×2880` 4:3 全片门 | IMX461 10-bit `T[8]` 全幅超采 + CDAF | 最高 480M (V60) / 720M (V90) | V60+ | MOV |
| `2` | `4K全开门 12b低噪 MOV` | `4K OG 24P OS 12b MOV` | `3840×2880` 4:3 全片门 | **IMX461 12-bit `T[6]` + 240 线 PDAF**（暗部降噪 **-30%**） | 最高 480M (V60) / 720M (V90) | V60+ | MOV |
| `3` | `4K全开门 25P 10b MOV` | `4K OG 25P OS 10b MOV` | `3840×2880` 4:3 全片门 | IMX461 10-bit `T[8]` 全幅超采 + CDAF | 最高 480M (V60) / 720M (V90) | V60+ | MOV |
| `4` | `4K全开门 30P 10b MOV` | `4K OG 30P OS 10b MOV` | `3840×2880` 4:3 全片门 | IMX461 10-bit `T[8]` 全幅超采 + CDAF | 最高 480M (V60) / 720M (V90) | V60+ | MOV |
| `5` | **`3.4K全开门 50P 仅MOV`** | **`3.4K OG 50P MOV Only`** | **`3456×2592` 4:3 全片门** | IMX461 `T[15]` 1456L（**+16.6% 像素**，`447.9 Mpx/s` + 原生机内回放） | 最高 480M / 720M | V60+ | **硬拦截** |
| `6` | `3.2K全开门 60P 仅MOV` | `3.2K OG 60P MOV Only` | `3200×2400` 4:3 全片门 | IMX461 `T[15]` 1456L (`16.14ms` 果冻，已修底边噪斑) | 最高 480M / 720M (`460.3 Mpx/s`) | V60+ | **硬拦截** |
| `7` | `4K 16:9 24P 超采 MOV` | `4K 16:9 24P OS MOV` | `3840×2160` 16:9 | 原厂 4K 24P 超采 + 满血 PDAF | 跟随 `视频码率增强` | V60+ | MOV |
| `8` | `4K 16:9 30P 超采 MOV` | `4K 16:9 30P OS MOV` | `3840×2160` 16:9 | 原厂 4K 30P 超采 + 满血 PDAF | 跟随 `视频码率增强` | V60+ | MOV |
| `9` | `4K 16:9 60P 仅MOV` | `4K 16:9 60P MOV Only` | `3840×2160` 16:9 | IMX461 `T[14]` 1108L + `T1 0x6F/0x70` 零错位 | 最高 480M / 720M | V60+ | **硬拦截** |
| `10` | `DCI 4K 24P 超采 MOV` | `DCI 4K 24P OS MOV` | `4096×2160` 17:9 | 原厂 DCI 4K 24P 超采 + 满血 PDAF | 跟随 `视频码率增强` | V60+ | MOV |
| `11` | **`2K DCI 50P 超采 MOV`** | **`2K DCI 50P OS MOV`** | **`2048×1080` 17:9** | 原厂全幅宽 50P 超采 + 满血 PDAF（实测零错机内回放） | 最高 300M / 420M | V60+ | **硬拦截** |
| `12` | **`FHD 16:9 50P 超采 MOV`** | **`FHD 16:9 50P OS MOV`** | **`1920×1080` 16:9** | 原厂全幅宽 50P 超采 + 满血 PDAF（实测零错机内回放） | 最高 300M / 420M | V60+ | **硬拦截** |
| `13` | **`2.3K全开门 12b 39M RAW`** | `2.3K OG 12b 39MB/s RAW` | `2304×1728` 4:3（3 条带） | **12-bit `T[6]` + 240 线 PDAF**（23.98/24P） | `~39 MB/s` RAW (`b=1880 q=1`) + **`3M` 纳米代理** | **单张 V60 零丢帧** | **12b RAW** |
| `14` | **`3K宽银幕 12b 39M RAW`** | `3K 2.37 12b 39MB/s RAW` | `3072×1296` 2.37:1（4 条带） | **12-bit `T[6]` + 240 线 PDAF**（23.98/24P） | `~39 MB/s` RAW (`b=1880 q=1`) + **`3M` 纳米代理** | **单张 V60 零丢帧** | **12b RAW** |
| `15` | **`4K宽幅XPAN 12b 45M RAW`** | **`4K XPAN 44mm 45M RAW`** | **`3840×1428` 65:24 全44mm** | **12-bit `T[6]` + 240 线 PDAF（无横向裁切满幅 44mm！）** | `~45 MB/s` 超级块 RAW (`b=1650`) + `3M` 纳米代理 | **单张 V60 超级块** | **44mm RAW** |
| `16` | **`4K 2.39宽幕 12b 51M RAW`** | **`4K 2.39 44mm 51M RAW`** | **`3840×1608` 2.39:1 全44mm** | **12-bit `T[6]` + 240 线 PDAF（无横向裁切满幅 44mm！）** | `~51 MB/s` 超级块 RAW (`b=1650`) + `3M` 纳米代理 | **高速单 V60 / V90** | **44mm RAW** |
| `17` | `3K全开门 12b 62M RAW` | `3K OG 12b 62MB/s RAW` | `3072×2304` 4:3（4 条带） | **12-bit `T[6]` + 240 线 PDAF**（23.98/24P） | `~62 MB/s` RAW (`b=1681`) + `3M` 纳米代理 | 高速单 V60 / V90 | **12b RAW** |
| `18` | `4K全开门 12b 95M RAW` | `4K OG 12b 95MB/s RAW` | `3840×2880` 4:3（5 条带） | **12-bit `T[6]` + 240 线 PDAF**（23.98/24P） | `~95 MB/s` RAW + `3M` 纳米代理 | 单张 V90 | **12b RAW** |
| `19` | **`4K全开门 12b 106M双RAW`** | `4K OG 12b 106M 2SD RAW` | `3840×2880` 4:3（5 条带） | **12-bit `T[6]` + 240 线 PDAF**（23.98/24P） | **双卡 RAID-0** `~106 MB/s` (`b=1840`, ~53 MB/s/卡) + `3M` 纳米代理 | **2×V60 零丢帧** | **双卡 RAW** |
| `20` | `4K全开门 12b 133M双RAW` | `4K OG 12b 133M 2SD RAW` | `3840×2880` 4:3（5 条带） | **12-bit `T[6]` + 240 线 PDAF**（23.98/24P） | **双卡 RAID-0** `~133 MB/s` (`b=2304` 4.00 bpp 原厂压缩质量) | **2×V90** | **双卡 RAW** |
| `21` | `4K全开门 12b 无损双RAW` | `4K OG 12b Lossless 2SD` | `3840×2880` 4:3（5 条带） | **12-bit `T[6]` + 240 线 PDAF**（23.98/24P） | **双卡 RAID-0 硬件无损** (`lossless=1`，缺 B 卡自动安全降级单卡有损) | **2×V90** | **无损 RAW** |

> **关于 `2.8K 100p` 与 `2K/FHD 50p 超采` 的物理边界实话**：
> - **`2K DCI 50P 超采 (2048×1080)`、`FHD 50P 超采 (1920×1080)` 与 `3.4K OG 50P (3456×2592)`** 均已实装并在 Topaz XP4 硬件模拟器上实录 + 机内回放零错通过；
> - **`2.8K 100p`** 受第一代 **Sony IMX461** 传感器 MIPI/ADC 物理行数时钟限制无法实现（IMX461 全幅宽 10-bit 在 1456 行下极限约 `60 fps`，达到 `100–118 fps` 必须垂直裁至 `<= 600–700` 行，无法承载 2.8K 4:3/16:9 所需行数）。

---

### 2. 机内硬件 `LSRAW` 超级块直写引擎 + 超越上游的 `frw2dng v15.0.0` 全链路 RAW 工作流

- **4–6 MiB 多帧合并超级块 DMA + 零全缓存冲洗（`v15.0.0` 卡速突破）**：
  - 在 64 MiB `0x55000000..0x59000000` 环内将 2–4 帧连续 512B 对齐的 `FR2F` 帧合并为 **4–6 MiB SDHC RU 超级块突发写入**（单次 `FS_WRITE` 对齐闪存擦除单元，等效 16–32 帧抗抖动缓冲）；
  - `LSRAW_ENC_START(&desc, 0u)`（双机 ROM 验证 `arg1==0` 走轻量 `dmb sy`）彻底消除每秒 24 次全 CPU L1+L2 Cache 暴力清刷；
  - 伴生代理降至 **`3 Mbps` 纳米代理**（`0.38 MB/s`，SD 随机寻道开销再降 **-62.5%**），叠加 **环占用自适应反压码控 CBR**（硬底限 `>= 1600` 绝不触发 `q=255` 竖纹）与 **双 UHS-II 控制器并行 RAID-0**。
- **独立 FAT 8.3 文件命名与逐帧实时元数据（`FR2F v1.5`）**：
  - 录制前缀升级为独立规范 **`GX0001.FRW` / `GX0001A+B.FRW` / `OX0001.BIN`**（告别 `open-gfx100ii` 历史 Stage-5 `G5xxxx` 代号，同时 `frw2dng` 100% 向后兼容 `G5xxxx/O5xxxx`）；
  - 逐帧写入实时 **ISO、快门微秒（`ExposureTime`）、一代机标定白平衡 Q16** 与 **三轴 `GYR1` 陀螺仪采样**。
- **全自研零依赖 `tools/frw2dng v15.0.0` + 一键中文工作流工具（[`tools/frw2dng/README.md`](tools/frw2dng/README.md)）**：
  - **换回一代机 GFX100 / GFX100S 真实 LibRaw/Adobe D65 色彩矩阵**（`16212, -8423, -1583, -4336, 12583, 1937, -195, 726, 6199 / 10000`）与 Gen-1 D65 `AsShotNeutral`（根除直接套用二代机矩阵导致的偏色，二代机矩阵仅在显式 `--model gfx100ii` 或 `model_id==102` 时启用）；
  - **多核并行解码（`--threads N`，8 线程实测 `5.04×` 加速、与单线程逐字节一致）** + **`--batch` SD 卡全自动扫描与跨盘双卡合流（`--sd-b`）** + 完整 ExifIFD / SMPTE 12M 时间码 / `--wb auto-gray` / `--denoise-fpn` / 升级 16-bit 线性三次 Hermite `--dol-hdr` + 中英双语进度条 + Windows 双击拖拽启动器 **`GFX_RAW工作流工具.bat`**。

> **特别致谢**：衷心感谢 **[Riho-He/open-gfx100ii](https://github.com/Riho-He/open-gfx100ii)** 与 **`fraw-tool`** 在富士硬件 LSRAW 逆向上的开创性工作与重要色彩矩阵指正，以及 **[YutingXu/GFX100SFirmwarePatch](https://github.com/YutingXu/GFX100SFirmwarePatch)**、**[xlxsui/gfx100s-firmware](https://github.com/xlxsui/gfx100s-firmware)** 与 **[LibRaw](https://github.com/LibRaw/LibRaw)** 的杰出贡献（详见 [`UPSTREAM.md`](UPSTREAM.md) 与 [`tools/frw2dng/README.md`](tools/frw2dng/README.md)）。

---

### 3. 噪声深度优化（`v14.4.1`）+ 真彩 F-Gamut C / 真 -3.00 EV F-Log2C（`v9.3.0 → v14.4.1`）

1. **全链路 F-Gamut C 色彩净化（零偏色、+1 档真实高光宽容度）**
   - 上游 CCM 基座切换至 `CCM[12]`（F-Gamut/BT.2020）并左乘富士官方 Data Sheet Ver 1.0 精确 `F-Gamut → F-Gamut C` 转换矩阵 `[825, 161, 38; 46, 875, 103; 0, 26, 998]`；
   - 硬件旁路原厂 F-Log1 专用 `ChromaMat` 畸变矩阵（改写为单位阵 `[1024, 0, 0, 1024]`）与 5 段非线性 Luma-Chroma 饱和度增益（设为 `0x100` 禁用）；
   - 全部 4 处纯 AE 谓词路由至原厂 HLG-AE 测光曲线（`-2.98 ~ -3.00 EV` 真低曝，待机 ↔ 录制 `0.000 EV` 零跳曝光），原生基准 **ISO 1250**（`code 21`，自动/手动统一），配合真 LIVE 31-pt Gamma + 40-pt Tone LUT，实录 10-bit HEVC 高光峰值 `868/1023` 零硬削波，**`0.0 EV` 直套官方 LUT / CST 即可准确还原**。
2. **`v14.4.1` F-Log2C / OG / 50-60P 专设抗噪体系（严格隔离静态拍照）**
   - **F-Log2C 专属 2D YNR 曲线**：按 ISO 分段增强 `125% / 137.5% / 150% / 162.5%`（50/60P 追加 `+12.5%`，硬上限 `120` 防止涂抹），同时在全画幅范围对 F-Log2C 施行抗颗粒锐化回撤（`-12.5% / -25%`），有效压制 F-Log2C 12.7× 暗部提亮带来的噪点放大。
   - **非 F-Log2C OG 增强**：取消低 ISO 降噪削减，并在 DR400 ISO 1600 与 50/60P 追加 `+12.5%` 2D YNR。
   - **严格 `[r5/r6, #0x142] == 1` 硬门控**：所有 F-Log2C 降噪/锐化分支均校验实时 ISP 帧上下文的 F-Log 标志，持久化电影 `PITEM=11` 绝不串扰 **102MP 静态拍照、HLG 或胶片模拟**。
   - **3.2K OG 50/60P 底边 45× 亮噪斑根治**：双机 `geom[10]`（`T[15]` `@0x027D7154` / `0x0275B850`）收紧垂直有效窗口 4px（`act_y: 32→36`, `act_h: 1456→1448`），彻底消除解拜耳/缩放器越界底边噪点。
   - **保留原厂 IMX461 HCG 迟滞**：绝不擅改原厂 HCG 切换阈值（`0x025851D8` / `0x024F69A4` 保持原厂 `0xE0840000`），杜绝待机/曝光微变时的画面亮度乱跳；需要提前进高转换增益可在菜单手动启用正交 `动态范围增强 -> 锁高感 (HCG+1.3)`。

---

### 4. 电影级实时监看、零分裂硬件反挤压、0% CPU 3D LUT 与专业音频

- **富士原厂质感 `F-Log2C` 标牌 + 触屏可拖动零遮挡波形图**：
  - 废除旧版粗糙黄框，重绘 **96×26px 暗玻璃圆角细白边 + 14px 比例无衬线 `F-Log2C` 投影标牌**，右对齐紧贴波形图正上方 `(860, 520)`，随波形图拖动同步跟随（贴顶自动翻转至下方）。
  - `256×112` 实时亮度波形图 / RGB Parade / 矢量图默认停靠黄金零遮挡区 `(700, 552)`（距底部 ISO 栏 `y=672` 留白 `8px`，距右侧触控栏 `x=965` 留白 `9px`）；**在取景画面按住波形图即可 60Hz 跟手拖至屏幕任意安全区**（高亮琥珀框提示、绝不误触 Touch-AF、原厂关触屏时依然可单拖波形、双击复位），4 交换缓冲逐帧零残留擦除。
  - 默认 `监看红框波形 = 仅录制红框`：待机零浮窗遮挡，开录瞬亮 **12px 全包围红框**，停录即净。
- **Topaz XP4 `LCDC1 PIC1` 硬件 Q12 零分裂变形反挤压（`1.33X / 1.50X / 1.60X / 1.80X / 2.00X`）**：
  - 彻底弃用旧版导致上下屏分裂的 `LV S1` 裁切方案，直接接管 Topaz XP4 硬件显示器缩放寄存器 `PIC1_POS/SIZE/SCALE`（`0x15551000` / `0x18001000` / `0x20001000`）实现居中纯黑信箱 60Hz 无撕裂硬件反挤压；手动放大对焦时自动检测 `cur_sc != 0x10001000` 瞬时让行，关闭即幂等恢复全屏；并支持在视频模式下通过 `Fn` 键快速轮换倍率。
- **0% CPU 硬件 `16³` 12-bit 3D LUT 与仅监看 ARRI 14 分区伪色**：
  - 内置 `真实自然 (OPEN REAL)`、`反转片+ (CHROMA PRO)`、`暖调负片 (WARM NEG+)`、`OpenLog-14`、`ACEScct` 及流式读取 SD 卡 **`/LUTS/USER.CUBE`**；
  - `伪色曝光监看 (ARRI14)` 仅作用于硬件监看通道（60fps 零 CPU 占用），**录盘素材 100% 纯净无叠加**。
- **实时 `视频码率增强` (`BITRATE PRO`)**：电影设置第 1 页免重刷实时切换 `原厂 (400/200/100M)`、`480M/300M/200M (V60 默认)`、`600M/360M/240M (V90)`、`720M/420M/300M (V90)`，与 RAW `3M` 纳米代理零冲突。
- **WM8962 专业音频 DSP**：支持 `80Hz 低切`、`-1dB 防爆音限幅`、`低切+防爆+精细增益`、`右声道 -12dB 安全备份轨` 与 `右声道 SMPTE 12M 电影时间码 (LTC)`。
- **128 MiB 缩略图 DPB 机内回放 + `3.2K 60P` 满血回放零读错误 + 外录 4K 10-bit 4:2:2 `1.333×` 满幅 Open Gate**：保留原厂满血 `3×54 MiB = 162 MiB` 码流环并将 Live `VDECODE frame_buf[2]` 迁至互斥缩略图池 `0xB0000000`（`0` 重叠 `MasterMem 0x76D06000` 根治回放发绿），配合双机 Mali-V61 时钟门限 `3840→3072` 与 `find_frame_in_queue` 防雪崩修复，彻底解决 `3.2K 60P` `480M/600M/720M` 机内回放 `! READ ERROR`，并支持 `4:3 居中` HDMI 外录监看。

---

### 5. 全原生双语菜单（24 项零 NVRAM 菜单 + 3 组原生折叠 + 全触控 + 肩屏场记板）

自动检测机身语言标志 **`FONT_GB.FDL == 2`**（简体中文时渲染完整 GB2312 实测防截断中文，其他语言自动切回纯英文），支持点按 + 滑动 + 右侧滚动条 + 底栏 BACK 全菜单触控：

| 所在原厂菜单页 | 新增原生菜单项（中 / 英） | 可选档位摘要 |
| --- | --- | --- |
| **电影设置（第 1 页置顶 4 项）** | `录制格式 MOV/RAW` (`REC MOV / RAW`) | 22 档统一超采 MOV 与 12-bit RAW（见上表） |
| | `视频码率增强` (`BITRATE PRO`) | 原厂 / `480M (V60)` *(默认)* / `600M (V90)` / `720M (V90)` |
| | `动态范围增强` (`DR / DCG PRO`) | 自动 / `锁高感 HCG+1.3` / `锁低感 LCG+HL` / `硬件DR+` / `高感+DR+` / `双曝光 DOL-HDR` / `照片双增益 SW-DGO` |
| | `监看红框波形` (`CINEMA SCOPES`) | 关闭 / `仅红框` *(默认)* / `红框+波形(可触屏拖动)` / `RGB分量波形` / `色彩矢量图` / `全套示波器` |
| **电影设置（其余 5 项）** | `变形反挤压` (`ANAMORPHIC DESQ`) | 关闭 / `1.33X` / `1.50X` / `1.60X` / `1.80X` / `2.00X` |
| | `对焦性能增强` (`AF SUPER BOOST`) | 开启 *(默认)* / 原厂 |
| | `伪色曝光监看` (`FALSE COLOR LUT`) | 关闭 / `ARRI 14区伪色 (不进成片)` |
| | `180度快门锁` (`180 SHUTTER LOCK`) | 关闭 / `180° 自动 1/(2×FPS)`（仅开启时写入合法原厂快门码，彻底根除退回桌面变 1/4 bug） |
| | `HDMI居中监看` (`HDMI OG MONITOR`) | 原厂输出 / `4:3 居中` |
| **音频设置（+1 项）** | `专业音频处理` (`PRO AUDIO DSP`) | 原厂 / `80Hz低切` / `-1dB限幅` / `全增强` / `右声道-12dB安全轨` / `右声道SMPTE LTC` |
| **图像质量设置（+3 项，电影同步挂接 3D 调色）** | `3D调色引擎` (`3D LUT ENGINE`) | 原厂 / `真实自然` / `反转片+` / `暖调负片` / `OpenLog-14` / `ACEScct` / `SD /LUTS/USER.CUBE` |
| | `高画质压缩` (`PRO JPEG / RAW`) | 原厂 / `JPEG Q98` / `JPEG Q99` / `紧凑14位RAW` |
| | `清晰度加速` (`ASYNC CLARITY`) | `极速开 (取消存图黑屏)` / 原厂（`v14.4.1` 安全重构 `recbfIsResizeNeeded`，严格守卫 `op_kind!=0` 兼容连续显示，彻底根治黑屏死机与按键假死） |
| **AF/MF 设置（静态+电影同步 +2 项）** | `AI主体识别` (`AI SUBJECT CNN`) | 关闭 / `全主体` / `动物AI` / `鸟类AI` / `车辆AI` / `飞机火车`（内置 49,316 B INT8 CNN，支持 `/AI/SUBJECT.GSC` 覆盖） |
| | `手动合焦向导` (`MF FOCUS GUIDE`) | 关闭 / `三箭头中心梯度合焦变绿` |
| **拍摄设置（+4 项）** | `实时电子ND` (`LIVE ND FILTER`) | 关闭 / `ND2 (-1EV)` ~ `ND64 (-6EV, 64帧融合)` |
| | `实时渐变灰` (`LIVE GND FILTER`) | 关闭 / `柔GND2/4/8` / `硬GND4/8` |
| | `动态范围增强` (`DR / DCG PRO`) | 与电影页同步共享 7 档正交动态范围与双增益引擎 |
| | `12位高速连拍` (`12B HIGH BURST`) | 原厂 / `102MP 12-bit 8.7张/秒 (S02)` / `75MP 12-bit 11.9张/秒 (S03)` |
| **屏幕设置（+6 项）** | `界面主题配色` (`UI THEME PRO`) | 原厂黑 / `高级烟灰 (Smoked Slate)` / `星空夜视红 (Starlight Red)` |
| | `菜单全触控` (`TOUCH IN MENUS`) | `点按+滑动+右栏滚动` / `仅点按` / 关闭 |
| | `背屏刷新率` (`REAR LCD HZ`) | `50Hz` / `60Hz (PAL自动让行)` / `59.94Hz (NTSC同步)` |
| | `屏幕色彩校准` (`LCD COLOR PROF`) | 原厂 / `D65标准` / `户外高反差` / `5500K暖色` / `7500K冷色` / `电影柔和` |
| | `画幅遮罩参考` (`ASPECT MASK`) | 关闭 / `65:24 XPan` / `2.39:1` / `16:9` / `4:5` / `1:1` |
| | `肩屏专业模式` (`TOP SUB-LCD PRO`) | `智能` / `常驻电影场记板` / `双轴滚转俯仰水平仪` / `关机专属铭牌` / 原厂 |
| **3 组原生折叠注入** | 胶片模拟（静态 + 全部 5 张电影表 + Q 菜单） | 满配版含 `REALA ACE` + `FORTE CHROME` + `OPEN REAL / CHROMA PRO / WARM NEG+ / USER .CUBE` |
| | `DRIVE` 驱动模式 | 折叠注入 `LIVE ND`、`LIVE GND` |
| | `人脸/人眼识别` | 折叠注入 `动物AI`、`鸟类AI`、`车辆AI`、`全主体` |

---

### 6. 四层对焦超级融合 + 真实训练 INT8 主体识别 CNN + 全栈速度优化

- **四层对焦融合**：① 6× 核心 SIMD `TSK_CHASE` 追焦 FFT；② 3× 真机 CDAF 加速与 Mode 4/5 动态 `can_use_pdaf()` 安全网（4K/拍照满血 PDAF，OG 12-bit Mode 5 录时激活 240 线满幅 PDAF，OG 10-bit Mode 4 走稳定高速 CDAF）；③ 36 窗 + 缺眼 40 窗补搜 + 快速重采样 + 12 树整数排序器 + Core 3 PDAF 越界防宕守卫；④ **`v15.0.0` 重构非人类 AI 主体识别闭环**：嵌入式重训多尺度 **49,316 B `GSC1` ARMv7 `SMLAD` INT8 6 类 CNN**（`CRC32 0x8b789122`，全画幅实拍精度 `96.0%` / IoU `0.851`），通过 `lcdc1_commit` TTBR0 实时发布 YYUV + 低优先级 `TSK_EYE` `rcv_mbx` 50ms 独立后台推理环（摆脱仅人脸唤醒死循环，空闲 ~0% CPU）+ 自动联动合法 `FACE ON (0)` 与 `face_get_result` 原生 AF 坐标注入（非人类模式自动屏蔽路人人脸）+ 右上角无遮挡 `AI:ANM/BRD/CAR/AIR/ALL` 状态胶囊与 4px 青色追踪框（进菜单/回放 0 残影擦除）。
- **全栈菜单与回放系统级提速（`v14.3 → v14.5.0`，0 冷启风险）**：
  - **10 项全执行链路深度清零（`v14.5.0`）**：修复 FHD/DCI-2K 50/59.94P 误劫持、回放 OSD 残留与音频空扫、HDMI 4:3 在拍照/菜单误挤压、DR Mode 5/6 跨模式串扰、正放+倒放统一 13 字防雪崩队列、LSRAW 残留标志位与异常关闭 DMA 排空、AI/MF/LiveND 残留状态及 Core 3 PDAF 曲线保护原地恢复；
  - **4 组 Stage-8F/8H 零冷启侵入加速（`v14.5.0`）**：Region 9 零 NEON/VFP 块拷贝/清零/FDL 16 色查表加速 + HYB2 Slot A 4B 钩子 Media-SIMD 色彩转换与零栈对数加速 + Mali-V61 `<3072px` 满频 PLL 解锁 + 方向键连发节拍收紧（`100/320ms` 菜单、`75/300ms` 回放）+ 无锁 TSK_UI 零压栈快拒与 15 周期回放返回；
  - **Topaz XP4 硬件模拟器实测延迟下降（`v14.4.1 → v14.5.0`）**：打开菜单 **`-19.6%`**（`432.5 → 347.6 ms`）、关闭菜单 **`-13.5%`**、主菜单滚动 **`-10.8%`**、18 档子菜单滚动 **`-11.7%`**、Tab 切换 **`-13.1%`**、3.2K 60P 720M 60 帧起播 **`-5.4%`**、102MP 照片连切 **`-8.4%`**、退出回放 **`-30.4%`**（`832.5 → 579.1 ms`）；
  - `USB3 DWC3 DCFG NUMP=15` 提速与 ZLP 精简。

---

## 二、实战拍摄与后期调色手册（实机踩坑总结）

### 1. F-Log2C 暗光降噪黄金法则（双原生 ISO 实测指南）
- **优先使用 `ISO 3200`，避开暗光 `ISO 1600`**：因为 F-Log2C 为保高光采用 `-3.00 EV` 测光，标称 `ISO 1250 / 1600` 实际传感器只跑在物理 `ISO 160 / 200`（IMX461 LCG 低转换增益区），再经 12.7× 暗部提亮后噪点反而明显；**切到标称 `ISO 3200`（物理 `ISO 400`）才正式进入 IMX461 第二原生 HCG 高转换增益区**，暗部往往比 ISO 1600 更纯净！
- **更低 ISO 强制低噪**：若光线允许较低 ISO 但暗部噪点偏明显，可直接在电影设置第 1 页开启 **`动态范围增强 → 锁高感 (HCG+1.3)`**，强行启用硬件高转换增益（约降低 2.5× 读出噪声）。
- **`<= 30P` 暗光打开原厂 `4K 帧间降噪`（4KTNR）**：固件已打通 Open Gate 与 F-Log2C 下的 `4KTNR`，固定机位或慢推拉镜头的暗部抑噪收益显著。
- **24P 追求极致低噪优先选 Mode 2（`4K全开门 12b低噪 MOV`）**：真机同场景实测 12-bit `T[6]` 比 10-bit `T[8]` 单靠传感器 ADC 即可再降约 **-30%** 暗部噪声，且自带 240 线满幅 PDAF。

### 2. DaVinci Resolve F-Log2C 调色还原
- 推荐 **Color Space Transform (CST)**：`Input Color Space = Fujifilm F-Gamut C`，`Input Gamma = Fujifilm F-Log2`，`Output = Rec.709 / Gamma 2.4`，开启 `Luminance Mapping / Tone Mapping`，**曝光偏移保持 `0.0 EV`** 即可准确还原（或直套富士官方 `F-Log2C_FGamutC_to_WDR_BT.709` LUT）。
- **“切档/开录闪一下灰片”属原厂现象**：开启机内「F-Log 辅助视图」时，机身重建显示 LUT 会闪现 1–2 帧原厂灰片；关闭辅助视图即可全程稳定灰片监看。

### 3. 机内 RAW 录制与 `frw2dng` 后期工作流
- **单张 V60 零丢帧推荐**：选 **`Mode 13 (2.3K全开门 12b 39M RAW)`**、**`Mode 14 (3K宽银幕 12b 39M RAW)`**（实测总写入 `~39.4 MB/s`，含 `3M` 纳米代理，锁定 `q=1` 零暗部断层）或新增 Full-44mm 无横向裁切 **`Mode 15 (4K宽幅XPAN 12b 45M RAW)`** / **`Mode 16 (4K 2.39宽幕 12b 51M RAW)`**（4–6 MiB 超级块 DMA）；两张 V60 插满双槽可直接开启 **`Mode 19 (4K全开门 12b 106M双RAW)`** 享受全幅 `3840×2880` 12-bit 零丢帧 RAID-0！
- **录 RAW 曝光建议**：RAW 记录传感器原始线性数据，建议切换至普通胶片模拟测光或主动向右曝光（**ETTR +1 ~ +2 EV**，看波形图高光不触顶），避免 F-Log2C 的 `-3 EV` 测光无谓压暗 RAW 信噪比。
- **转码 CinemaDNG + Gyroflow 增稳**：详见 [`tools/frw2dng/README.md`](tools/frw2dng/README.md)，单命令即可合并双卡 RAID-0、导出 16-bit/12-bit CinemaDNG 1.4+ 与 `gyro.gcsv`。

### 4. SD 卡准备与冷启动排障（实机 Stage 9 铁律）
1. 推荐使用 Windows 格式化为 **exFAT**（不要在存在文件系统位图损坏的卡上直接拷入启动文件——XP4 BootROM 遇到 exFAT 脏位图会静默 `ffinit_halt` 表现为通电黑屏不开机）。
2. 将所选档位的 **`FFINIT.BIN`** 与 **`FFBOOT.BIN`** 拷至 SD 卡根目录；建议先删除旧版再一次性拷入新文件，保证两文件连续存放（`extents=1`），拷完后执行安全弹出（或运行 `chkdsk X:` 确认无误）。
3. 正常拨动电源开关始终直接进入机内原厂固件；仅按住双键组合开机才进入 SD RAM 增强固件。

---

## 三、快速上手：预编译下载（推荐）与本地从零构建

### 方式 A：直接下载预编译 SD 固件包（推荐）

前往 [**GitHub Releases `v15.0.0`**](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v15.0.0) 按机型直接下载预编译 ZIP（均附 `SHA256SUMS.txt` 校验清单）：
- **GFX100 (`5.12`) 推荐主刷**：`GFX100-5.12-v15.0.0-apex-full-ra-v60-RECOMMENDED.zip`（含 RA+FC 满配，已根治 FC 拍照死机）或 `GFX100-5.12-v15.0.0-apex-v60-DEFAULT.zip`
- **GFX100S (`2.13`) 推荐主刷**：`GFX100S-2.13-v15.0.0-apex-full-ra-v60-RECOMMENDED.zip`（含 RA+FC 满配）、`GFX100S-2.13-v15.0.0-apex-v60-DEFAULT.zip` 或 `GFX100S-2.13-v15.0.0-apex-v60-hyb2-FASTBOOT.zip`（仅限机身 2.13 NOR，4–5 秒极速启动）
- **RAW 后处理工具**：`frw2dng-v15.0.0-win64-and-ai-tools.zip`（含 `frw2dng.exe`、源码、中文文档与双击 `GFX_RAW工作流工具.bat`）

解压后将 **`FFINIT.BIN`** 与 **`FFBOOT.BIN`** 放入干净的 exFAT SD 卡根目录，安全弹出后按住对应双键开机即可。

### 方式 B：从官方原厂 `.DAT` 本地复现构建（零第三方 Python 依赖）

> 本 Git 源码树遵循开源版权边界，**不提交**富士官方 `.DAT` 与二进制 `FFBOOT.BIN/FFINIT.BIN`（预编译包统一发布在 [Releases `v15.0.0`](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v15.0.0)）；你也可自行从富士官网下载对应原厂 `.DAT` 在本地几秒内 100% 字节级复现任意档位。

### 1. GFX100 (`5.12` / `GXUP0003.DAT`) 本地构建

```bash
cd gfx100
# 推荐满配版（含 REALA ACE + FORTE CHROME + 全部 v15.0.0 电影机/RAW/AI/UI 与提速优化）
python scripts/build.py --dat inputs/GXUP0003.DAT --profile gfx100-v14-apex-full-ra-v60

# 或纯净主力版（不含 RA/FC，默认档位）
python scripts/build.py --dat inputs/GXUP0003.DAT --profile gfx100-v14-apex-v60

# 运行 GFX100 独立防砖、Zero-Seg4 与 v15.0.0 单元测试（无需原厂 .DAT）
python -m unittest discover -s tests -v
```

### 2. GFX100S (`2.13` / `GXUP0004.DAT`) 本地构建

```bash
cd gfx100s
# 推荐满配版（通用 packed 布局，含 RA + FC + 全部 v15.0.0 功能与提速优化）
python scripts/build.py --dat inputs/GXUP0004.DAT --profile gfx100s-v14-apex-full-ra-v60

# 纯净主力版（通用 packed 布局，默认档位）
python scripts/build.py --dat inputs/GXUP0004.DAT --profile gfx100s-v14-apex-v60

# 仅限机身内置 2.13 NOR 的极速混合启动版（FFBOOT.BIN 仅 ~1.1 MB，约 4-5 秒开机，0 闪存写入）
python scripts/build.py --dat inputs/GXUP0004.DAT --profile gfx100s-v14-apex-v60 --layout hyb2

# 运行 GFX100S 独立防砖、Zero-Seg4、HYB2 与 v15.0.0 单元测试（无需原厂 .DAT）
python -m unittest discover -s tests -v
```

---

## 四、`v15.0.0 APEX LEAP` 全量验收门禁矩阵（100% PASS）

| 验收维度 | 覆盖范围 | 实测结果 |
| --- | --- | --- |
| **双机静态回归与防砖单测** | `test_gfx100.py` + `test_gfx100s.py` + `repro_v14_bugs.py`（含 GFX100 FC `0x012B0834=0x158C`、RA `r3=0`、`CPUKIZ`、Playback 3456、非人类 AI `TSK_EYE`/`face_get_result` 永久护栏） | **GFX100 15/15 + GFX100S 16/16 + 专项 18/18 ×2 PASS** |
| **Zero-Seg4 & R7→XN-R8 MMU 门禁** | 全部 6 个 `v14` Profile（含封禁 P0 HCG / R0-R1 / Early-R7 / SPI4 / turbo-arena / Seg3-4 BSS 核验） | **6/6 PASS**（0 违规字节、0 非预期重叠） |
| **ARMv7 Unicorn 双机全路径验证** | Gates `0..15`（含 22 档统一格式、`3.4K OG 50P` / `2K DCI 50P` / `FHD 50P`、Super-Block 双卡并发 + `ENC_START(0)` + `3M` 纳米代理 + `GX0001/OX0001`、44mm 宽幅 XPAN/Scope RAW、新电影感 DR+ 曲线、**Gate 14** 512-px `CPUKIZ`、**Gate 15** 非人类 AI `TSK_EYE` 50ms 环 + `face_get_result` AF 注入 + 路人屏蔽 + 回放零残影，与 `frw2dng v15` E2E） | **GFX100 & GFX100S 100% PASS** |
| **GFX100 5.12 RAW + FC + CPUKIZ 虚拟机** | `verify_gfx100_raw_vm.py` Suites `1..4`（LibRaw 精确虚拟硬件 LSRAW IP，全 44mm XPAN + 4K OG RAID-0 + 无损降级 + `frw2dng --batch --sd-b`） | **100% PASS**（`66.3M+` 像素 **0 mismatch**、`0` 录中清缓存、`5.04×` 多线程解码） |
| **GFX100 真机冷启动链（Stages 0..8H）** | 完整模拟 `FFINIT → FFBOOT → DDR → 0xA5A5A5A5` 脏 DRAM 冷启动（`v60` & `full-ra-v60`） | **Stages 0..8H 全绿**（`v60 = 35,987,456 B <= D1`、`full-ra-v60 = 36,220,928 B`、`FFINIT = 41,096 B`、`0` 冷启 BFS 命中） |
| **Topaz XP4 无头模拟器实录与回归** | ① 3 档新 50P 格式实录+回放：`3.4K OG 50P`（`400f`, 回放 `+56f err=0`）、`2K DCI 50P`（`200f`, `+63f err=0`）、`FHD 50P`（`150f`, `+66f err=0`）；② 非人类 AI 主体识别端到端：`5.96s` 开机、`ai_mode=2 (ANIMAL)`、`ai_model_ok=1` (`0x8b789122`)、无人类场景 `ai_frames_run=21→35(S1 AF)→44(回放恢复)`、`AI:ANM` 胶囊 `badge_px=0→275→0(回放零残影)`；③ 4 档 `3.2K 60P` 独跑回放（`720M..420M +242..246f err=0`）；④ 102MP 拍照连显+清晰度+实机 `CPUKIZ`（`2,073,195 B`）；⑤ 同场单轮性能对照 | **100% PASS**（`clean=True, crashes=[], JAVA_LEFT=0`） |
| **零上下文独立盲审检察官** | 独立核验全仓 `v15.0.0` 产物 SHA-256、8/8 发行包、6/6 工具、AI 实机链路修复与全套门禁复算 | **`v15.0.0 VERDICT: APPROVE`**（0 个 P0 / 0 个 P1） |

---

## 开源许可与致谢

本项目以 **GNU General Public License v2.0** 发布，详情见 [LICENSE](LICENSE) 与 [UPSTREAM.md](UPSTREAM.md)。
