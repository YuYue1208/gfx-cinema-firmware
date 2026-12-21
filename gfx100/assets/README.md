# GFX100 5.12 模块资源

- `modules/gfx100-v8-og-dual-engine.json` — v9.2.1 双引擎 3840×2880 Open Gate + 128M Thumb DPB 回放 + 外录 4K 10-bit 4:2:2 OG + 动态 CDAF/240 线 PDAF 兜底 + 7 处 `#0x2B` 约束归一化
- `modules/gfx100-v8-flog2c-iq.json` — 真 -3.00 EV HLG-AE 测光 + 真 LIVE 31-pt/40-pt F-Log2C (BT.2020 原生基准 ISO 1250) + 19 处 `#0x8E` 约束归一化 + ISO 自适应降噪/锐度 + NOR 双级防砖清洗
- `modules/gfx100-v8-cinema-osd.json` — 瞬时 12px 红框 + 7.5Hz 实时波形图 + `[F-Log2C]` 原厂 HUD
- `modules/gfx100-br-720m-v90.json` — V90 720Mbps ALL-I / 360Mbps LongGOP 高码率解锁
- `modules/gfx100-ra.*` / `gfx100-fc.*` / `gfx100-eye.*` — GFX100 5.12 胶片模拟与 36 窗眼搜索优化
- `boot/packed-stage.bin` — 256 字节 ARM 紧凑还原引导代码
