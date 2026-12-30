# GFX Cinema Firmware (`v14.4.1`) — Fujifilm GFX100 (5.12) & GFX100S (2.13)

非破坏性 SD 卡 RAM 启动（**Non-destructive SD RAM Boot**）中画幅电影机固件增强套件：把 **Fujifilm GFX100 (5.12)** 与 **Fujifilm GFX100S (2.13)** 升级为支持 **44×33 全片门 Open Gate 24/25/30/50/60P、机内硬件 12-bit LSRAW 压缩/无损双卡 RAID-0 内录 RAW、真彩 F-Gamut C / 真 -3.00 EV F-Log2C、0% CPU 硬件 16³ 3D LUT 与 ARRI 14 分区伪色、无分裂硬件变形反挤压、触屏可拖动波形图、全菜单双语（简体中文/英文）与全触控、四层超级对焦 + INT8 主体识别 CNN、正交 7 档动态范围/DCG 增强与专业音频 DSP** 的完整电影机系统。

> **安全边界**：全程 **0 字节刷写机内 NOR/Flash、0 字节非法写入 BKUP NVRAM**，断电正常开机或拔出 SD 卡即 **100% 瞬间恢复原厂固件**；全部 C 编译模块严格遵循 Topaz XP4 Cortex-A7 纯整数规则（**0 NEON、0 VFP、0 D16..D31、0 `*UND*`**）与 **Zero-Seg4 零干扰冷启动架构**。

> [!CAUTION]
> **严禁跨机型混用 SD 卡文件！**
> - **`gfx100/`** 仅适用于 **Fujifilm GFX100（目标固件 `5.12` / `GXUP0003.DAT`，兼容机身 5.00/5.12 NOR）**
> - **`gfx100s/`** 仅适用于 **Fujifilm GFX100S（目标固件 `2.13` / `GXUP0004.DAT`）**
> - 两个机型目录完全独立隔离，构建脚本内置 **`DAT SHA-256` + 机型配方 + 模块原字节核验** 三重防砖硬锁，任何错配均直接拒绝构建。

---

## 目录导航 / Quick Navigation

| 机型 / 模块 | 原厂基线 | 独立目录与详细手册 | 预编译固件包（GitHub Releases） | 开机触发组合键 | 推荐主力 Profile |
| --- | --- | --- | --- | --- | --- |
| **Fujifilm GFX100** | `5.12` (`GXUP0003.DAT`) | [`gfx100/README.md`](gfx100/README.md) | [**`GFX100-5.12-v14.4.1-*`**](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v14.4.1) | 按住 **后拨轮向内 + `AF-ON`**（或 `Fn1`）开机，亮屏后松手 | `gfx100-v14-apex-full-ra-v60` *(满配含 RA/FC)*<br>`gfx100-v14-apex-v60` *(纯净主力)* |
| **Fujifilm GFX100S** | `2.13` (`GXUP0004.DAT`) | [`gfx100s/README.md`](gfx100s/README.md) | [**`GFX100S-2.13-v14.4.1-*`**](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v14.4.1) | 按住 **后拨轮向内 + `AF-ON`** 开机，尾部绿灯闪亮/亮屏后松手 | `gfx100s-v14-apex-full-ra-v60` *(满配含 RA/FC)*<br>`gfx100s-v14-apex-v60` *(支持 `packed` 与 `<1.1 MB` `hyb2` 极速启动)* |
| **RAW 转码工具** | 零依赖 C11 / Win64 | [`tools/frw2dng/README.md`](tools/frw2dng/README.md) | [**`frw2dng-v14.4.1-win64-and-ai-tools.zip`**](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v14.4.1) | `frw2dng.exe G50000A.FRW ./out_dng` | `LSRAW-V14` → CinemaDNG 1.4+ & Gyroflow `.gcsv` |
| **版本演进日志** | `v9.0.0 → v14.4.1` | [`CHANGELOG.md`](CHANGELOG.md) | — | — | 完整工程架构与缺陷根治记录 |
| **开源致谢与许可** | GPL-2.0 | [`UPSTREAM.md`](UPSTREAM.md) / [`LICENSE`](LICENSE) | — | — | 上游项目来源与版权边界 |

