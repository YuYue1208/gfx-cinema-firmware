# GFX100 (`5.12`) 模块资源总览

所有模块均为声明式原字节校验差分（`kind: "patches"` 或冻结差分 `records`），全部 C 编译模块均通过 `0 NEON / 0 VFP / 0 D16..D31 / 0 *UND*` 审计与 **Zero-Seg4** 零重叠门禁。

## `v14.4.1` 旗舰主力模块链（9 / 11 模块组合）

| 模块文件 | 职责与核心能力 | SDRAM 落址区间 |
| --- | --- | --- |
| `modules/gfx100-v8-og-dual-engine.json` | **`v14.4.1`** 双引擎 44×33 `3840×2880` Open Gate（10b 30p / 12b 25p + 240 线 PDAF）、128M Thumb DPB、恢复满血原厂 `3×54 MiB` 码流环 + `VDECODE fb[2]=0xB0000000` 零重叠 MasterMem + Thumb/Live V61 时钟门限 `3072 (0xC00)` + `find_frame_in_queue` 防雪崩守卫（根治 `3.2K 60P ! READ ERROR`）、外录 4K 10-bit 4:2:2 OG、动态 CDAF/PDAF 与 7 处 `#0x2B` 归一化 | 原厂高区洞穴（零低端内存） |
| `modules/gfx100-v8-flog2c-iq.json` | **`v14.4.1` 噪声与真彩 F-Gamut C 引擎**：`CCM[12]` + 官方 `FG_TO_FGC_Q10` + `ChromaMat`/Luma-Chroma 旁路、4 谓词真 `-3.00 EV` HLG-AE（ISO 1250）、F-Log2C 专属 2D YNR (`125%..162.5%`, cap `120`) 与抗颗粒锐化 (`-12.5%/-25%`) 且严格 `[r5/r6,#0x142]==1` 零拍照串扰、`geom[10]` (`T[15]`) 3.2K OG 60P 4px 底边安全余量、原厂 HCG `0x025851D8` 未改、NOR 双级防砖清洗 | 原厂高区洞穴 |
| `modules/gfx100-v10-highrate-50-60p.json` | 4K 16:9 & 44×33 OG `50.00P / 59.94P`（`RAW_WIN[10]`、`T1_4K60 0x6F/0x70`、`RECC` 原厂顶部偏移与 `(556,546)` 零顶部错位） | 原厂高区洞穴 |
| `modules/gfx100-v10-af-super-fusion.json` | 四层对焦超级融合（6× SIMD `TSK_CHASE` FFT + 3× CDAF + 36/40 窗眼搜 + 12 树排序器 + Core 3 PDAF 越界守卫） | 原厂高区洞穴 |
| `modules/gfx100-v13-native-ui-pro.json` / `...-ra.json` | **`v14.4.1` 原生双语 UI 引擎**：24 项零 NVRAM 菜单、第 1 页置顶单页 18 档 `录制格式 MOV/RAW`（全 7 档 RAW → 12b `T[6]` + Mode 5↔FPS 双向防呆）、自动 `FONT_GB.FDL` 简体中文/英文、3 组原生折叠（`-ra` 链式注入 `RA/FC` 全 9 张胶片表）、全菜单触控、22 枚 AA 图标、主题配色、60Hz 背屏、肩屏 5 模式场记板、图标光栅缓存与热路径提速 | `0x00F00000..0x00F1FFFF` + `V12_STATE @ 0x00F78000` |
| `modules/gfx100-v12-cinema-pro.json` | **`v14.4.1` 电影监视与音频引擎**：`LCDC1 PIC1` HW Q12 零分裂变形反挤压、触屏可拖动零遮挡波形图/RGB Parade/矢量图、原厂质感单色 `F-Log2C` 标牌、12px 瞬时红框、0% CPU `16³` 3D LUT + ARRI 14 分区伪色、WM8962 音频 DSP/安全轨/SMPTE LTC、128 帧 `TTBR0` 缓存与空闲音频跳过 | `0x00F40000..0x00F487FF` |
| `modules/gfx100-v13-lsraw-raid0.json` | **`v14.4.1` 硬件 LSRAW 与双卡 RAID-0 引擎**：真机 V60 校准 40M/62M/95M/106M/133M/无损档、`H0 (0x023CC24C)` & `H5 (0x023CC4FC)` 读取 `rec_params+0xA96` 双点硬拦截 50/60P & FHD RAW（不误拦待机 `s1_h`）、2 帧/tick DMAC 泵、8M 微代理与 `GYR1` 陀螺仪嵌入 | `0x00F30000..0x00F38FFF` + 环 `0x55000000` |
| `modules/gfx100-v13-ultra-formats.json` | **`v14.4.1` 统一格式遥测、实时 `BITRATE PRO`、`3200×2400` OG 50/60P 动态分辨率与正交 7 档 `DR / DCG PRO` + 计算摄影超集**（12b 连拍、Live ND/GND、SW DGO、Pro JPEG、异步清晰度） | `0x00F50000..0x00F5FFFF` |
| `modules/gfx100-v12-subject-ai-cnn.json` | 49,316 B 真实训练 `GSC1` 6 类主体 ARMv7 `SMLAD` INT8 CNN（支持 `/AI/SUBJECT.GSC` 覆盖，菜单打开时短路省 13.5ms）+ 三箭头 MF 合焦向导 | `0x01028000..0x01055FFF` |
| `modules/gfx100-ra.*` / `modules/gfx100-fc.*` | GFX100 5.12 `REALA ACE` 与 `FORTE CHROME` 胶片模拟完整移植（与 `-ra` 变体零冲突链式挂接） | 原厂兼容区 |

## 历史版本与辅助文件

- `modules/gfx100-v8-cinema-osd.json` / `gfx100-br-720m-v90.json` / `gfx100-v10-*` / `gfx100-v11-*` / `gfx100-v12-*`：供历史兼容 Profile（`v9.3.0 / v10 / v11 / v12`）按需复现使用；注意 **`v14` 系列已退役 `v10-sys-turbo`（Stage 8F 冷启动零干扰硬锁）与静态 `br-720m-v90`（已被实时 `BITRATE PRO` 取代）**。
- `boot/packed-stage.bin`：256 字节 ARM 紧凑还原引导代码。
