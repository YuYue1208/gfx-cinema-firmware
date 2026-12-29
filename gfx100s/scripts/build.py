"""中文模块说明：独立构建 GFX100S 2.13 SD 启动双文件（仅依赖 Python 标准库，按 DAT SHA-256 严格锁定机型防误刷）。"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from gfx_sd.hyb2 import HybridNorImage
from gfx_sd.image import FirmwareImage
from gfx_sd.loader import SdLoader
from gfx_sd.modules import FeatureModules
from gfx_sd.packing import PackedImage

MODEL_CONFIGS = [
    ROOT / 'configs/gfx100s-2.13.json',
]


def resolve_config(dat, config_path=None):
    """方法说明：显式指定配置或锁定当前目录专属的原厂机型配置。"""
    if config_path is not None:
        return json.loads(Path(config_path).read_text('utf-8'))
    raw = Path(dat).read_bytes()
    size = len(raw)
    digest = hashlib.sha256(raw).hexdigest()
    for path in MODEL_CONFIGS:
        if not path.is_file():
            continue
        cfg = json.loads(path.read_text('utf-8'))
        if cfg.get('source_bytes') == size and cfg.get('source_sha256') == digest:
            return cfg
    return json.loads(MODEL_CONFIGS[0].read_text('utf-8'))


def build(dat, profile, output, loader='fast', layout='packed', assemble=False, config_path=None, early_led=True):
    """方法说明：提取原厂、校验机型并应用功能模块、生成加载器并写出SD目录和清单。"""
    config = resolve_config(dat, config_path)
    profiles = json.loads((ROOT / 'configs/profiles.json').read_text('utf-8'))
    if profile not in profiles:
        raise ValueError(f'未知配置组合：{profile}')
    selected = profiles[profile]
    allowed_models = selected.get('models')
    if allowed_models and config['model'] not in allowed_models:
        raise ValueError(
            f'防砖拦截：配置 {profile} 仅适用于 {allowed_models}，不可用于 {config["model"]} {config["firmware"]}！'
        )
    firmware = FirmwareImage(dat, config)
    stock_ram = firmware.ram()
    image, features = FeatureModules(ROOT).apply(bytearray(stock_ram), selected['modules'], assemble, config=config)
    sd_loader = SdLoader(ROOT, config)
    stage = None
    if layout == 'hyb2':
        image, stage = HybridNorImage.build(firmware.data, stock_ram, image)
        init = sd_loader.build(firmware.data, image)
    else:
        init = sd_loader.build(firmware.data, image)
        if layout == 'packed':
            init, image, stage = PackedImage(ROOT).pack(init, image)
    if loader == 'fast':
        init = sd_loader.fast(init, stage if layout == 'packed' else None)
    if early_led:
        init = sd_loader.early_led(init, stock_ram)
    output.mkdir(parents=True, exist_ok=True)

    def save(item):
        """方法说明：两个线程各写一个最终文件，登记一次发行边界摘要。"""
        name, data = item
        (output / name).write_bytes(data)
        return dict(name=name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())

    with ThreadPoolExecutor(max_workers=2) as pool:
        files = list(pool.map(save, [('FFINIT.BIN', init), ('FFBOOT.BIN', image)]))
    manifest = dict(project='gfx-cinema-firmware', version='v14.4.0', model=config['model'],
                    firmware=config['firmware'], profile=profile, description=selected['description'],
                    modules=features['enabled'], reassembled=features['reassembled'], loader=loader,
                    layout=layout, early_green_led=bool(early_led), packing=stage, baseline_revision=selected['revision'],
                    source_firmware=dat.name, files=files)
    if 'sd_boot_combo_hint' in config:
        manifest['sd_boot_combo_hint'] = config['sd_boot_combo_hint']
    (output / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', 'utf-8')
    print(json.dumps(dict(model=config['model'], firmware=config['firmware'], output=str(output), files=files),
                     ensure_ascii=False), flush=True)
    return manifest


def main():
    """方法说明：解析DAT、可选机型配置、模块组合、输出目录和源汇编开关。"""
    profiles = json.loads((ROOT / 'configs/profiles.json').read_text('utf-8'))
    parser = argparse.ArgumentParser(description='从 GFX100S 2.13 原厂 GXUP0004.DAT 构建非破坏性 SD 启动包')
    parser.add_argument('--dat', type=Path, required=True, help='原厂固件文件路径（如 inputs/GXUP0004.DAT）')
    parser.add_argument('--config', type=Path, help='可选：显式指定机型配置JSON')
    parser.add_argument('--profile', choices=list(profiles.keys()), default='gfx100s-v14-apex-v60',
                        help='功能组合（默认：gfx100s-v14-apex-v60）')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--loader', choices=['rom', 'fast'], default='fast')
    parser.add_argument('--layout', choices=['raw', 'packed', 'hyb2'], default='packed',
                        help='打包格式：packed（通用独立，默认）、hyb2（仅限机身内置 2.13 的 <1MB 混合 NOR 极速版）、raw')
    parser.add_argument('--assemble', action='store_true', help='从ARM源片段重汇编，需要keystone-engine')
    parser.add_argument('--no-early-led', action='store_true', help='可选：禁用 FFINIT 入口 5ms 尾部绿灯程序')
    args = parser.parse_args()
    default_out = ROOT / 'sd' / args.profile
    build(args.dat, args.profile, args.output or default_out, args.loader, args.layout, args.assemble, args.config, not args.no_early_led)


if __name__ == '__main__':
    main()