---

## 一、`v14.4.1` 旗舰能力全景

### 1. 单页整合 18 档 `录制格式 MOV/RAW`（电影设置第 1 页置顶）

彻底告别分散在多个菜单页的繁琐切换——在 **`电影设置` 第 1 页** 第一行自定义入口 **`录制格式 MOV/RAW`（`REC MOV / RAW`）** 中，一页即可直选所有超采 MOV 与 12-bit 机内 RAW 规格，底层自动联动传感器读出模式、帧率、画幅、码率与 RAW 引擎，并带 **全自动防呆互斥保护**：

| 序号 | 简体中文菜单 | 英文菜单 | 实际分辨率与画幅 | 传感器读出 / ADC / 对焦 | 目标码率 / 存储策略 | 推荐 SD 卡 | RAW 兼容 |
| :---: | --- | --- | --- | --- | --- | --- | :---: |
| `0` | `原厂手动 (动画模式) MOV` | `Manual (Stock) MOV` | 跟随原厂 `动画模式` | 原厂直通（自动关闭 RAW） | 跟随 `视频码率增强` | V60+ | 关 RAW |
| `1` | `4K全开门 24P 10b MOV` | `4K OG 24P OS 10b MOV` | `3840×2880` 4:3 全片门 | IMX461 10-bit `T[8]` 全幅超采 + CDAF | 最高 480M (V60) / 720M (V90) | V60+ | MOV |
| `2` | `4K全开门 12b低噪 MOV` | `4K OG 24P OS 12b MOV` | `3840×2880` 4:3 全片门 | **IMX461 12-bit `T[6]` + 240 线 PDAF**（暗部降噪 **-30%**） | 最高 480M (V60) / 720M (V90) | V60+ | MOV |
| `3` | `4K全开门 25P 10b MOV` | `4K OG 25P OS 10b MOV` | `3840×2880` 4:3 全片门 | IMX461 10-bit `T[8]` 全幅超采 + CDAF | 最高 480M (V60) / 720M (V90) | V60+ | MOV |
| `4` | `4K全开门 30P 10b MOV` | `4K OG 30P OS 10b MOV` | `3840×2880` 4:3 全片门 | IMX461 10-bit `T[8]` 全幅超采 + CDAF | 最高 480M (V60) / 720M (V90) | V60+ | MOV |
| `5` | `3.2K全开门 50P 仅MOV` | `3.2K OG 50P MOV Only` | `3200×2400` 4:3 全片门 | IMX461 `T[15]` 1456L (`16.14ms` 果冻，已修底边噪斑) | 最高 480M / 720M (`460.3 Mpx/s`) | V60+ | **硬拦截** |
| `6` | `3.2K全开门 60P 仅MOV` | `3.2K OG 60P MOV Only` | `3200×2400` 4:3 全片门 | IMX461 `T[15]` 1456L (`16.14ms` 果冻，已修底边噪斑) | 最高 480M / 720M (`460.3 Mpx/s`) | V60+ | **硬拦截** |
| `7` | `4K 16:9 24P 超采 MOV` | `4K 16:9 24P OS MOV` | `3840×2160` 16:9 | 原厂 4K 24P 超采 + 满血 PDAF | 跟随 `视频码率增强` | V60+ | MOV |
| `8` | `4K 16:9 30P 超采 MOV` | `4K 16:9 30P OS MOV` | `3840×2160` 16:9 | 原厂 4K 30P 超采 + 满血 PDAF | 跟随 `视频码率增强` | V60+ | MOV |
| `9` | `4K 16:9 60P 仅MOV` | `4K 16:9 60P MOV Only` | `3840×2160` 16:9 | IMX461 `T[14]` 1108L + `T1 0x6F/0x70` 零错位 | 最高 480M / 720M | V60+ | **硬拦截** |
| `10` | `DCI 4K 24P 超采 MOV` | `DCI 4K 24P OS MOV` | `4096×2160` 17:9 | 原厂 DCI 4K 24P 超采 + 满血 PDAF | 跟随 `视频码率增强` | V60+ | MOV |
| `11` | **`2.3K全开门 12b 40M RAW`** | `2.3K OG 12b 40MB/s RAW` | `2304×1728` 4:3（3 条带） | **12-bit `T[6]` + 240 线 PDAF**（23.98/24P） | `~39 MB/s` RAW (`b=1880 q=1`) + `8M` 代理 ≈ **40 MB/s** | **单张 V60 零丢帧** | **12b RAW** |
| `12` | **`3K宽银幕 12b 40M RAW`** | `3K 2.37 12b 40MB/s RAW` | `3072×1296` 2.37:1（4 条带） | **12-bit `T[6]` + 240 线 PDAF**（23.98/24P） | `~39 MB/s` RAW (`b=1880 q=1`) + `8M` 代理 ≈ **40 MB/s** | **单张 V60 零丢帧** | **12b RAW** |
| `13` | `3K全开门 12b 62M RAW` | `3K OG 12b 62MB/s RAW` | `3072×2304` 4:3（4 条带） | **12-bit `T[6]` + 240 线 PDAF**（23.98/24P） | `~62 MB/s` RAW (`b=1681`) + `8M` 代理 | 高速单 V60 / V90 | **12b RAW** |
| `14` | `4K全开门 12b 95M RAW` | `4K OG 12b 95MB/s RAW` | `3840×2880` 4:3（5 条带） | **12-bit `T[6]` + 240 线 PDAF**（23.98/24P） | `~95 MB/s` RAW + `8M` 代理 | 单张 V90 | **12b RAW** |
| `15` | **`4K全开门 12b 106M双RAW`** | `4K OG 12b 106M 2SD RAW` | `3840×2880` 4:3（5 条带） | **12-bit `T[6]` + 240 线 PDAF**（23.98/24P） | **双卡 RAID-0** `~106 MB/s` (`b=1840`, ~53 MB/s/卡) + `8M` 代理 | **2×V60 零丢帧** | **双卡 RAW** |
| `16` | `4K全开门 12b 133M双RAW` | `4K OG 12b 133M 2SD RAW` | `3840×2880` 4:3（5 条带） | **12-bit `T[6]` + 240 线 PDAF**（23.98/24P） | **双卡 RAID-0** `~133 MB/s` (`b=2304` 4.00 bpp 原厂压缩质量) | **2×V90** | **双卡 RAW** |
| `17` | `4K全开门 12b 无损双RAW` | `4K OG 12b Lossless 2SD` | `3840×2880` 4:3（5 条带） | **12-bit `T[6]` + 240 线 PDAF**（23.98/24P） | **双卡 RAID-0 硬件无损** (`lossless=1`，缺 B 卡自动安全降级单卡有损) | **2×V90** | **无损 RAW** |

