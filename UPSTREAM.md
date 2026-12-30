# 上游来源与开源许可 / Upstream & Attribution

本项目采用 **GNU General Public License v2.0 (GPL-2.0)** 协议开源（见根目录 [LICENSE](LICENSE)），融合并致敬以下优秀开源项目与逆向工程研究成果：

| 内容 | 上游项目 / 来源 | 版本与许可 |
| --- | --- | --- |
| 基础双机工程框架、SD 打包器、GFX100S RA/FC/EYE 初始模块与眼搜索优化思路 | [xlxsui/gfx100s-fireware](https://github.com/xlxsui/gfx100s-fireware) / [xlxsui/gfx100s-firmware](https://github.com/xlxsui/gfx100s-firmware) | GPL-2.0 |
| 原生菜单扩展、全菜单触控（`ev_pay` / `cmd=6/7` / 右滚条 / 底栏 BACK / 左栏 `is_child>=2`）与对焦补丁研究 | [YutingXu/GFX100SFirmwarePatch](https://github.com/YutingXu/GFX100SFirmwarePatch) | Open Source |
| Open Gate 全片门管线、宽幅超采、LSRAW Stage-5 RAW-A 先驱研究与电影机功能参考 | [Riho-He/open-gfx100ii](https://github.com/Riho-He/open-gfx100ii) & `fraw-tool` | Open Source |
| XP4 `FFINIT` 模板与 Fast SD 读卡加载器 (`xp4.rs` / `sd_card_fast_read.rs`) | [justjake/fujimod](https://github.com/justjake/fujimod) | `ceeedba2bed2489fcaef7bc3927ed3ede88869a0`, GPL-2.0-only |
| Topaz XP4 硬件级模拟器验证环境（含无头压测与 MMIO/ISP/LCDC 验收） | [moeKiwiSAMA/gfx100s-emulator](https://github.com/moeKiwiSAMA/gfx100s-emulator) | v0.3.1 及研究适配, MIT |
| `frw2dng` 富士压缩 Bayer RAF 有损/无损算法参考规范（`fuji_compressed.cpp`） | [LibRaw/LibRaw](https://github.com/LibRaw/LibRaw) | LGPL-2.1 / CDDL-1.0 |

---

## 版权与合规边界说明

- 本 Git 仓库**严禁且不包含**任何富士官方原厂 `.DAT` 固件文件，亦不在源码树中提交任何 `FFBOOT.BIN` / `FFINIT.BIN` 映像。
- 源码树仅包含独立构建工具链、声明式校验差分（JSON/bin）、自研 C/ARMv7 模块、独立零依赖后处理工具 `tools/frw2dng/` 与完整防砖单元测试；原厂 `.DAT` 文件须由机主从富士官方网站自行下载并提供给本地构建脚本。
- **关于 `frw2dng` 色彩矩阵与 RAW 命名的上游致谢与独立改进说明（`v15.0.0`）**：特别感谢 [Riho-He/open-gfx100ii](https://github.com/Riho-He/open-gfx100ii) 与 `fraw-tool` 在富士 LSRAW 硬件引擎逆向上的开创性工作与重要指正——`v15.0.0` 已按机型严格分离色彩标定，为 **GFX100 / GFX100S 一代机（IMX461）** 全面换回 **LibRaw / Adobe D65 真实一代机 `ColorMatrix1`（`16212, -8423, -1583, -4336, 12583, 1937, -195, 726, 6199 / 10000`）与 Gen-1 D65 `AsShotNeutral`**（仅当显式指定 `--model gfx100ii` 或帧头 `model_id == 102` 时使用二代机矩阵），并将录制文件前缀升级为独立 FAT 8.3 规范 **`GX0001.FRW` / `GX0001A+B.FRW` / `OX0001.BIN`**（同时 100% 向后兼容旧版 `G5xxxx.FRW` / `O5xxxx.BIN` 自动扫描与解码）。
- `third_party/fujimod/` 保留固定版本 `fujimod` 生成载荷、布局定义与原始 `LICENSE` 文件。
