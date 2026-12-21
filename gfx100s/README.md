# Fujifilm GFX100S (`2.13`) — Cinema Open Gate Firmware (`v9.2.1`)

> [!CAUTION]
> 本目录**仅适用于 Fujifilm GFX100S（原厂固件版本 `2.13`，源固件 `GXUP0004.DAT`）**。
> **严禁**将本目录产物用于 GFX100 或其他机型！

## 预编译档位说明（5 选 1）

所有非 RA 档位均保持与原厂完全一致的紧凑 `FFBOOT.BIN` 体积（严格 `37,453,824 B`，零膨胀、零低端内存侵入、与 `ra/fc/eye` 零冲突）：

| Profile 名称 | Release 文件名 | 适用卡速 | 包含能力 |
| --- | --- | --- | --- |
| **`gfx100s-v9-cinema-v60`** *(推荐默认)* | `GFX100S-2.13-v9.2.1-cinema-v60-DEFAULT.zip` | UHS-II V60 (400M) | 双引擎 3840×2880 4:3 Open Gate + 128M Thumb DPB 机内回放 + 外录 4K 10-bit 4:2:2 1.333× OG + 动态 CDAF/240线 PDAF 兜底 + 真 -3.00 EV HLG-AE F-Log2C（适配 C1..C6 转盘 + 原生基准 ISO 1250 + LIVE 曲线 + 全 19+7 `CONSTRAIN_*` 修复）+ ISO 自适应降噪/锐度 + 电影机红框/波形图 OSD |
| `gfx100s-v9-cinema-noosd-v60` | `GFX100S-2.13-v9.2.1-cinema-noosd-v60.zip` | UHS-II V60 (400M) | 同默认版，**不含**红框/波形图/微标 OSD（纯净监看与排障首选） |
| `gfx100s-v9-og-only-v60` | `GFX100S-2.13-v9.2.1-og-only-v60.zip` | UHS-II V60 (400M) | 极简纯 Open Gate 核心（含 128M 回放 + 外录 OG + 动态 CDAF/24p PDAF + 7 处 `#0x2B` 修复，无 F-Log2C 与 OSD） |
| `gfx100s-v9-cinema-v90-720m` | `GFX100S-2.13-v9.2.1-cinema-v90-720m.zip` | **UHS-II V90** | 默认版全套 + **720Mbps ALL-I / 360Mbps LongGOP** 高码率解锁 |
| `gfx100s-v9-cinema-full-ra-v60` | `GFX100S-2.13-v9.2.1-cinema-full-ra-v60.zip` | UHS-II V60 (400M) | 在上游 `ra` + `fc` + `eye` 基础上零冲突叠装全套 v9.2.1 电影机模块 |

> 另保留上游基础档位：`stock`、`ra`、`ra-fc`、`ra-fc-eye`，均可按需通过 `scripts/build.py` 本地构建。

## 上机使用步骤

1. 在 Windows 下将 SD 卡格式化为 **exFAT**（详见 [docs/SD卡准备.md](docs/SD卡准备.md)）。
2. 将所选档位的 **`FFINIT.BIN`** 与 **`FFBOOT.BIN`** 复制到 SD 卡根目录。
3. 将 SD 卡插入卡槽，**按住 后拨轮向内 + `AF-ON` 开机**，出现画面后松开按键。
4. 断电后直接正常电源开机即 100% 恢复原厂固件；不会修改机内 Flash，NOR 退出时自动执行双级防砖清洗。

## 硬件模拟器 v9.2.1 全链路实测验收结果

- **G1 冷启动与零崩溃**：`6.04s` 稳定进主界面，规范关机（0 Data Abort / 0 Prefetch Abort）
- **G2 真 -3.00 EV HLG-AE F-Log2C 曝光 + 原生 ISO 1250 + 10-bit 录片**：实机 ISP 输出 `drGain=[6511, 5787, 3205, 1036, 512]`、`toneSp=['0x76543211', '0x77']`、真 BT.2020 矩阵（原厂 FilmSim 与 F-Log1 100% 零干扰）；自动测光相对 F-Log1 精准压暗 `-0.883 EV`，待机/录制/停录 `durNs = 643/643/643` 零跳曝光；Mode 4 & Mode 5 录片均为真 `3840×2880` 10-bit BT.2020 HEVC（原生 `EXIF_ISO=1250`、`MN_0x3803=0x10`、`colr=(9,2,9)`、`below2160 mean=418.4..418.7, max=739..773` 无高光削顶），红框 100% 满边 + 波形图绿线饱满（`2062` 绿 / `50` 警告）；Unicorn 验证直调 `CONSTRAIN_ISO` 锁定 `21`（原生基准 ISO 1250，F-Log1 为 `19`/ISO 800）
- **G3 机内回放（128 MiB Thumb DPB）**：缩略图硬解 `err=0`；全屏 Live 回放推进 `+126` 帧 `err=0`，退出回放 LiveView 恢复 `+93` 帧
- **G4 全矩阵自动对焦（CDAF 兜底 + 240 线 PDAF）**：原厂 4K 16:9 与静态拍照满血 PDAF；Mode 4 待机与录制均走原生 CDAF（`pdaf=+0`，镜组正常对焦驱动且实测合焦 `inF=True`）；Mode 5 待机走原生 CDAF（`pdaf=+0`），录制立即激活 240 线满幅 PDAF（`pdaf=+288`）
- **G5 原厂 NVRAM 冷恢复**：切回原厂固件 `6.51s` 正常开机零崩溃

## 本地从官方原厂 `.DAT` 构建

1. 从富士官网下载 GFX100S `2.13` 官方固件 `GXUP0004.DAT`（`50,197,040` 字节，SHA-256 `ea997915ac5accc79699392b47909bb29506f66ec8d571e5804dd1fb0408fd12`），放入 `gfx100s/inputs/GXUP0004.DAT`。
2. 在 `gfx100s/` 目录执行（无需任何第三方 Python 依赖）：

```bash
# 构建推荐默认版（输出到 gfx100s/sd/gfx100s-v9-cinema-v60/）
python scripts/build.py --dat inputs/GXUP0004.DAT

# 或指定其他档位：
python scripts/build.py --dat inputs/GXUP0004.DAT --profile gfx100s-v9-cinema-v90-720m
python scripts/build.py --dat inputs/GXUP0004.DAT --profile gfx100s-v9-cinema-full-ra-v60

# 运行本目录独立安全、图稿与模块单元测试
python -m unittest discover -s tests -v
```
