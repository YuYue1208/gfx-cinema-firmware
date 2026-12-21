"""中文模块说明：GFX100S 2.13 独立防砖安全门禁、打包边界与 v9.2.1 电影机模块全量不变量验证。"""

import copy
import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from gfx_sd.image import FirmwareImage
from gfx_sd.loader import SdLoader
from gfx_sd.modules import FeatureModules
from gfx_sd.packing import PackedImage


class Gfx100sSafetyAndV9Tests(unittest.TestCase):
    """中文类说明：验证 GFX100S 2.13 跨机型防砖拦截、Method-4、加载器安全门禁及 v9.0 模块不变量。"""

    def setUp(self):
        self.cfg_100s = json.loads((ROOT / 'configs/gfx100s-2.13.json').read_text('utf-8'))
        self.other_model_cfg = {'model': 'GFX100', 'firmware': '5.12', 'ram_bytes': 72093696}

    def test_cross_model_module_refusal(self):
        """方法说明：严禁把 GFX100S 模块应用到其他机型配置。"""
        dummy_other = bytearray(self.other_model_cfg['ram_bytes'])
        for mod_name in ('ra', 'gfx100s-v9-og-dual-engine', 'gfx100s-br-720m-v90'):
            with self.assertRaises(ValueError) as ctx:
                FeatureModules(ROOT).apply(dummy_other, [mod_name], config=self.other_model_cfg)
            self.assertIn('防砖拦截', str(ctx.exception))

    def test_declarative_patch_old_bytes_mismatch_refusal(self):
        """方法说明：声明式补丁在目标地址原字节不符时必须拒绝写入。"""
        dummy_ram = bytearray(self.cfg_100s['ram_bytes'])
        with self.assertRaises(ValueError) as ctx:
            FeatureModules(ROOT).apply(dummy_ram, ['gfx100s-v9-og-dual-engine'], config=self.cfg_100s)
        self.assertIn('原字节核验失败', str(ctx.exception))
        self.assertEqual(dummy_ram, bytearray(self.cfg_100s['ram_bytes']))

    def test_method4_zero_distance_refusal(self):
        """方法说明：拦截 method-4 distance==0 越界读取隐患。"""
        fake = object.__new__(FirmwareImage)
        fake.data = struct.pack('<5I', 4, 24, 1, 0x4000, 4) + bytes([0x01, 0xAA, 0x80, 0x03])
        fake.config = self.cfg_100s
        region = {'address': 0, 'dat_offset': 0, 'size': 64, 'compression': 'method4', 'decoded_size': 4}
        with self.assertRaises(ValueError) as ctx:
            fake.extract(region)
        self.assertIn('回溯距离非法', str(ctx.exception))

    def test_base_edits_old_mismatch_refusal(self):
        """方法说明：冷启动 base_edits 原字节不匹配时立即报错。"""
        fake = object.__new__(FirmwareImage)
        fake.data = bytes(0x50000)
        fake.config = {
            'ram_bytes': 0x10000,
            'regions': [{'address': 0, 'dat_offset': 0, 'size': 0x1000, 'compression': 'raw', 'decoded_size': 0x1000}],
            'base_edits': [{'address': 0x10, 'old': '010053e3', 'data': '000053e3'}],
        }
        with self.assertRaises(ValueError) as ctx:
            fake.ram()
        self.assertIn('原字节不匹配', str(ctx.exception))

    def test_loader_fast_gap_and_code_size_guards(self):
        """方法说明：Fast 加载器必须拦截 0x2000 零隙占用或 DDR 代码+栈越界。"""
        cfg = copy.deepcopy(self.cfg_100s)
        cfg['setup']['code_size'] = 0x1C04
        loader = SdLoader(ROOT, cfg)
        with self.assertRaises(ValueError):
            loader.fast(bytearray(0xA000))

        loader_ok = SdLoader(ROOT, self.cfg_100s)
        occupied = bytearray(0xA000)
        occupied[0x2010] = 0xFF
        with self.assertRaises(ValueError) as ctx:
            loader_ok.fast(occupied)
        self.assertIn('零隙已被占用', str(ctx.exception))

    def test_packing_no_zero_hole_raises_value_error(self):
        """方法说明：低地址无 8KiB 全零槽时抛出清晰 ValueError。"""
        raw = bytearray([0xAA]) * 0x50000
        init = bytearray(0xA100)
        cfg_off = 0x4000 + PackedImage(ROOT).ffinit_config
        struct.pack_into('<I', init, cfg_off + 12, 0x60000)
        with self.assertRaises(ValueError) as ctx:
            PackedImage(ROOT).pack(init, raw)
        self.assertIn('未找到8KiB连续全零槽位', str(ctx.exception))

    def test_gfx100s_v9_cinema_modules_and_profiles(self):
        """方法说明：校验 GFX100S 2.13 v9.0 四大电影机模块的防砖门禁、零低端内存、128M Thumb DPB、外录 OG 守卫及与 ra/fc/eye 零重叠。"""
        self.assertEqual(self.cfg_100s['model'], 'GFX100S')
        self.assertEqual(self.cfg_100s['firmware'], '2.13')
        v9_mods = (
            'gfx100s-v9-og-dual-engine',
            'gfx100s-v9-flog2c-iq',
            'gfx100s-v9-cinema-osd',
            'gfx100s-br-720m-v90',
        )
        ram_limit = self.cfg_100s['ram_bytes']
        dummy_100s = bytearray(ram_limit)
        v9_bytes = {}
        for mod_name in v9_mods:
            m = json.loads((ROOT / f'assets/modules/{mod_name}.json').read_text('utf-8'))
            self.assertEqual(m['model'], 'GFX100S')
            self.assertEqual(m['firmware'], '2.13')
            self.assertEqual(m['kind'], 'patches')
            self.assertGreater(len(m['patches']), 0)
            chain = list(m.get('requires', [])) + [mod_name]
            if m.get('requires'):
                with self.assertRaises(ValueError) as ctx_req:
                    FeatureModules(ROOT).apply(dummy_100s, [mod_name], config=self.cfg_100s)
                self.assertIn('前置模块', str(ctx_req.exception))
            with self.assertRaises(ValueError) as ctx2:
                FeatureModules(ROOT).apply(dummy_100s, chain, config=self.cfg_100s)
            self.assertIn('原字节核验失败', str(ctx2.exception))
            s = set()
            for p in m['patches']:
                raw = bytes.fromhex(p['data'])
                end = p['address'] + len(raw)
                self.assertLessEqual(end, ram_limit)
                self.assertFalse(
                    p['address'] < 0x00990000 and end > 0x00860000,
                    f'{mod_name} patch @0x{p["address"]:08X} must NOT touch forbidden low-RAM!',
                )
                s.update(range(p['address'], end))
            v9_bytes[mod_name] = s

        base_bytes = {}
        for nm in ('ra', 'fc', 'eye'):
            m = json.loads((ROOT / f'assets/modules/{nm}.json').read_text('utf-8'))
            bs = set()
            for addr, _, sz in m['records']:
                bs.update(range(addr, addr + sz))
            base_bytes[nm] = bs
        for i, a in enumerate(v9_mods):
            for b in v9_mods[i + 1:]:
                self.assertEqual(len(v9_bytes[a] & v9_bytes[b]), 0, f'{a} overlaps {b}')
            for base_n, bs in base_bytes.items():
                self.assertEqual(len(v9_bytes[a] & bs), 0, f'{a} overlaps {base_n}')

        m_og = json.loads((ROOT / 'assets/modules/gfx100s-v9-og-dual-engine.json').read_text('utf-8'))
        by_og = {p['address']: p['data'] for p in m_og['patches']}
        # Thumb 128M Bank 1 DPB + Live 36M bs / 26M fb
        self.assertEqual(by_og[0x0434FA44], struct.pack('<I', 0xE320F000).hex())
        self.assertEqual(by_og[0x0434FA48], struct.pack('<I', 0xE3A05001).hex())
        self.assertEqual(by_og[0x0434FA50], struct.pack('<I', 0xE3A04301).hex())
        self.assertEqual(by_og[0x0434FA54], struct.pack('<I', 0xE3A05001).hex())
        self.assertEqual(by_og[0x0434FA5C], struct.pack('<I', 0xE3A0E301).hex())
        self.assertEqual(by_og[0x0434FA74], struct.pack('<I', 0xE3A0460C).hex())
        self.assertEqual(by_og[0x0434FA88], struct.pack('<I', 0xE3A0361A).hex())
        self.assertEqual(by_og[0x0434FAC4], struct.pack('<I', 0x93A00000).hex())
        self.assertEqual(by_og[0x04376C7C], struct.pack('<I', 0xE3A03624).hex())
        self.assertEqual(by_og[0x04376CC0], struct.pack('<I', 0xE3A0361A).hex())
        # v9.1.0 AF CDAF/240L-PDAF + 7x #0x2B CONSTRAIN_*
        self.assertIn(0x02554068, by_og)
        self.assertEqual(by_og[0x023C3E30], struct.pack('<I', 0x1A000006).hex())
        for va_2b in (0x01025DBC, 0x01025E38, 0x01027328, 0x010278B4, 0x01027928, 0x010279A4, 0x01027A20):
            self.assertIn(va_2b, by_og)

        # v9.2.0 Mod2: LIVE 31-pt Gamma + LIVE 40-pt LUT + 4x Pure-AE HLG-AE hooks (0x0239BE34 removed!) + ALL 19 #0x8E normalizers
        m_iq = json.loads((ROOT / 'assets/modules/gfx100s-v9-flog2c-iq.json').read_text('utf-8'))
        by_iq = {p['address']: p['data'] for p in m_iq['patches']}
        self.assertIn(0x0219A508, by_iq)
        self.assertIn(0x021936B4, by_iq)
        self.assertNotIn(0x0239BE34, by_iq)
        for va_ae in (0x0249A788, 0x0249A858, 0x0239A9A0, 0x0239AA08):
            self.assertIn(va_ae, by_iq)
        for va_8e in (
            0x01025C68, 0x01025DB4, 0x01025EB4, 0x01025F40, 0x01026940, 0x010269AC, 0x01026A10,
            0x01026B7C, 0x01027650, 0x01027718, 0x0102777C, 0x010277DC, 0x01027840, 0x010278C4,
            0x010279AC, 0x01027A28, 0x01028374, 0x0102846C, 0x010285C4,
        ):
            self.assertIn(va_8e, by_iq)

        profs = json.loads((ROOT / 'configs/profiles.json').read_text('utf-8'))
        for pn, pv in profs.items():
            self.assertEqual(pv['models'], ['GFX100S'], f'Profile {pn} must be scoped to GFX100S')
        for pn in ('gfx100s-v9-cinema-v60', 'gfx100s-v9-cinema-noosd-v60', 'gfx100s-v9-og-only-v60',
                   'gfx100s-v9-cinema-v90-720m', 'gfx100s-v9-cinema-full-ra-v60'):
            self.assertIn(pn, profs)
            self.assertEqual(profs[pn]['revision'], 'gfx100s-213-v9.2.1')

        dat100s = ROOT / 'inputs/GXUP0004.DAT'
        if dat100s.is_file():
            fw = FirmwareImage(dat100s, self.cfg_100s)
            for pn in ('gfx100s-v9-cinema-v60', 'gfx100s-v9-cinema-noosd-v60', 'gfx100s-v9-og-only-v60',
                       'gfx100s-v9-cinema-v90-720m', 'gfx100s-v9-cinema-full-ra-v60'):
                ram_buf = bytearray(fw.ram())
                FeatureModules(ROOT).apply(ram_buf, profs[pn]['modules'], config=self.cfg_100s)
                exp_len = max(
                    [ram_limit] + [
                        json.loads((ROOT / f'assets/modules/{mn}.json').read_text('utf-8')).get('output_bytes', ram_limit)
                        for mn in profs[pn]['modules']
                    ]
                )
                self.assertEqual(len(ram_buf), exp_len)


if __name__ == '__main__':
    unittest.main()
