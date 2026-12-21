"""中文模块说明：把已构建的SD双文件、清单和说明打成独立版本下载包。"""

import argparse
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def package(profile, folder=None):
    """方法说明：保留双文件在压缩包根目录，按manifest动态命名机型和版本。"""
    folder = Path(folder) if folder else (ROOT / 'sd' / profile)
    manifest = json.loads((folder / 'manifest.json').read_text('utf-8'))
    model_slug = manifest['model'].lower()
    fw = manifest['firmware']
    destination = ROOT / 'dist' / f'{model_slug}-{fw}-{profile}-{manifest["version"]}.zip'
    destination.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(destination, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name in ['FFINIT.BIN', 'FFBOOT.BIN', 'manifest.json']:
            archive.write(folder / name, name)
        for rel in ['README.md', '../UPSTREAM.md', '../LICENSE']:
            p = (ROOT / rel).resolve()
            if p.is_file():
                archive.write(p, p.name)
    print(json.dumps(dict(archive=str(destination), bytes=destination.stat().st_size), ensure_ascii=False))
    return destination


if __name__ == '__main__':
    profiles = json.loads((ROOT / 'configs/profiles.json').read_text('utf-8'))
    parser = argparse.ArgumentParser(description='打包已构建SD文件')
    parser.add_argument('--profile', choices=list(profiles.keys()), default='gfx100s-v9-cinema-v60')
    parser.add_argument('--dir', type=Path, help='可选：直接指定已构建SD输出目录')
    args = parser.parse_args()
    package(args.profile, args.dir)
