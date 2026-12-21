# Fujifilm GFX100 (`5.12`) — Cinema Open Gate Firmware (`v9.2.1`)

> [!CAUTION]
> 本目录**仅适用于 Fujifilm GFX100（原厂固件版本 `5.12`，源固件 `GXUP0003.DAT`）**。
> **严禁**将本目录产物用于 GFX100S 或其他机型！

## 预编译档位说明（5 选 1）

所有非 RA 档位均保持与原厂完全一致的紧凑 `FFBOOT.BIN` 体积（严格 `35,725,312 B`，零膨胀）：

| Profile 名称 | Release 文件名 | 适用卡速 | 包含能力 |
| --- | --- | --- | --- |
| **`gfx100-v8-cinema-v60`** *(推荐默认)* | `GFX100-5.12-v9.2.1-cinema-v60-DEFAULT.zip` | UHS-II V60 (400M) | 双引擎 3840×2880 4:3 Open Gate + 128M Thumb DPB 机内回放 + 外录 4K 10-bit 4:2:2 1.333× OG + 动态 CDAF/240线 PDAF 兜底 + 真 -3.00 EV HLG-AE F-Log2C（原生基准 ISO 1250 + LIVE 曲线 + 全 19+7 `CONSTRAIN_*` 修复）+ ISO 自适应降噪/锐度 + 电影机红框/波形图 OSD |
| `gfx100-v8-cinema-noosd-v60` | `GFX100-5.12-v9.2.1-cinema-noosd-v60.zip` | UHS-II V60 (400M) | 同默认版，**不含**红框/波形图/微标 OSD（纯净监看与排障首选） |
| `gfx100-v8-og-only-v60` | `GFX100-5.12-v9.2.1-og-only-v60.zip` | UHS-II V60 (400M) | 极简纯 Open Gate 核心（含 128M 回放 + 外录 OG + 动态 CDAF/24p PDAF + 7 处 `#0x2B` 修复，无 F-Log2C 与 OSD） |
| `gfx100-v8-cinema-v90-720m` | `GFX100-5.12-v9.2.1-cinema-v90-720m.zip` | **UHS-II V90** | 默认版全套 + **720Mbps ALL-I / 360Mbps LongGOP** 高码率解锁 |
| `gfx100-v8-cinema-full-ra-v60` | `GFX100-5.12-v9.2.1-cinema-full-ra-v60.zip` | UHS-II V60 (400M) | 默认版全套 + 叠装 `REALA ACE` + `FORTE CHROME` + 36 窗眼搜索优化（实验全家桶） |

## 上机使用步骤

1. 在 Windows 下将 SD 卡格式化为 **exFAT**（或 FAT32）。
2. 将所选档位的 **`FFINIT.BIN`** 与 **`FFBOOT.BIN`** 复制到 SD 卡根目录。
3. 将 SD 卡插入卡槽，使用 Topaz XP4 双键组合（常见为 **后拨轮向内 + `AF-ON`** 或 **后拨轮向内 + `Fn1`**）开机，屏幕亮起后松开按键。
4. 断电后直接正常拨动电源开关，即 100% 回到机内原厂固件；不会修改机内 Flash，NOR 退出时自动执行双级防砖清洗。

## 本地从官方原厂 `.DAT` 构建

1. 从富士官网下载 GFX100 `5.12` 官方固件 `GXUP0003.DAT`（`110,744,016` 字节，SHA-256 `c24a410267ffe2d254caa58f9d54eb28945dad0eec69c630ca904a5479aa066a`），放入 `gfx100/inputs/GXUP0003.DAT`。
2. 在 `gfx100/` 目录执行（无需任何第三方 Python 依赖）：

```bash
# 构建推荐默认版（输出到 gfx100/sd/gfx100-v8-cinema-v60/）
python scripts/build.py --dat inputs/GXUP0003.DAT

# 或指定其他档位：
python scripts/build.py --dat inputs/GXUP0003.DAT --profile gfx100-v8-cinema-v90-720m
python scripts/build.py --dat inputs/GXUP0003.DAT --profile gfx100-v8-cinema-full-ra-v60

# 运行本目录独立安全与模块单元测试
python -m unittest discover -s tests -v
```

## 目录结构

- `configs/gfx100-5.12.json` — GFX100 5.12 固件区段、SHA-256 与加载器地址配置
- `configs/profiles.json` — GFX100 专属功能组合清单
- `assets/modules/` — 全部 GFX100 声明式校验补丁（`gfx100-v8-*`、`gfx100-br-720m-v90`、`gfx100-ra/fc/eye` 等）
- `src/gfx_sd/` — 提取、原字节核验、DDR 加载器重定位与紧凑打包核心
- `scripts/build.py` / `scripts/package.py` — 独立构建与打包脚本
- `tests/` — 防砖门禁、打包还原与 GFX100 v9.2.1 模块不变量测试
