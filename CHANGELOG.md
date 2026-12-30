# Changelog — GFX Cinema Firmware (GFX100 5.12 & GFX100S 2.13)

本文件记录从 `v9.0.0` 到 `v15.0.0 APEX LEAP` 的关键架构跃升、实机故障根治与验收里程碑。

---

## `v15.0.0 APEX LEAP`（2026-12-31）— GFX100 FC 拍照死机根治 + 超级块 RAW 引擎 + `frw2dng v15` 一代机真实色彩矩阵 + `3.4K OG 50P` / `2K/FHD 50P` + 非人类 AI 主体识别 AF 注入 + `CPUKIZ` 提速

### 0. 彻底根治非人类 AI 主体识别无反应（动物/鸟类/车辆/飞机轨/全主体，双机同步）
- **根因 1（任务唤醒死循环）**：旧版钩子位于仅检测到人脸时才唤醒的 `TSK_EYE` 入口（`0x02625394` 100 / `0x025A8ED4` 100S），拍摄猫狗/鸟类/车辆时 `ai_frames_run == 0` 永不执行。现改在 `lcdc1_commit` 发布经 TTBR0 校验的实时 YYUV 平面，并在低优先级 `TSK_EYE` `rcv_mbx` 调用点（`0x0261E2AC` 100 / `0x025A1DEC` 100S）建立内部 `50ms` 定时推理环（空闲 `250ms` 休眠 ~0% CPU，绝不向原厂泄露 `E_TMOUT`），配 6 帧时域保持与 `5/8` EMA 防抖平滑。
- **根因 2（缺少原生 AF 坐标注入与状态提示）**：经 `AF/MF -> AI主体识别` 或原厂折叠 `人脸/人眼识别 (0x20..0x23)` 开启非人类 AI 时自动启用合法原厂 `FACE ON (0)`（关闭自动恢复），在 `face_get_result` 统一出口（`0x026302E4` 100 / `0x025B3E24` 100S）将锁定的动物/鸟类/车辆/飞机坐标直接注入 `out_210B` 原生 AF 引擎（非人类专属模式 `2..5` 自动屏蔽路人人脸，全主体模式 `1` 保留人眼兜底）；背屏最右上角纯净黑边 `(w-92, 18)` 实时显示 `AI:ANM/BRD/CAR/AIR/ALL` 状态胶囊与加粗 4px 青色追踪框（进菜单/回放自动 4 缓冲零残影擦除）。
- **根因 3（全画幅实拍域偏移）**：重训多尺度 49,316 B INT8 `SUBJECT.GSC`（`CRC32 0x8b789122`, `default_obj_q=6`，320k 场景覆盖全画幅特写 + 中景 + 散焦模糊 + 34 类硬负样本），全画幅实拍精度 `96.0%`、召回 `63.2%`（16Hz+6 帧保持下 300ms 锁定率 >99%）、IoU `0.851`、中景精度 `97.6%` / 召回 `74.6%`。
- **双机全链与硬件模拟器实测**：`repro_v14_bugs.py` 升级至 **18/18 × 2**、Unicorn 升级至 **Gates 0..15**，Topaz XP4 无头模拟器实测无人类场景下 `ai_mode=2`、`ai_model_ok=1`、`lv_yyuv_va=0x89998000 (1024×576/2560)`、`ai_frames_run=21→35(S1 AF)→44(回放恢复)`、`badge_px=0(关)→275(开)→0(回放零残影)`、`clean=True, crashes=[]`。

### 1. P0 GFX100 `FORTE CHROME (FC)` 静态拍照死机与 `RA` 指针全链根治
- **`BUG-150-GFX100-FC-STILL-CRASH`（P0）**：根治 GFX100 在静态拍照模式使用 `FORTE CHROME` 拍完照立即卡死并报「关闭电源再开启」故障——定位原厂肩屏查表越界 `0x012B0834`（`0x158B → 0x158C`），同步修复 `gfx100-ra.bin` 3 处 `r3` 零值破坏（`0x008B2908`/`0x008B2A48`/`0x008B2AC8`）及 26 处重定位指针，并在 `test_gfx100.py` 与 `repro_v14_bugs.py` 写入永久防回归门禁。