> **为什么 50P/60P 与 FHD 硬件级禁止录制 RAW？**
> - 3.2K OG 50/60P（`T[15]`）与 4K 60P（`T[14]`）使用传感器 **2:1 垂直跳行抽采**，裸 Bayer 画面纵向已被压扁 2 倍且带宽超过 `122 MB/s`（实机测试单 V60 掉帧率高达 81.2%）。
> - `v14.4.1` 在开录入口 `v11_on_movie_open`（写入诊断码 `diag_err=0xC0`、不建 `.FRW`）与码率钩子 `v11_cap_proxy_kbps`（保持全码率 MOV 不降 8M 代理）两处同时读取原厂目标高度 `rec_params+0xA96`（绝不误读 60fps 待机时的 `s1_h=1468/1105`）与 `fps_idx >= 4`，从底层杜绝非法 RAW 录制；同时在原生菜单实现 **Mode 5（12-bit）↔ 帧率（`>=25P`）双向自动护栏**（选 12b 自动归 24P，切 `>=25P` 自动归 10b）。

---

### 2. 机内硬件 `LSRAW` 压缩/无损 RAW 与双卡 RAID-0 架构（`v11 → v14.4.1`）

- **零 CPU 占用驱动 Topaz XP4 独立硬件压缩引擎（`0xFFFA2000`）**：直接从 34-bit AXI `RAW_POOL` 截取全高 16-bit Bayer RAW，借用录影期完全闲置的 102MP 静态拍照缓存池 `RECMR ch[6]`（`0x55000000`, `8 × 8 MiB = 64 MiB` 乱序环形缓冲）并通过原生 `RAW_POOL` bit-6 引用计数防撕裂，**2 帧/tick DMAC 泵**消除 SDHC 写入空隙。
- **双 UHS-II 控制器并行条带 RAID-0**：在模式 `15/16/17` 下同时开启卡槽 A 与卡槽 B 两路独立异步 DMA 通道，偶数帧写入 `A:\G5xxxxA.FRW`、奇数帧写入 `B:\G5xxxxB.FRW`，单剪辑摘要写入 `A:\O5xxxx.BIN`（含 IEEE CRC32 校验与掉帧/写入遥测），若 B 卡未插入则自动无感降级为单卡 `A:\G5xxxx.FRW` 防宕机。
- **真机 V60 卡速标定与精确 5 条带裁切**：依据真机 UHS-II V60 实测持续写入 `40.9–44.1 MB/s` 校准 `576 B/bpp` 码控模型（硬底限 `budget >= 1600` 根除 `q_base=255` 竖纹，单卡 40M 档锁 `b=1880 q=1` 消除 `q=2` 暗部色阶断层）；全幅 OG RAW 采用精确 5 条带 `3840×2880 (sx=24, sy=12)` 裁除无效第 6 填充条带与 16px 黑边，节省 `8.4 MB/s` 带宽。
- **同步 8 Mbps 微代理 + 逐帧 `GYR1` 陀螺仪日志**：录 RAW 同时自动生成 `X:\DCIM\...\DSCFxxxx.MOV`（8 Mbps 微代理，含完整音轨、时间码与机内快速回放），且每帧 `128 B` `FR2F` 帧头均嵌入实时三轴陀螺仪数据，配套零依赖工具 [`tools/frw2dng/frw2dng.exe`](tools/frw2dng/README.md) 一键转出 **Sony IMX461 色彩标定 CinemaDNG 1.4+（OB 自动黑电平校准 `BlackLevel=254`）+ Gyroflow `gyro.gcsv`**。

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
- **实时 `视频码率增强` (`BITRATE PRO`)**：电影设置第 1 页免重刷实时切换 `原厂 (400/200/100M)`、`480M/300M/200M (V60 默认)`、`600M/360M/240M (V90)`、`720M/420M/300M (V90)`，与 RAW 8M 微代理零冲突。
- **WM8962 专业音频 DSP**：支持 `80Hz 低切`、`-1dB 防爆音限幅`、`低切+防爆+精细增益`、`右声道 -12dB 安全备份轨` 与 `右声道 SMPTE 12M 电影时间码 (LTC)`。
- **128 MiB 缩略图 DPB 机内回放 + `3.2K 60P` 满血回放零读错误 + 外录 4K 10-bit 4:2:2 `1.333×` 满幅 Open Gate**：保留原厂满血 `3×54 MiB = 162 MiB` 码流环并将 Live `VDECODE frame_buf[2]` 迁至互斥缩略图池 `0xB0000000`（`0` 重叠 `MasterMem 0x76D06000` 根治回放发绿），配合双机 Mali-V61 时钟门限 `3840→3072` 与 `find_frame_in_queue` 防雪崩修复，彻底解决 `3.2K 60P` `480M/600M/720M` 机内回放 `! READ ERROR`，并支持 `4:3 居中` HDMI 外录监看。

