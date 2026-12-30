# GFX100 (`5.12`) 模块资源总览

所有模块均为声明式原字节校验差分（`kind: "patches"` 或冻结差分 `records`），全部编译模块均通过 `0 NEON / 0 D16..D31 / 0 *UND*` 与 **Zero-Seg4** 零重叠门禁（全部 `v11–v15` 非 VFP 任务 C 模块严格 `0 VFP`，仅 `v10-af-super-fusion` 在原厂 VFPv4-D16 `TSK_CHASE` 任务内合法使用 `D0..D15` 寄存器）。

## `v15.0.0 APEX LEAP` 旗舰主力模块链（9 / 11 模块组合）

| 模块文件 | 职责与核心能力 | SDRAM 落址区间 |
| --- | --- | --- |
| `modules/gfx100-v8-og-dual-engine.json` | **`v15.0.0`** 双引擎 44×33 `3840×2880` Open Gate（10b 30p / 12b 25p + 240 线 PDAF）、**Playback Table A/B 补入 `(3456, 2592)` 解锁 `3.4K OG 50P` 原生机内回放（0 额外页）**、128M Thumb DPB、满血原厂 `3×54 MiB` 码流环 + `VDECODE fb[2]=0xB0000000` 零重叠 MasterMem + Thumb/Live V61 时钟门限 `3072` & `<3072px` 满频 PLL 解锁 + 统一 13 字正倒放 `find_frame_in_queue` 防雪崩守卫、外录 OG、动态 CDAF/PDAF | 原厂高区洞穴（零低端内存） |
| `modules/gfx100-v8-flog2c-iq.json` | **`v15.0.0` 噪声与真彩 F-Gamut C 引擎**：`CCM[12]` + 官方 `FG_TO_FGC_Q10` + `ChromaMat`/Luma-Chroma 旁路、4 谓词真 `-3.00 EV` HLG-AE（ISO 1250）、F-Log2C 专属 2D YNR (`125%..162.5%`, cap `120`) 与抗颗粒锐化 (`-12.5%/-25%`) 且严格 `[r5/r6,#0x142]==1` 零拍照串扰、`geom[10]` (`T[15]`) 3.2K/3.4K OG 50/60P 4px 底边安全余量、原厂 HCG `0x025851D8` 未改、NOR 双级防砖清洗 | 原厂高区洞穴 |
| `modules/gfx100-v10-highrate-50-60p.json` | **`v15.0.0`** 4K 16:9 & 44×33 OG `50.00P / 59.94P`（`mode_norm` 严格限定 4K/OG 保留原厂 FHD/DCI-2K 50/59.94P、`RAW_WIN[10]`、`T1_4K60 0x6F/0x70`、`RECC` 原厂顶部偏移与 `(556,546)` 零顶部错位） | 原厂高区洞穴 |
| `modules/gfx100-v10-af-super-fusion.json` | 四层对焦超级融合（6× SIMD `TSK_CHASE` FFT + 3× CDAF + 36/40 窗眼搜 + 12 树排序器） | 原厂高区洞穴 |
| `modules/gfx100-v13-native-ui-pro.json` / `...-ra.json` | **`v15.0.0` 原生双语 UI 引擎**：单页 **22 档 `录制格式 MOV/RAW`**（含 `3.4K OG 50P` / `2K DCI 50P` / `FHD 50P` / 2 档 Full-44mm 宽幅 RAW）+ 零压栈 `v12_tramp_menu_get` + 4× 展开 `v12_hook_ascii_to_u16` + Region 9 零 NEON/VFP `dt_memset`/`dt_memcpy`/`fdl_gray16_to_abgr` 加速 + 32 字方向键连发提速 + 24 项零 NVRAM 菜单 + 自动 `FONT_GB.FDL` 简体中文/英文 + 3 组原生折叠（`-ra` 链式注入 `RA/FC`） | `0x00F00000..0x00F1FFFF` + `V12_STATE @ 0x00F78000` |
| `modules/gfx100-v12-cinema-pro.json` | **`v15.0.0` 电影监视与音频引擎**（无损缩减至 `23,511 B <= 6 页`）：回放 `ui_m==3` 严格零残影门控 + 15 周期回放极速返回 + AI 框稳态零写 + HDMI OG 居中 Movie+LV+MenuClosed+Z-flag 守卫 + 音频 LV-only 扫描 + `LCDC1 PIC1` HW Q12 零分裂变形反挤压 + 触屏可拖动波形图 + 原厂质感 `F-Log2C` 标牌 + 0% CPU 3D LUT / ARRI14 伪色 | `0x00F40000..0x00F487FF` |
| `modules/gfx100-v13-lsraw-raid0.json` | **`v15.0.0` 超级块硬件 LSRAW 与双卡 RAID-0 引擎**（无损缩减至 `12,238 B <= 3 页`）：4–6 MiB 多帧合并超级块 DMA + `LSRAW_ENC_START(&desc,0)` 去全缓存清刷 + `3M` 纳米代理 + 环占空自适应反压 CBR (`>=1600`) + 逐帧实时 ISO/快门/一代机 WB + 独立 `GX0001/OX0001` 命名 + 44mm 宽幅 XPAN/2.39 RAW + `FN_CLR_FLG_MASK` / DMA 排空防错 | `0x00F30000..0x00F38FFF` + 环 `0x55000000` |
| `modules/gfx100-v13-ultra-formats.json` | **`v15.0.0` 统一格式、安全清晰度与热路径加速引擎**：`3456×2592 50P` / `3200×2400 60P` + 后冷启 Region-8 512-px ARMv7 `LDMIA+ORR+CLZ` `CPUKIZ` 缺陷扫描器 + 电影感高光软肩 DR+ 曲线 + 实时 `sv_x10/hcg` 遥测 + DR Mode 5/6 跨模式隔离 + 4B 钩子 `yycbcr422_to_abgr8888` / `ev_log2_*` / Core 3 `pdaf_curve_guard` + 安全 `recbfIsResizeNeeded` 兼容连续显示 + 实时 `BITRATE PRO` | `0x00F50000..0x00F5FFFF` |
| `modules/gfx100-v12-subject-ai-cnn.json` | **`v15.0.0`** 49,316 B 真实训练 `GSC1` 6 类主体 ARMv7 `SMLAD` INT8 CNN（菜单打开与回放 `ui_mode!=3` 双重短路 + 禁用时清零 `mf_phase_valid`/`ai_det_count`）+ 三箭头 MF 合焦向导 | `0x01028000..0x01055FFF` |
| `modules/gfx100-ra.*` / `modules/gfx100-fc.*` | **`v15.0.0`** GFX100 5.12 `REALA ACE` 与 `FORTE CHROME` 完整移植（已根治 FC 拍照死机 `0x012B0834=0x158C` 与 RA 3 处 `r3=0` 破坏 + 26 处重定位指针） | 原厂兼容区 |

## 历史版本与辅助文件

- `modules/gfx100-v8-cinema-osd.json` / `gfx100-br-720m-v90.json` / `gfx100-v10-*` / `gfx100-v11-*` / `gfx100-v12-*`：供历史兼容 Profile（`v9.3.0 / v10 / v11 / v12`）按需复现使用；注意 **`v14` 系列已退役 `v10-sys-turbo`（Stage 8F 冷启动零干扰硬锁）与静态 `br-720m-v90`（已被实时 `BITRATE PRO` 取代）**。
- `boot/packed-stage.bin`：256 字节 ARM 紧凑还原引导代码。