### 2. 超越上游的机内 RAW 超级块直写引擎 + `frw2dng v15.0.0` 全链路重构
- **4–6 MiB 多帧合并超级块 DMA + 零全缓存清刷**：在 `0x55000000..0x59000000` 64 MiB 环内合并 2–4 帧连续 `FR2F v1.5` 帧为单次 4–6 MiB SDHC RU 突发写入；调用双机 ROM 验证的 `LSRAW_ENC_START(&desc, 0u)`（`dmb sy` 替代 24×/s 全 CPU L1+L2 Cache 清刷）；伴生代理压缩至 **`3 Mbps` 纳米代理**（`-62.5%` SD 寻道开销）；引入 **环占用自适应反压码控 CBR**（硬底限 `>= 1600` 杜绝 `q=255` 竖纹）；逐帧写入实时 **ISO、快门微秒、一代机标定白平衡 Q16** 与 **独立 FAT 8.3 命名 `GX0001.FRW`/`GX0001A+B.FRW`/`OX0001.BIN`**。
- **2 档全新 Full-44mm 无横向裁切单 V60 宽幅 RAW**：新增 `Mode 15: 4K 宽幅 XPAN 65:24 (3840×1428, ~45 MB/s)` 与 `Mode 16: 4K 2.39:1 宽幕 (3840×1608, ~51 MB/s)`。
- **`tools/frw2dng v15.0.0` 一代机真实色彩与工作流全面跃升**：
  - 采纳并特别致谢 [`Riho-He/open-gfx100ii`](https://github.com/Riho-He/open-gfx100ii) / `fraw-tool` 指正，为一代机 GFX100 / GFX100S 全面换回 **LibRaw/Adobe D65 真实 `ColorMatrix1`（`16212, -8423, -1583, -4336, 12583, 1937, -195, 726, 6199 / 10000`）与 Gen-1 D65 `AsShotNeutral`**（二代机双矩阵严格仅用于 `--model gfx100ii` / `model_id == 102`）；
  - 新增多核并行解码（`--threads N`，8 线程实测 **`5.04×` 提速**、1T==8T 逐字节一致）、`--batch` SD 卡全自动扫描（同时兼容 `GXxxxx` 与旧版 `G5xxxx` 及跨盘 `--sd-b`）、实时 ExifIFD（`ExposureTime`/`ISOSpeedRatings`/`RecommendedExposureIndex`）、SMPTE 12M `TimeCodes`、`--wb` 预设 + `auto-gray`、`--denoise-fpn`、自动标定 16-bit 线性三次 Hermite `--dol-hdr`、中英双语 CLI 进度条与一键 Windows 启动器 **`tools/frw2dng/GFX_RAW工作流工具.bat`**。

### 3. 22 档统一 `录制格式 MOV/RAW`：`3.4K OG 50P`（+16.6% 像素含机内回放）+ `2K DCI / FHD 50P 超采`
- **`3.4K OG 50P (3456×2592 @ 50.00P)`**：像素数较 3.2K (`3200×2400`) 提升 **`+16.6%`**（`447.9 Mpx/s` 稳在 Mali-V61 460.8 Mpx/s 物理天花板内），并利用 `og-dual-engine` 尾部 72 B 零洞零页代价向双机 **Playback Table A/B** 追加 `(3456, 2592)` 条目，在 Topaz XP4 硬件模拟器上实录 400 帧（499 MB, `v61Err=0`）并实现 **原生机内回放 56 帧零错**！
- **`2K DCI 50P OS (2048×1080)` & `FHD 50P OS (1920×1080)`**：均在 Topaz XP4 硬件模拟器上实录 150–200 帧并机内回放 63–66 帧零错通过；同时记录第一代 IMX461 物理边界（`2.8K 100p` 因 100fps 行数上限不可行）。

### 4. 系统提速、动态范围曲线升级、2 页无损体积回收与 GFX100 RAW 虚拟机
- **后冷启 Region-8 512-px ARMv7 `LDMIA+ORR+CLZ` `CPUKIZ` 缺陷像素扫描器**（`0x02339BDC` 100 / `0x022AA5A4` 100S）、零压栈 `v12_tramp_menu_get`、4× 展开 `v12_hook_ascii_to_u16`、电影感高光滚落 F-Log2C/HLG DR+ 曲线（`6511→7121` 暗部提亮 + 18% 中灰 `4811` 锁死 + `-5.5%` 高光软肩）及实时 `v15_live_sv_x10`/`v15_live_hcg_state` 遥测。
- **2 页（`8,192 B`）无损体积回收**：合并 `v12_cinema_pro.c` 重复遮幅渲染函数（含 AI 状态胶囊后仍严守 `24,249 B <= 6 页`）与去重 `v13_lsraw_rec.c` 双通道逻辑（`12,238 B <= 3 页`），将 GFX100 `v60` `FFBOOT.BIN` 精准压回 Stage 8F D1 红线内（`35,987,456 B <= 35,987,456 B`）。
- **全新 GFX100 5.12 平台 RAW + Still/FC + CPUKIZ 虚拟机 (`verify_gfx100_raw_vm.py`)**：内置 LibRaw 精确虚拟硬件 LSRAW IP，全 4 套套件 100% PASS（66.3M+ 解码像素 **0 mismatch**）。

---

## `v14.5.0`（2026-12-30）— 全执行链路 10 项 Bug 深度清零 + 菜单与回放系统级提速（GFX100 5.12 & GFX100S 2.13）

### 1. 全执行链路 10 项实证 Bug 修复（双机同步）
- **`BUG-145-FHD60-HIJACK`（P0）**：`v10-highrate-50-60p` 的 `mode_norm` 补丁（`0x024049DC` 100 / `0x02375AB4` 100S）严格限定 `*(rec_cfg+0x94)!=0 && *(rec_cfg+0x9B)==0x0D`，根治对原厂 FHD 16:9 / DCI-2K 50P (`0x71`) 与 59.94P (`0x6F/0x70`) 的误劫持。
- **`BUG-145-PB-OSD-BLEED`（P0）**：`v12-cinema-pro` 全叠加层（2.39:1 遮幅/MF 标尺/AI 框/F-Log2C 标牌/红框/波形）严格加装 `ui_m==3` 实时取景门控 + 切入回放 4 缓冲零残留擦除 + 15 周期回放极速返回，并移除死钩子 `lcdc1_pic0` (`0x012CEB78`/`0x0126950C`)。
- **`BUG-145-HDMI-MENU-STILL-SQUISH`（P1）**：`v12_hdmi_og_should_center` 联合门控 Movie + LV (`ui_m==3`) + MenuClosed + `v12_is_og43_active`（内联汇编准确读取 CPSR Z-flag），彻底杜绝 HDMI 4:3 居中在拍照、回放或菜单界面误挤压画面。
- **`BUG-145-DR-MODE-CROSS`（P1）**：`v13_hook_imx461_hcg` 强制 DR/DCG Mode 5（12-bit 视频高宽容）仅视频生效、Mode 6（14-bit DGO）仅静态拍照生效，彻底隔离跨模式 IMX461 HCG 串扰。
- **`BUG-145-RW-AVALANCHE`（P0）**：双机 `find_frame_in_queue` 升级统一 13 字正放+倒放防雪崩补丁（`0x043E91E8..9218`/`0x0437B3E0..B410`）并 NOP 遗留死倒放分支（`0x043E91C4`/`0x0437B3BC` → `0xE320F000`），同步消除 Stage 8 mid-patch branch。
- **`BUG-145-LSRAW-STALE-FLG` & `BUG-145-LSRAW-CLOSE-DMA-RACE`（P0）**：`v13_lsraw_rec.c` 在每次 `FS_OPEN/CLOSE/WRITE`、`LSRAW_OPEN/ENC_START` 前执行 `FN_CLR_FLG_MASK` 清除残留 RTOS 事件标志；`v11_on_movie_close` 在 `io_fatal` 时仅停止新踢、仍先排空在途 `fs_inflight_a/b` DMA 再关闭 fd 且跳过摘要写入。
- **`BUG-145-AUDIO-PB-SCAN` & `BUG-145-AI-MF-LND-STALE-STATE`（P1）**：音频 VU 扫描严格限定 `menu_open==0 && ui_mode==3`；菜单关闭 AI/MF/LiveND 时显式清零残留状态，`v12-subject-ai-cnn` 在回放模式（`ui_mode!=3`）提前短路并清零 `mf_phase_valid`/`ai_det_count`。
- **`BUG-145-PDAF-GUARD-RESTORE`（P0）**：在 `v13-ultra-formats`（HYB2 Slot A `<0x00F00000` 内）通过 4B `b` 跳板原地恢复 Core 3 `v145_tramp_pdaf_curve_guard`（`0x025D4188`/`0x0254650C`），零冷启动副作用。

### 2. 菜单与回放系统级提速（4 组 Stage-8F/8H 零冷启侵入加速）
- **`SPEED-1A/1B`（零 NEON / 零 VFP 热路径加速）**：Region 9 纯整数 `ldmia/stmia` `dt_memset`/`dt_memcpy` 与 16 色 FDL 查表 `fdl_gray16_to_abgr`；Slot A 内 4B 钩子 `yycbcr422_to_abgr8888`（ARMv7 Media-SIMD `smuad/usat` ~3.6×）、`ev_log2_pow2_div` 与零压栈 `ev_log2_u32`（`clz`）。
- **`SPEED-2`（Mali-V61 满频 PLL 解锁）**：双机 `<3072px` Live 与 Thumb 解码分支 `0x33A00003 → 0x33A00000`。
- **`SPEED-3`（方向键连发节拍收紧）**：32 字内联收紧 `UI_REPEAT_NORMAL` (`250/1000ms → 100/320ms`) 与 `UI_REPEAT_PLAY` (`200/600ms → 75/300ms`)。
- **`SPEED-4A..E`（全栈快路径减负）**：无锁 TSK_UI `ring_prop_mask`、零压栈内联 ASM 快拒、回放触摸/肩屏快路径、Mode 1 静态胶囊缓存、15 周期回放返回与 AI 框稳态零写入。
- **Topaz XP4 无头模拟器实测提速（`v14.4.1 → v14.5.0`，`err=0, clean=True`）**：打开菜单 **`-19.6%`**（`432.5 → 347.6 ms`）、关闭菜单 **`-13.5%`**（`393.7 → 340.4 ms`）、主菜单滚动 **`-10.8%`**、18 档子菜单滚动 **`-11.7%`**、Tab 切换 **`-13.1%`**、进入回放 **`-4.6%`**、3.2K 60P 720M 60 帧起播 **`-5.4%`**、102MP 照片连切 **`-8.4%`**、退出回放 **`-30.4%`**（`832.5 → 579.1 ms`）。

### 3. 全链路验收与盲审
- `repro_v14_bugs.py` **16/16 ×2**、`test_gfx100.py` **15/15**、`test_gfx100s.py` **16/16**、`Zero-Seg4` **6/6**、双机 Unicorn **Gates 0..13**、`Bootchain Stages 0..8H`、4 档 3.2K 60P 独跑回放（`+234..+240` 帧 `err=0`）、静态拍照矩阵 3/3 与独立零上下文盲审检察官 **`VERDICT: APPROVE`**（0 个 P0/P1）。

---

## `v14.4.1`（2026-12-30）— `3.2K 60P` 增强档位回放零读错误 + 静态拍照「取消存图黑屏 / 连续显示」安全重构双热修

### 1. 根治 `3.2K 60P` 增强码率档位（`480M/600M/720M`）机内回放 `! READ ERROR`
- **恢复满血原厂 `3×54 MiB = 162 MiB` 码流环 + `frame_buf[2] = 0xB0000000`**：移除旧版为避开 `MasterMem` 而缩减码流环的全部 20 处补丁，100% 恢复原厂 162 MiB 码流环彻底杜绝高码率 60P 码流饥饿；同时将 `frame_buf[2]`（`26 MiB`）迁至单 Mali-V61 互斥的缩略图内部池 `0xB0000000..0xB1A00000`（`0` 重叠 `MasterMem 0x76D06000` 与 `Task 0x8F 0xA9800000`，兼顾零发绿与满血码流环）。
- **双机 Thumb + Live Mali-V61 时钟宽度门限降至 `3072 (0xC00)`**：将原厂 `3840 (0xF00)` 门限改为 `3072 (0xC00)`（GFX100 `@0x043BD994`/`0x043E4B58`、GFX100S `@0x0434FAAC`/`0x04376D50`），确保 `3200×2400 @ 59.94P` 始终运行在满速 4K60 硬件解码时钟而非 FHD 降频档。
- **`find_frame_in_queue` 原地 10 指令防雪崩修复**：GFX100 `@0x043E91F0` / GFX100S `@0x0437B3E8` 增加 `queue[1].ptr ([r4, #0x88]) != NULL` 判空守卫——仅当队列已备妥下一帧时才丢弃过期帧；当队列仅剩唯一帧时立即返回 `1` 正常上屏并清零超时计数，根除连续丢帧雪崩触发 121-VSYNC `! READ ERROR`。

### 2. 根治静态拍照「取消存图黑屏（`ASYNC CLARITY`）」黑屏死机与按键假死
- **安全重构 `recbfIsResizeNeeded(ctx, yc, op_kind)`（双机 `v13_ultra_formats.c` + `v12_stills_computational.c`）**：彻底废除旧版在开启 `ASYNC CLARITY = 0 (FAST)` 时无条件返回 `0` 跳过一切缩放的 2 指令钩子（该钩子误跳过了 `op_kind != 0` 的连续显示/机内回看与缩略图流程，导致开「连续显示」直接黑屏死机、关「连续显示」按键全失效 + SD 灯常闪假死）。
- **完整双机原厂偏移守卫（纯整数，0 NEON / 0 VFP）**：先调原厂 `resize_needed_core`（`0x02383224` / `0x022F3C80`），严格门控 **`op_kind != 0u`**（绝不跳过连续显示/回看/缩略图）、`mode == 25`、`flags & 0x400` 及 M/S 缩小，仅对 `op_kind == 0u` L 尺寸精确 1:1 或 `<=64px` 居中超扫做安全省略。

### 3. 全链路双机验收
- 无头硬件模拟器实证 `720M/600M/480M/420M` 4 档 `3.2K 60P` 回放零 `! READ ERROR`；静态拍照三场景矩阵（`IMAGE DISP.=OFF` 连拍、`IMAGE DISP.=CONTINUOUS` 正常彩色 `[OK] NEXT` 连续显示、`CLARITY=+2` + `CONTINUOUS` 菜单完全响应）全绿；双机 Unicorn 新增 **Gate 12A/12B**、`repro 15/15 ×2`、`unittest 12/12 + 11/11`、`Zero-Seg4 6/6`、`Bootchain Stages 0..8H` 与独立零上下文盲审检察官 **`VERDICT: APPROVE`**。

---

## `v14.4.0`（2026-12-27）— 噪声体系重构、12-bit RAW 全面升级、格式互斥矩阵与全链路提速

### 噪声与画质升级
- **F-Log2C 专设 2D 降噪与抗颗粒锐化**：在 `gfx100-v8-flog2c-iq` / `gfx100s-v9-flog2c-iq` 为 F-Log2C 启用专属 ISO 分段 2D YNR（`125% / 137.5% / 150% / 162.5%`，50/60P 追加 `+12.5%`，上限 `120`）及全画幅抗颗粒锐化回撤（`-12.5% / -25%`）；非 F-Log2C OG 取消低 ISO 降噪削减并在 DR400 ISO 1600 与 50/60P 加强 `+12.5%`。
- **严格 `[r5/r6, #0x142] == 1` 帧级隔离**：三处 F-Log2C 桩函数均验证实时 ISP 帧 F-Log 标志，确保持久化电影 `PITEM=11` 对 **102MP 静态拍照、HLG 与胶片模拟 0 串扰**；同时严格保持原厂 IMX461 HCG 迟滞地址（`0x025851D8` / `0x024F69A4`）为原厂 `0xE0840000`，杜绝亮度跳变。
- **3.2K OG 50/60P 底边 45× 亮噪斑根治**：双机 `geom[10]`（`T[15]` `@0x027D7154` / `0x0275B850`）收紧垂直有效窗口 4px（`act_y: 32→36`, `act_h: 1456→1448`），实录验证消除行 2399 越界亮噪。
- **全部 7 档 24P RAW 统一升级 12-bit `T[6]` + 240 线 PDAF**：由 10-bit `T[8]` 切至 12-bit `T[6]`（`MOVIE_MODE=5`，同场景暗部噪声实测再降 **-30%**）；并基于真机 V60 实测写入 `41–44 MB/s` 重新标定全套 7 档 RAW（单 V60 零丢帧 `q=1` 40M 档：`2304×1728` & `3072×1296` 2.37:1；单 V90 62M/95M；双卡 RAID-0 106M `b=1840` / 133M `b=2304` / 无损）。

### 格式与 RAW 兼容互斥矩阵
- **H0/H5 双点硬拦截非法 RAW 组合**：`v11_is_raw_compat(rec_params)` 读取原厂目标高度 `rec_params+0xA96`（绝不误读 60fps 待机态 `s1_h=1468/1105`）与 `fps_idx >= 4`，对 **50P/60P 跳采与 FHD** 在 `v11_on_movie_open`（`diag_err=0xC0`）和 `v11_cap_proxy_kbps`（不降 8M 代理）双点硬拦截。
- **Mode 5（12-bit）↔ 帧率双向防呆护栏**：原生菜单在选 12b 时自动将 `>=25P` 回落至 `24P`，切 `>=25P` 时自动将 12b 切至 10b；中英菜单明确标出 `仅MOV` 与 `12b ... RAW`。

### 全链路执行提速
- **UI 菜单**：无符号单减法区间判断、中文 `\x1F` 单遍扫描、原厂英文快速通道、1 项图标光栅缓存、折叠位单字快路径。
- **Cinema Pro OSD / 音频**：`TTBR0` 页表缓存延长 `32→128` 帧、MF 向导脏跳过、F-Log2C 稳态零重写、菜单打开时跳过空闲音频 VU 扫描。
- **LSRAW 编码泵**：DMAC 泵由 1 帧提升至最多 2 帧/tick，消除 SDHC 写入空隙。

---

## `v14.3.0` — 根治退回桌面快门变 `1/4`、五路热路径减负、原厂质感 `F-Log2C` 标牌与 18 档清晰标注

- **根治 `BUG-143-SS14`**：定位并移除旧版 `v8/v9-flog2c-iq` 无条件劫持 `MOVIE_FPS` 写入非法码 `0x5D/0x63` 的遗留补丁（`0x021F4FC8` / `0x02165528` 恢复原厂 `0xE3A00000`）；`180度快门锁` 严格仅在手动开启时写入原厂合法码 `{0x2B..0x31}`。
- **五路并发热路径减负**：差量提交根除三连 `MOVIE_REFRESH(0)` (~750ms ISP 重启风暴)、`lcdc1_commit` 12 周期菜单短路、菜单开启跳过肩屏与 13.5ms AI CNN、`v12_ring_slot_of` 无除法乘法倒数。
- **富士原厂质感 `F-Log2C` 标牌**：废除黄框，重绘 96×26px 暗玻璃细白边 14px 无衬线标牌，右对齐紧贴波形图正上方并随触屏拖动同步跟随。
- **单页扩至完整 18 档清晰规格标注**：彻底去掉「3.8K」与口语赘词，统一以「分辨率 + 全开门/画幅 + 采样/位深 + 码率 + MOV/RAW」呈现。

---

## `v14.2.0` — 波形图上移防遮挡 + 60Hz 触屏任意拖动 + 单页整合 `录制格式 MOV/RAW`

- 默认 `256×112` 波形图迁至 `(700, 552)`（距底部 ISO 栏 `8px`、距右侧触控栏 `9px` 零遮挡），实时取景支持 60Hz 触屏任意拖动（琥珀高亮边框、不误触 Touch-AF、双击复位、4 交换缓冲零残影）。
- 合并原 `录制格式切换` 与 `RAW存储模式` 为电影设置第 1 页唯一入口 `录制格式 MOV/RAW`。

---

## `v14.1.0` — 全原生简体中文双语菜单 + `LCDC1 PIC1` 硬件 Q12 零分裂变形反挤压

- 双机自动检测 `FONT_GB.FDL == 2`，实现全 24 项菜单与 3 组原生折叠完整 GB2312 中文与通俗专业备注（非简体自动回退纯英文），扩充 arena `strlen` 门限 `0x3F→0xFF`（UTF-16LE 输出严格 `<=63`）。
- 彻底废弃导致实机上下分裂的 `LV S1` 裁切反挤压，改用 Topaz XP4 原生 `LCDC1 PIC1` 硬件 Q12 垂直缩放器（`PIC1_POS/SIZE/SCALE`），实现居中纯黑信箱零接缝反挤压（1.33X `13/13 <=5px`、1.50X `10/11 <=1px`）与放大对焦自动让行。

---

## `v14.0.0` — 11 项实机缺陷总清算 + `BITRATE PRO` 实时码率 + Zero-Seg4 零干扰冷启动

- 修复 `OG 60P` 录制死机（补全 `RAW_WIN_TBL[10]` + `getW/getH` 动态 `3200×2400` + 回放表）、`4K 59.94P` 顶部 15% 画面错位（`T1 0x6F/0x70` + `RECC blk[2]` 原厂顶部偏移）、`VDECODE frame_buf[2]=0x73000000` 避开 `MasterMem` 根治回放发绿、全 5 个 C 模块 `.bss` 与 `V12_STATE` 显式写零根治冷启动伪色框。
- 实装 `Stage 8F/8H` 零干扰冷启动门禁（严禁 `R0/R1`、`Early-R7`、`SPI4`、`Seg3/Seg4 BSS` 与 `R7→XN-R8` 越权跳转），全 9 张静态/电影胶片模拟表注入 `RA/FC/Pro Looks`，默认 `CINEMA SCOPES=1`（仅录制 12px 红框），`frw2dng v14.0.0` 增加 OB 自动黑电平校准（`BlackLevel=254`、`ActiveArea=(0,16,2908,3888)`）。

---

## `v13.0.0` — 双卡 RAID-0 RAW、正交 7 档 `DR / DCG PRO` 与 Zero-Seg4 架构迁址

- 引入双 UHS-II 控制器并发条带写入 RAID-0（`A:\G5xxxxA.FRW` + `B:\G5xxxxB.FRW` + `8M` 微代理 + 硬件无损 `lossless=1`）。
- 新增正交 7 档 `DR / DCG PRO`（可自由叠加于任意格式、F-Log2C 与胶片模拟之上）。
- 完成双机 SDRAM 彻底迁出 Seg 3/4 活 BSS 的 Zero-Seg4 重定位。

---

## `v12.0.0` — 四大王炸组：0% CPU 3D LUT/伪色、计算摄影、原生 UI 革命与真实训练 INT8 主体识别 CNN

- 0% CPU `16³` 硬件 3D LUT + 仅监看 ARRI 14 分区伪色 + RGB Parade / Vectorscope + WM8962 专业音频 DSP & SMPTE 12M LTC + `GYR1` 陀螺仪元数据。
- 102MP 12-bit 8.7fps / 75MP 11.9fps 高速连拍、Live ND2..64、Live GND、SW DGO、Pro JPEG Q98/99、Compact RAW、异步清晰度去清缓存。
- 24 项零 NVRAM 多表原生菜单 + 22 枚 4-bit AA 图标 + 主题配色 + 完整菜单触控 + 60Hz 背屏 + 画幅遮罩 + 肩屏 5 模式电影场记板与双轴水平仪。
- 嵌入 49,316 B 真实训练 `GSC1` ARMv7 `SMLAD` INT8 6 类主体识别 CNN 与三箭头手动合焦向导。

---

## `v11.0.0` — 全球首创单卡 V60 Topaz XP4 硬件 `LSRAW` 机内压缩 RAW 视频

- 零 CPU 占用直驱 `0xFFFA2000` 硬件 LSRAW IP，复用闲置 64 MiB `RECMR ch[6]`，配套零依赖 `tools/frw2dng` CinemaDNG 1.4+ 转换器。

---

## `v10.0.0` — 跨仓大融合：4K/OG 50/59.94P、四层对焦超级融合与 GFX100S `<1.1 MB` `HYB2` 极速混合启动

- 解锁 4K 16:9 & 44×33 Open Gate `50.00P / 59.94P` 高帧率。
- 四层对焦超级融合（6× SIMD 追焦 FFT + 3× CDAF + 36/40 窗眼搜 + 12 树排序器）。
- 为 GFX100S 2.13 引入 `HYB2` 混合 NOR 极速启动布局（`FFBOOT.BIN` 仅 ~1.1 MB，0 闪存写入）。

---

## `v9.0.0 – v9.3.0` — 双引擎 3840×2880 Open Gate、128M Thumb 回放、外录 OG 与真彩 F-Gamut C / F-Log2C

- `v9.3.0`：52 处 ISP 色彩管线全量审计，根治 F-Log2C 偏色与高光过曝（`CCM[12]` + 官方 `FG_TO_FGC_Q10` + `ChromaMat` / `Luma-Chroma` 硬件旁路）。
- `v9.2.0 / v9.2.1`：4 处纯 AE 谓词精准路由至原厂 HLG-AE（真 `-3.00 EV`）+ 自动/手动统一原生基准 `ISO 1250`。
- `v9.0.0 / v9.1.0`：双引擎 44×33 `3840×2880` 4:3 Open Gate（10-bit 30p / 12-bit 25p + 240 线 PDAF）、128 MiB Thumb DPB 机内回放、外录 4K 10-bit 4:2:2 `1.333×` OG 与全局 `19+7` `CONSTRAIN_*` 归一化。