---

### 5. 全原生双语菜单（24 项零 NVRAM 菜单 + 3 组原生折叠 + 全触控 + 肩屏场记板）

自动检测机身语言标志 **`FONT_GB.FDL == 2`**（简体中文时渲染完整 GB2312 实测防截断中文，其他语言自动切回纯英文），支持点按 + 滑动 + 右侧滚动条 + 底栏 BACK 全菜单触控：

| 所在原厂菜单页 | 新增原生菜单项（中 / 英） | 可选档位摘要 |
| --- | --- | --- |
| **电影设置（第 1 页置顶 4 项）** | `录制格式 MOV/RAW` (`REC MOV / RAW`) | 18 档统一超采 MOV 与 12-bit RAW（见上表） |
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

- **四层对焦融合**：① 6× 核心 SIMD `TSK_CHASE` 追焦 FFT；② 3× 真机 CDAF 加速与 Mode 4/5 动态 `can_use_pdaf()` 安全网（4K/拍照满血 PDAF，OG 12-bit Mode 5 录时激活 240 线满幅 PDAF，OG 10-bit Mode 4 走稳定高速 CDAF）；③ 36 窗 + 缺眼 40 窗补搜 + 快速重采样 + 12 树整数排序器 + Core 3 PDAF 越界防宕守卫；④ 嵌入式 **49,316 B 真实训练 `GSC1` ARMv7 `SMLAD` INT8 6 类主体识别 CNN**（逐帧 YYUV 推理，菜单打开时自动短路省去 13.5ms 延迟）。
- **全栈交互与执行流畅度优化（`v14.3 → v14.4.1`）**：
  - `录制格式 MOV/RAW` 差量提交 + 纯 RAM 同步，根除三连 `MOVIE_REFRESH(0)` 约 750ms ISP 重启卡顿；
  - `v12_hook_lcdc1_commit` 顶部 `MENU_OPEN_FLAG` 12 周期瞬时短路、128 帧 `TTBR0` 页表缓存、MF 向导脏跳过、F-Log2C 稳态零写入、空闲音频 VU 跳过；
  - UI 无符号单减法区间判断、中文 `\x1F` 单遍扫描、原厂英文快速通道、1 项图标光栅缓存与折叠位单字快路径；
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
- **单张 V60 零丢帧推荐**：选 **`Mode 11 (2.3K全开门 12b 40M RAW)`** 或 **`Mode 12 (3K宽银幕 12b 40M RAW)`**，实测总写入 `~40.3 MB/s`（含 8M 代理），精准匹配 UHS-II V60 卡（`41–44 MB/s` 实测持续写入）并锁定 `q=1` 零暗部断层；两张 V60 插满双槽可直接开启 **`Mode 15 (4K全开门 12b 106M双RAW)`** 享受全幅 `3840×2880` 12-bit 零丢帧 RAID-0！
- **录 RAW 曝光建议**：RAW 记录传感器原始线性数据，建议切换至普通胶片模拟测光或主动向右曝光（**ETTR +1 ~ +2 EV**，看波形图高光不触顶），避免 F-Log2C 的 `-3 EV` 测光无谓压暗 RAW 信噪比。
- **转码 CinemaDNG + Gyroflow 增稳**：详见 [`tools/frw2dng/README.md`](tools/frw2dng/README.md)，单命令即可合并双卡 RAID-0、导出 16-bit/12-bit CinemaDNG 1.4+ 与 `gyro.gcsv`。

