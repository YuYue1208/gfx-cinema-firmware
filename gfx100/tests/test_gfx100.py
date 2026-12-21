"""中文模块说明：GFX100 5.12 独立防砖安全门禁、打包边界与 v9.2.1 电影机模块全量不变量验证。"""

import copy
import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from gfx_sd.film_art import FilmArtwork
from gfx_sd.image import FirmwareImage
from gfx_sd.loader import SdLoader
from gfx_sd.modules import FeatureModules
from gfx_sd.packing import PackedImage


class Gfx100SafetyAndV9Tests(unittest.TestCase):
    """中文类说明：验证 GFX100 5.12 跨机型防砖拦截、Method-4、加载器安全门禁及 v9.0 模块不变量。"""

    def setUp(self):
        self.cfg_100 = json.loads((ROOT / 'configs/gfx100-5.12.json').read_text('utf-8'))
        self.other_model_cfg = {'model': 'GFX100S', 'firmware': '2.13', 'ram_bytes': 73842688}

    def test_cross_model_module_refusal(self):
        """方法说明：严禁把 GFX100 模块应用到其他机型配置。"""
        dummy_other = bytearray(self.other_model_cfg['ram_bytes'])
        for mod_name in (
            'gfx100-ra', 'gfx100-fc', 'gfx100-eye', 'gfx100-og-2880',
            'gfx100-v8-og-dual-engine', 'gfx100-br-720m-v90',
        ):
            with self.assertRaises(ValueError) as ctx:
                FeatureModules(ROOT).apply(dummy_other, [mod_name], config=self.other_model_cfg)
            self.assertIn('防砖拦截', str(ctx.exception))

    def test_declarative_patch_old_bytes_mismatch_refusal(self):
        """方法说明：声明式补丁在目标地址原字节不符时必须拒绝写入。"""
        dummy_ram = bytearray(self.cfg_100['ram_bytes'])
        with self.assertRaises(ValueError) as ctx:
            FeatureModules(ROOT).apply(dummy_ram, ['gfx100-v8-og-dual-engine'], config=self.cfg_100)
        self.assertIn('原字节核验失败', str(ctx.exception))
        self.assertEqual(dummy_ram, bytearray(self.cfg_100['ram_bytes']))

    def test_method4_zero_distance_refusal(self):
        """方法说明：拦截 method-4 distance==0 越界读取隐患。"""
        fake = object.__new__(FirmwareImage)
        fake.data = struct.pack('<5I', 4, 24, 1, 0x4000, 4) + bytes([0x01, 0xAA, 0x80, 0x03])
        fake.config = self.cfg_100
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
        cfg = copy.deepcopy(self.cfg_100)
        cfg['setup']['code_size'] = 0x1C04
        loader = SdLoader(ROOT, cfg)
        with self.assertRaises(ValueError):
            loader.fast(bytearray(0xA000))

        loader_ok = SdLoader(ROOT, self.cfg_100)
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

    def test_gvff_artwork_signature_guard(self):
        """方法说明：GVFF 签名校验拦截无效图稿地址。"""
        with self.assertRaises(ValueError) as ctx:
            FilmArtwork.fit_fc_quick(bytearray(0x1000), address=0x100)
        self.assertIn('GVFF', str(ctx.exception))

    def test_gfx100_config_and_v9_cinema_invariants(self):
        """方法说明：校验 GFX100 5.12 配置及 v9.0 四大电影机模块的 128M Thumb DPB、外录 OG 守卫、PDAF、防砖清洗与零重叠。"""
        self.assertEqual(self.cfg_100['model'], 'GFX100')
        self.assertEqual(self.cfg_100['firmware'], '5.12')
        self.assertLessEqual(self.cfg_100['setup']['code_size'] + 0x400, 0x2000)
        self.assertEqual(len(self.cfg_100['regions']), 10)
        for ed in self.cfg_100['base_edits']:
            self.assertIn('old', ed)
            self.assertEqual(len(ed['old']), len(ed['data']))

        v9_mods = (
            'gfx100-v8-og-dual-engine',
            'gfx100-v8-flog2c-iq',
            'gfx100-v8-cinema-osd',
            'gfx100-br-720m-v90',
        )
        ram_limit = self.cfg_100['ram_bytes']
        dummy_100 = bytearray(ram_limit)
        v9_bytes = {}
        for mod_name in v9_mods:
            m = json.loads((ROOT / f'assets/modules/{mod_name}.json').read_text('utf-8'))
            self.assertEqual(m['model'], 'GFX100')
            self.assertEqual(m['firmware'], '5.12')
            self.assertEqual(m['kind'], 'patches')
            self.assertGreater(len(m['patches']), 0)
            chain = list(m.get('requires', [])) + [mod_name]
            if m.get('requires'):
                with self.assertRaises(ValueError) as ctx_req:
                    FeatureModules(ROOT).apply(dummy_100, [mod_name], config=self.cfg_100)
                self.assertIn('前置模块', str(ctx_req.exception))
            with self.assertRaises(ValueError) as ctx2:
                FeatureModules(ROOT).apply(dummy_100, chain, config=self.cfg_100)
            self.assertIn('原字节核验失败', str(ctx2.exception))
            s = set()
            for p in m['patches']:
                raw = bytes.fromhex(p['data'])
                end = p['address'] + len(raw)
                self.assertLessEqual(end, ram_limit)
                self.assertFalse(
                    p['address'] < 0x00940000 and end > 0x008B0000,
                    f'{mod_name} patch @0x{p["address"]:08X} must NOT touch forbidden low-RAM!',
                )
                self.assertFalse(
                    p['address'] < 0x01755000 and end > 0x0174F980,
                    f'{mod_name} patch @0x{p["address"]:08X} must NOT touch wave/beep PCM buffer!',
                )
                s.update(range(p['address'], end))
            v9_bytes[mod_name] = s

        base_bytes = {}
        for nm in ('gfx100-ra', 'gfx100-fc', 'gfx100-eye'):
            m = json.loads((ROOT / f'assets/modules/{nm}.json').read_text('utf-8'))
            self.assertEqual(m['model'], 'GFX100')
            self.assertEqual(m['output_bytes'], ram_limit)
            bs = set()
            for addr, _, sz in m['records']:
                self.assertLessEqual(addr + sz, ram_limit)
                bs.update(range(addr, addr + sz))
            base_bytes[nm] = bs
        for i, a in enumerate(v9_mods):
            for b in v9_mods[i + 1:]:
                self.assertEqual(len(v9_bytes[a] & v9_bytes[b]), 0, f'{a} overlaps {b}')
            for base_n, bs in base_bytes.items():
                self.assertEqual(len(v9_bytes[a] & bs), 0, f'{a} overlaps {base_n}')

        m_og = json.loads((ROOT / 'assets/modules/gfx100-v8-og-dual-engine.json').read_text('utf-8'))
        by_og = {p['address']: p['data'] for p in m_og['patches']}
        # v9.0 Root-Cause Playback Fix: Thumb VDECODE 2x64M=128M Bank 1 DPB + 12M bs + 26M fb + high clock
        self.assertEqual(by_og[0x043BD92C], struct.pack('<I', 0xE320F000).hex())
        self.assertEqual(by_og[0x043BD930], struct.pack('<I', 0xE3A05001).hex())
        self.assertEqual(by_og[0x043BD938], struct.pack('<I', 0xE3A04301).hex())
        self.assertEqual(by_og[0x043BD93C], struct.pack('<I', 0xE3A05001).hex())
        self.assertEqual(by_og[0x043BD944], struct.pack('<I', 0xE3A0E301).hex())
        self.assertEqual(by_og[0x043BD95C], struct.pack('<I', 0xE3A0460C).hex())
        self.assertEqual(by_og[0x043BD970], struct.pack('<I', 0xE3A0361A).hex())
        self.assertEqual(by_og[0x043BD9AC], struct.pack('<I', 0x93A00000).hex())
        # Live VDECODE 36M bs / 26M fb + External OG hooks + v9.1.0 AF CDAF/240L-PDAF + 7x #0x2B CONSTRAIN_*
        self.assertEqual(by_og[0x043E4A84], struct.pack('<I', 0xE3A03624).hex())
        self.assertEqual(by_og[0x043E4AC8], struct.pack('<I', 0xE3A0361A).hex())
        for ext_va in (0x043A88F4, 0x043A9260, 0x043EDE60, 0x0447C44C, 0x0447C324, 0x043E5140, 0x0231F410):
            self.assertIn(ext_va, by_og)
        self.assertIn(0x025E1CE4, by_og)
        self.assertEqual(by_og[0x02452838], struct.pack('<I', 0x1A000006).hex())
        for va_2b in (0x01085DF8, 0x01085E74, 0x01087364, 0x010878F0, 0x01087964, 0x010879E0, 0x01087A5C):
            self.assertIn(va_2b, by_og)

        # v9.2.0 Mod2: LIVE 31-pt Gamma + LIVE 40-pt LUT + 4x Pure-AE HLG-AE hooks (0x0242A86C removed!) + ALL 19 #0x8E normalizers
        m_iq = json.loads((ROOT / 'assets/modules/gfx100-v8-flog2c-iq.json').read_text('utf-8'))
        by_iq = {p['address']: p['data'] for p in m_iq['patches']}
        self.assertIn(0x0222B71C, by_iq)
        self.assertIn(0x022248C8, by_iq)
        self.assertNotIn(0x0242A86C, by_iq)
        for va_ae in (0x025290D0, 0x025291A0, 0x024293D8, 0x02429440):
            self.assertIn(va_ae, by_iq)
        for va_8e in (
            0x01085CA4, 0x01085DF0, 0x01085EF0, 0x01085F7C, 0x0108697C, 0x010869E8, 0x01086A4C,
            0x01086BB8, 0x0108768C, 0x01087754, 0x010877B8, 0x01087818, 0x0108787C, 0x01087900,
            0x010879E8, 0x01087A64, 0x010883B0, 0x010884A8, 0x01088600,
        ):
            self.assertIn(va_8e, by_iq)

        # Profiles integrity (ONLY GFX100 profiles belong in gfx100/)
        profs = json.loads((ROOT / 'configs/profiles.json').read_text('utf-8'))
        for pn, pv in profs.items():
            self.assertEqual(pv['models'], ['GFX100'], f'Profile {pn} must be scoped to GFX100')
        for pn in ('gfx100-v8-cinema-v60', 'gfx100-v8-cinema-noosd-v60', 'gfx100-v8-og-only-v60',
                   'gfx100-v8-cinema-v90-720m', 'gfx100-v8-cinema-full-ra-v60'):
            self.assertIn(pn, profs)
            self.assertEqual(profs[pn]['revision'], 'gfx100-512-v9.2.1')

        dat100 = ROOT / 'inputs/GXUP0003.DAT'
        if dat100.is_file():
            fw = FirmwareImage(dat100, self.cfg_100)
            for pn in ('gfx100-v8-cinema-v60', 'gfx100-v8-cinema-noosd-v60', 'gfx100-v8-og-only-v60',
                       'gfx100-v8-cinema-v90-720m', 'gfx100-v8-cinema-full-ra-v60'):
                ram_buf = bytearray(fw.ram())
                FeatureModules(ROOT).apply(ram_buf, profs[pn]['modules'], config=self.cfg_100)
                self.assertEqual(len(ram_buf), ram_limit)


if __name__ == '__main__':
    unittest.main()
