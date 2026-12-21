# 上游来源与开源许可 / Upstream & Attribution

本项目采用 **GPL-2.0** 协议开源（见根目录 [LICENSE](LICENSE)），基于以下优秀开源项目与研究成果构建与演进：

| 内容 | 上游项目 / 来源 | 版本与许可 |
| --- | --- | --- |
| 基础工程框架、SD 打包器、GFX100S RA/FC/EYE 初始模块 | [xlxsui/gfx100s-fireware](https://github.com/xlxsui/gfx100s-fireware) | GPL-2.0 |
| XP4 `FFINIT` 模板与 Fast SD 读卡加载器 (`xp4.rs` / `sd_card_fast_read.rs`) | [justjake/fujimod](https://github.com/justjake/fujimod) | `ceeedba2bed2489fcaef7bc3927ed3ede88869a0`, GPL-2.0-only |
| 硬件级模拟器验证环境 | [moeKiwiSAMA/gfx100s-emulator](https://github.com/moeKiwiSAMA/gfx100s-emulator) | v0.3.1 及研究适配, MIT |

## 版权边界说明

- 本 Git 仓库**不包含**任何富士官方原厂 `.DAT` 固件文件，亦不在源码树中提交任何 `FFBOOT.BIN` / `FFINIT.BIN` 映像。
- 源码树仅包含独立构建工具链、声明式校验差分（JSON/bin）与测试代码；原厂 `.DAT` 文件须由机主从富士官方网站自行下载并提供给本地构建脚本。
- `third_party/fujimod/` 保留固定版本 `fujimod` 生成载荷、布局定义与原始 `LICENSE` 文件。