### 4. SD 卡准备与冷启动排障（实机 Stage 9 铁律）
1. 推荐使用 Windows 格式化为 **exFAT**（不要在存在文件系统位图损坏的卡上直接拷入启动文件——XP4 BootROM 遇到 exFAT 脏位图会静默 `ffinit_halt` 表现为通电黑屏不开机）。
2. 将所选档位的 **`FFINIT.BIN`** 与 **`FFBOOT.BIN`** 拷至 SD 卡根目录；建议先删除旧版再一次性拷入新文件，保证两文件连续存放（`extents=1`），拷完后执行安全弹出（或运行 `chkdsk X:` 确认无误）。
3. 正常拨动电源开关始终直接进入机内原厂固件；仅按住双键组合开机才进入 SD RAM 增强固件。

---

## 三、快速上手：预编译下载（推荐）与本地从零构建

### 方式 A：直接下载预编译 SD 固件包（推荐）

前往 [**GitHub Releases `v14.4.1`**](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v14.4.1) 按机型直接下载预编译 ZIP（均附 `SHA256SUMS.txt` 校验清单）：
- **GFX100 (`5.12`) 推荐主刷**：`GFX100-5.12-v14.4.1-apex-full-ra-v60-RECOMMENDED.zip`（含 RA+FC 满配）或 `GFX100-5.12-v14.4.1-apex-v60-DEFAULT.zip`
- **GFX100S (`2.13`) 推荐主刷**：`GFX100S-2.13-v14.4.1-apex-full-ra-v60-RECOMMENDED.zip`（含 RA+FC 满配）、`GFX100S-2.13-v14.4.1-apex-v60-DEFAULT.zip` 或 `GFX100S-2.13-v14.4.1-apex-v60-hyb2-FASTBOOT.zip`（仅限机身 2.13 NOR，4–5 秒极速启动）
- **RAW 后处理工具**：`frw2dng-v14.4.1-win64-and-ai-tools.zip`

