# GFX100S (`2.13`) 模块资源与差分来源总览

所有 `v14.5.0` 模块均为声明式原字节校验差分（`kind: "patches"`），全部 C 编译模块均通过 `0 NEON / 0 VFP / 0 D16..D31 / 0 *UND*` 审计、**Zero-Seg4** 零重叠门禁，且同时兼容通用 `packed` 与 `<1.1 MB` `HYB2` 混合 NOR 启动。

## `v14.5.0` 旗舰主力模块链（9 / 11 模块组合）

| 模块文件 | 职责与核心能力 | SDRAM 落址区间 |
| --- | --- | --- |
| `modules/gfx100s-v9-og-dual-engine.json` | **`v14.5.0`** 双引擎 44×33 `3840×2880` Open Gate（10b 30p / 12b 25p + 240 线 PDAF）、128M Thumb DPB、恢复满血原厂 `3×54 MiB` 码流环 + `VDECODE fb[2]=0xB0000000` 零重叠 MasterMem + Thumb/Live V61 时钟门限 `3072` & `<3072px` 满频 PLL 解锁 + 统一 13 字正倒放 `find_frame_in_queue` 防雪崩守卫（NOP 死倒放分支）、外录 OG、动态 CDAF/PDAF | 原厂高区洞穴（零低端内存） |
| `modules/gfx100s-v9-flog2c-iq.json` | **`v14.4.0` 噪声与真彩 F-Gamut C 引擎**：`CCM[12]` + 官方 `FG_TO_FGC_Q10` + `ChromaMat`/Luma-Chroma 旁路、4 谓词真 `-3.00 EV` HLG-AE（ISO 1250 + C1..C6 转盘）、F-Log2C 专属 2D YNR (`125%..162.5%`, cap `120`) 与抗颗粒锐化 (`-12.5%/-25%`) 且严格 `[r5/r6,#0x142]==1` 零拍照串扰、`geom[10]` (`T[15]`) 3.2K OG 60P 4px 底边安全余量、原厂 HCG `0x024F69A4` 未改、NOR 双级防砖清洗 | 原厂高区洞穴 |
| `modules/gfx100s-v10-highrate-50-60p.json` | **`v14.5.0`** 4K 16:9 & 44×33 OG `50.00P / 59.94P`（`mode_norm` 严格限定 4K/OG 保留原厂 FHD/DCI-2K 50/59.94P、`RAW_WIN[10]`、`T1_4K60 0x6F/0x70`、`RECC` 原厂顶部偏移与 `(556,546)` 零顶部错位） | 原厂高区洞穴 |
| `modules/gfx100s-v10-af-super-fusion.json` | 四层对焦超级融合（6× SIMD `TSK_CHASE` FFT + 3× CDAF + 36/40 窗眼搜 + 12 树排序器） | 原厂高区洞穴 |
| `modules/gfx100s-v13-native-ui-pro.json` / `...-ra.json` | **`v14.5.0` 原生双语 UI 引擎**：Region 9 零 NEON/VFP `dt_memset`/`dt_memcpy`/`fdl_gray16_to_abgr` 加速 + 32 字方向键连发提速 + 无锁 TSK_UI 零压栈快拒 + 回放触摸/肩屏快路径 + 24 项零 NVRAM 菜单 + 单页 18 档 `录制格式 MOV/RAW` + 自动 `FONT_GB.FDL` 简体中文/英文 + 3 组原生折叠（`-ra` 链式注入 `RA/FC`）+ 菜单提交清零 AI/MF/LiveND 状态 | `0x00EA0000..0x00EBFFFF` + `V12_STATE @ 0x00F18000` |
| `modules/gfx100s-v12-cinema-pro.json` | **`v14.5.0` 电影监视与音频引擎**：回放 `ui_m==3` 严格零残影门控 + 15 周期回放极速返回 + AI 框稳态零写 + 移除死钩子 `lcdc1_pic0` + HDMI OG 居中 Movie+LV+MenuClosed+Z-flag 守卫 + 音频 LV-only 扫描 + `LCDC1 PIC1` HW Q12 零分裂变形反挤压 + 触屏可拖动波形图 + 原厂质感 `F-Log2C` 标牌 + 0% CPU 3D LUT / ARRI14 伪色 | `0x00EE0000..0x00EE87FF` |
| `modules/gfx100s-v13-lsraw-raid0.json` | **`v14.5.0` 硬件 LSRAW 与双卡 RAID-0 引擎**：全部同步 FS/LSRAW 调用前 `FN_CLR_FLG_MASK` 清除残留标志 + `io_fatal` 仍排空在途 `fs_inflight_a/b` DMA 再安全关 fd + 真机 V60 校准档 + 50/60P & FHD 硬拦截 + 2 帧/tick DMAC 泵 + 8M 微代理与 `GYR1` 陀螺仪 | `0x00ED0000..0x00ED8FFF` + 环 `0x55000000` |
| `modules/gfx100s-v13-ultra-formats.json` | **`v14.5.0` 统一格式、安全清晰度与热路径加速引擎**（严格位于 `HYB2 SLOT_A < 0x00F00000`）：DR Mode 5/6 跨模式隔离 + 4B 钩子 `yycbcr422_to_abgr8888` (Media-SIMD) / `ev_log2_*` / Core 3 `pdaf_curve_guard` 恢复 + 安全 `recbfIsResizeNeeded` 兼容连续显示 + 实时 `BITRATE PRO` + `3200×2400` OG 50/60P + 正交 7 档 `DR / DCG PRO` | `0x00EF0000..0x00EFFFFF` |
| `modules/gfx100s-v12-subject-ai-cnn.json` | **`v14.5.0`** 49,316 B 真实训练 `GSC1` 6 类主体 ARMv7 `SMLAD` INT8 CNN（菜单打开与回放 `ui_mode!=3` 双重短路 + 禁用时清零 `mf_phase_valid`/`ai_det_count`）+ 三箭头 MF 合焦向导 | `0x00FC8000..0x00FF5FFF` |

## 基础胶片模拟、眼搜索与引导资源

| 路径 | 内容 | 来源 |
| --- | --- | --- |
| `modules/ra.bin`、`ra.json` | RA 核心、图文资源、肩屏与接点差分 | 已验收 RA＋FC v3 |
| `modules/fc.bin`、`fc.json` | FC 核心、图文资源与多屏分派差分 | 已验收 RA＋FC v3 |
| `modules/eye.bin`、`eye.json` | 眼搜索优化、36 窗补搜、区域排序与诊断差分 | 独立眼搜索优化 v1 |
| `modules/assembly.json` | 60 份可重汇编 ARM 源码地址与长度映射 | 原厂对比 |
| `boot/packed-stage.bin` | 256 字节 ARM 紧凑还原引导代码与空表头 | `src/loader/packed_stage.S` |

> 历史模块 `gfx100s-v9-cinema-osd.json` / `gfx100s-br-720m-v90.json` / `gfx100s-v10-*` / `gfx100s-v11-*` / `gfx100s-v12-*` 保留供历史 Profile 复现；`v14` 系列已退役 `v10-sys-turbo` 与静态 `br-720m-v90`。更多上游历史细节见 [功能与测试状态](../docs/功能与测试状态.md)。