解压后将 **`FFINIT.BIN`** 与 **`FFBOOT.BIN`** 放入干净的 exFAT SD 卡根目录，安全弹出后按住对应双键开机即可。

### 方式 B：从官方原厂 `.DAT` 本地复现构建（零第三方 Python 依赖）

> 本 Git 源码树遵循开源版权边界，**不提交**富士官方 `.DAT` 与二进制 `FFBOOT.BIN/FFINIT.BIN`（预编译包统一发布在 [Releases `v14.4.1`](https://github.com/YuYue1208/gfx-cinema-firmware/releases/tag/v14.4.1)）；你也可自行从富士官网下载对应原厂 `.DAT` 在本地几秒内 100% 字节级复现任意档位。

### 1. GFX100 (`5.12` / `GXUP0003.DAT`) 本地构建

```bash
cd gfx100
# 推荐满配版（含 REALA ACE + FORTE CHROME + 全部 v14.4.1 电影机/RAW/AI/UI 功能）
python scripts/build.py --dat inputs/GXUP0003.DAT --profile gfx100-v14-apex-full-ra-v60

# 或纯净主力版（不含 RA/FC，默认档位）
python scripts/build.py --dat inputs/GXUP0003.DAT --profile gfx100-v14-apex-v60

# 运行 GFX100 独立防砖、Zero-Seg4 与 v14.4.1 单元测试（无需原厂 .DAT）
python -m unittest discover -s tests -v
```

### 2. GFX100S (`2.13` / `GXUP0004.DAT`) 本地构建

```bash
cd gfx100s
# 推荐满配版（通用 packed 布局，含 RA + FC + 全部 v14.4.1 功能）
python scripts/build.py --dat inputs/GXUP0004.DAT --profile gfx100s-v14-apex-full-ra-v60

# 纯净主力版（通用 packed 布局，默认档位）
python scripts/build.py --dat inputs/GXUP0004.DAT --profile gfx100s-v14-apex-v60

# 仅限机身内置 2.13 NOR 的极速混合启动版（FFBOOT.BIN 仅 ~1.1 MB，约 4-5 秒开机，0 闪存写入）
python scripts/build.py --dat inputs/GXUP0004.DAT --profile gfx100s-v14-apex-v60 --layout hyb2

# 运行 GFX100S 独立防砖、Zero-Seg4、HYB2 与 v14.4.1 单元测试（无需原厂 .DAT）
python -m unittest discover -s tests -v
```

---

## 四、`v14.4.1` 全量验收门禁矩阵（11/11 PASS）

| 验收维度 | 覆盖范围 | 实测结果 |
| --- | --- | --- |
| **双机静态回归与防砖单测** | `test_gfx100.py` + `test_gfx100s.py` + `repro_v14_bugs.py` | **GFX100 12/12 + GFX100S 11/11 + 专项 15/15+15/15 PASS** |
| **Zero-Seg4 & R7→XN-R8 MMU 门禁** | 全部 6 个 `v14` Profile（含封禁 P0 HCG / R0-R1 / Early-R7 / SPI4 / Seg3-4 BSS 核验） | **6/6 PASS**（0 违规字节、0 非预期重叠） |
| **ARMv7 Unicorn 双机全路径验证** | Gates `0..12`（含 **Gate 12A** `find_frame_in_queue` 6/6 单帧防雪崩、**Gate 12B** `v13_hook_clarity_resize` 8/8 `op_kind!=0` 连续显示守卫 + `<=64px` 裁切、待机 `s1_h=1468/1105` 允许 24P RAW、50/60P & FHD 硬拦截、Mode 5↔FPS 双向防呆、102MP 拍照/HLG 零串扰 `11E`、`frw2dng` RAID-0 & DOL-HDR） | **GFX100 & GFX100S 100% PASS** |
| **GFX100 真机冷启动链（Stages 0..8H）** | 完整模拟 `FFINIT → FFBOOT → DDR → 0xA5A5A5A5` 脏 DRAM 冷启动（`v60` & `full-ra-v60`） | **Stages 0..8H 全绿**（0 脏字节残留、`FFINIT = 41,096 B`） |
| **Bug #1 & Bug #2 专项无头硬件模拟器矩阵** | ① 重建生产模块回放 `720M/600M/480M/420M` 4 档 `3.2K 60P`（`+187..+213` 帧、`err=0`、视觉审计 0 `! READ ERROR` / 0 发绿）；② 静态拍照全矩阵（`IMAGE DISP.=OFF` 连拍 2×102MP JPG + `CONTINUOUS` 正常彩色 `[OK] NEXT` 连续显示 + `CLARITY=+2` & `CONTINUOUS` 与纯原厂 2.13 逐字节一致 + 菜单完全存活） | **100% PASS**（`clean=True, crashes=[], JAVA_LEFT=0`） |
| **Topaz XP4 硬件模拟器无头压测（Phase 1）** | 3× 冷启动（`7.08–7.52s`）+ 10× 菜单压测 + 5 支实录 `.MOV`（`4K60 / 3.2K OG60 / 4K OG24` + 双 RAW 代理）+ 从真实待机 `s1_h=1468` 开录 12b RAID-0（`38/38 b=1840`）与 12b 单 V60 40M（`38/38 b=1880`）+ `frw2dng` 解码 `crc_fail=0` + `BITRATE PRO` & `DR/DCG PRO` 实时切换 | **100% PASS**（`0` 丢帧、`0` 崩、无残留进程） |
| **Topaz XP4 硬件模拟器无头压测（Phase 2）** | 默认 `SCOPES=1` 待机/录红框/停录清理 + 原厂单色 `F-Log2C` 标牌 `(860,520)` + 波形图拖动 `(120,140)` 零残影 + `PIC1` HW Q12 1.33X (`13/13 <=5px`) & 1.50X (`10/11 <=1px`) 零分裂反挤压 + 实时切换简体中文 `FONT_GB.FDL 5→2` + 切回原厂 2.13 NVRAM 冷恢复 (`5.94s`) | **100% PASS** |
| **视觉排版与成片帧抽检** | 8 张新鲜中英文菜单、波形拖动、F-Log2C 标牌、1.33X 反挤压及 3.2K OG 60P 第 0 帧底边检查 | **`VISUAL_AUDIT_VERDICT: PASS`**（底边 20 行零噪斑、零截断） |
| **零上下文独立盲审检察官** | 独立复核 52/52 产物 SHA-256、双机原厂偏移与 ARMv7 反汇编、全 RAM `0xB0000000` 冲突扫描、8 个打包文件字节校验与全套测试重跑 | **`v14.4.1 VERDICT: APPROVE`**（0 阻塞、0 回归） |

---

## 开源许可与致谢

本项目以 **GNU General Public License v2.0** 发布，详情见 [LICENSE](LICENSE) 与 [UPSTREAM.md](UPSTREAM.md)。
