"""中文模块说明：GFX100S 2.13 独立防砖安全门禁、打包边界与 v9.3.0 电影机模块全量不变量验证。"""

import copy
import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from gfx_sd.hyb2 import HybridNorImage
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
        for mod_name in (
            'ra', 'gfx100s-v9-og-dual-engine', 'gfx100s-br-720m-v90',
            'gfx100s-v10-highrate-50-60p', 'gfx100s-v10-menu-desqueeze',
            'gfx100s-v10-menu-desqueeze-ra', 'gfx100s-v10-cinema-osd',
            'gfx100s-v10-af-super-fusion', 'gfx100s-v10-sys-turbo',
            'gfx100s-v11-lsraw-video',
            'gfx100s-v12-native-ui-pro', 'gfx100s-v12-native-ui-pro-ra',
            'gfx100s-v12-cinema-pro', 'gfx100s-v12-lsraw-video',
            'gfx100s-v12-stills-computational', 'gfx100s-v12-subject-ai-cnn',
            'gfx100s-v13-native-ui-pro', 'gfx100s-v13-native-ui-pro-ra',
            'gfx100s-v13-lsraw-raid0', 'gfx100s-v13-ultra-formats',
        ):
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
        # v14.4.1 Live VDECODE: FULL stock 3x54 MiB bitstream ring restored (0x04376C7C NOT shrunk!) + fb[2]=0xB0000000 (Thumb-only pool!)
        # + V61 clock width threshold 3840->3072 (0xC00) at Thumb & Live + find_frame_in_queue anti-avalanche guard!
        self.assertNotIn(0x04376C7C, by_og, 'v14.4.1 must preserve full stock 3x54 MiB bitstream ring (0x04376C7C untouched!)')
        self.assertEqual(by_og[0x04376CA4], struct.pack('<I', 0xE3A024B0).hex())
        self.assertEqual(by_og[0x04376CC0], struct.pack('<I', 0xE3A0361A).hex())
        self.assertEqual(by_og[0x0434FAAC], struct.pack('<I', 0xE3520C0C).hex())
        self.assertEqual(by_og[0x0434FAB0], struct.pack('<I', 0x33A00000).hex())
        self.assertEqual(by_og[0x04376D50], struct.pack('<I', 0xE3530C0C).hex())
        self.assertEqual(by_og[0x04376D58], struct.pack('<I', 0x33A00000).hex())
        self.assertEqual(by_og[0x0437B3BC], struct.pack('<I', 0xE320F000).hex())
        self.assertIn(0x0437B3E0, by_og)
        fbs = struct.unpack_from('<4I', bytes.fromhex(by_og[0x044EF610]), 0)
        self.assertEqual(fbs[2], 0xB0000000)
        self.assertFalse(fbs[2] < 0x78D00000 and fbs[2] + 0x01A00000 > 0x76D06000, f'VDECODE fb[2] overlaps 0x76D06000: {hex(fbs[2])}')
        # v9.1.0 AF CDAF/240L-PDAF + 7x #0x2B CONSTRAIN_* + SD-boot 50ms cold power-cycle reset
        self.assertIn(0x02554068, by_og)
        self.assertEqual(by_og[0x023C3E30], struct.pack('<I', 0x1A000006).hex())
        for va_2b in (0x01025DBC, 0x01025E38, 0x01027328, 0x010278B4, 0x01027928, 0x010279A4, 0x01027A20):
            self.assertIn(va_2b, by_og)
        for va_sd in (0x01410A00, 0x011F0404, 0x011EB354):
            self.assertNotIn(va_sd, by_og, f'Banned clock-gated SDHCI MMIO / pin-teardown SD stub must NEVER be present: 0x{va_sd:08X}!')
        # v13.2.2 Non-shadowing +16 CCDTG/OB hooks & single-line w=560 native FDL specs!
        for va_16 in (0x025097B0, 0x0250CF18, 0x0235C30C):
            self.assertIn(va_16, by_og, f'v13.2.2 non-shadowing +16 CCDTG/OB hook missing: 0x{va_16:08X}')
        for va_0 in (0x025097A0, 0x0250CF08, 0x0235C2FC):
            self.assertNotIn(va_0, by_og, f'Shadowed +0 CCDTG/OB hook must NOT be present: 0x{va_0:08X}')
        fdl_blob = bytes.fromhex(by_og[0x04003950])
        for fidx in (0, 1, 3, 4):
            self.assertEqual(struct.unpack_from('<hb', fdl_blob, fidx * 8), (560, 1))
        self.assertEqual(by_og[0x041451E0], struct.pack('<H', 330).hex())

        # v9.3.0 Mod2: True-Color F-Gamut C (CCM[12]+FG_TO_FGC_Q10+ChromaMat/Luma-Chroma bypass) + LIVE 31/40-pt LUT + 4x Pure-AE HLG-AE hooks + ALL 19 #0x8E normalizers
        m_iq = json.loads((ROOT / 'assets/modules/gfx100s-v9-flog2c-iq.json').read_text('utf-8'))
        by_iq = {p['address']: p['data'] for p in m_iq['patches']}
        self.assertIn(0x0219A508, by_iq)
        self.assertIn(0x021936B4, by_iq)
        self.assertNotIn(0x0239BE34, by_iq)
        self.assertNotIn(0x02165528, by_iq, 'BUG-143-SS14: rogue unconditional 0x5D/0x63 shutter_180 hook must NEVER be present!')
        for va_color in (0x02194718, 0x02194DE8, 0x0219A800, 0x0219A8F8):
            self.assertIn(va_color, by_iq)
        self.assertIn(struct.pack('<9h', 825, 161, 38, 46, 875, 103, 0, 26, 998).hex(), by_iq[0x01820700])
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
            self.assertEqual(profs[pn]['revision'], 'gfx100s-213-v9.3.0')

        dat100s = ROOT / 'inputs/GXUP0004.DAT'
        if dat100s.is_file():
            fw = FirmwareImage(dat100s, self.cfg_100s)
            for pn in ('gfx100s-v9-cinema-v60', 'gfx100s-v9-cinema-noosd-v60', 'gfx100s-v9-og-only-v60',
                       'gfx100s-v9-cinema-v90-720m', 'gfx100s-v9-cinema-full-ra-v60',
                       'gfx100s-v10-apex-v60', 'gfx100s-v10-apex-v90-720m', 'gfx100s-v10-apex-full-ra-v60',
                       'gfx100s-v11-lsraw-v60', 'gfx100s-v11-lsraw-v90-720m', 'gfx100s-v11-lsraw-full-ra-v60',
                       'gfx100s-v12-apex-v60', 'gfx100s-v12-apex-v90-720m', 'gfx100s-v12-apex-full-ra-v60',
                       'gfx100s-v13-apex-v60', 'gfx100s-v13-apex-v90-720m', 'gfx100s-v13-apex-full-ra-v60',
                       'gfx100s-v14-apex-v60', 'gfx100s-v14-apex-v90', 'gfx100s-v14-apex-full-ra-v60'):
                ram_buf = bytearray(fw.ram())
                FeatureModules(ROOT).apply(ram_buf, profs[pn]['modules'], config=self.cfg_100s)
                exp_len = max(
                    [ram_limit] + [
                        json.loads((ROOT / f'assets/modules/{mn}.json').read_text('utf-8')).get('output_bytes', ram_limit)
                        for mn in profs[pn]['modules']
                    ]
                )
                self.assertEqual(len(ram_buf), exp_len)

    def test_gfx100s_v10_apex_modules_collision_hyb2_and_early_led_guards(self):
        """方法说明：校验 GFX100S 2.13 全部 v10.0.0 模块不变量、零碰撞矩阵、HYB2 防护门禁与早亮绿灯校验。"""
        v10_core = (
            'gfx100s-v10-highrate-50-60p',
            'gfx100s-v10-menu-desqueeze',
            'gfx100s-v10-cinema-osd',
            'gfx100s-v10-af-super-fusion',
            'gfx100s-v10-sys-turbo',
        )
        ram_limit = self.cfg_100s['ram_bytes']
        mod_bytes = {}
        for mod_name in v10_core + ('gfx100s-v10-menu-desqueeze-ra',):
            m = json.loads((ROOT / f'assets/modules/{mod_name}.json').read_text('utf-8'))
            self.assertEqual(m['model'], 'GFX100S')
            self.assertEqual(m['firmware'], '2.13')
            self.assertIn(m['version'], ('v10.0.0', 'v11.0.0'))
            self.assertEqual(m['kind'], 'patches')
            self.assertGreater(len(m['patches']), 0)
            s = set()
            for p in m['patches']:
                raw = bytes.fromhex(p['data'])
                end = p['address'] + len(raw)
                self.assertLessEqual(end, ram_limit)
                self.assertFalse(p['address'] < 0x00990000 and end > 0x00860000)
                s.update(range(p['address'], end))
            mod_bytes[mod_name] = s

        for i, a in enumerate(v10_core):
            for b in v10_core[i + 1:]:
                self.assertEqual(len(mod_bytes[a] & mod_bytes[b]), 0, f'{a} overlaps {b}')

        m_ra_menu = json.loads((ROOT / 'assets/modules/gfx100s-v10-menu-desqueeze-ra.json').read_text('utf-8'))
        self.assertIn('ra', m_ra_menu['requires'])
        by_rm = {p['address']: p['old'] for p in m_ra_menu['patches']}
        self.assertEqual(by_rm[0x03FD1B00], '04f01fe560018600')

        loader = SdLoader(ROOT, self.cfg_100s)
        with self.assertRaises(ValueError):
            loader.verified_green_led_writes(bytes(ram_limit))
        with self.assertRaises(ValueError):
            HybridNorImage.verify(bytes(0x40100))

        profs = json.loads((ROOT / 'configs/profiles.json').read_text('utf-8'))
        for pn in ('gfx100s-v10-apex-v60', 'gfx100s-v10-apex-v90-720m', 'gfx100s-v10-apex-full-ra-v60'):
            self.assertIn(pn, profs)
            self.assertEqual(profs[pn]['revision'], 'gfx100s-213-v10.0.0')
            self.assertIn('gfx100s-v10-highrate-50-60p', profs[pn]['modules'])
            self.assertIn('gfx100s-v10-af-super-fusion', profs[pn]['modules'])
            self.assertIn('gfx100s-v10-sys-turbo', profs[pn]['modules'])

    def test_gfx100s_v11_lsraw_video_module_and_profiles(self):
        """方法说明：校验 GFX100S 2.13 v11.0.0 硬件 LSRAW 压缩内录 RAW 模块的零 NEON/VFP 审计、零碰撞矩阵及配置完整性。"""
        m = json.loads((ROOT / 'assets/modules/gfx100s-v11-lsraw-video.json').read_text('utf-8'))
        self.assertEqual(m['model'], 'GFX100S')
        self.assertEqual(m['firmware'], '2.13')
        self.assertEqual(m['version'], 'v11.0.0')
        self.assertEqual(m['kind'], 'patches')
        aud = m['audit']
        self.assertEqual((aud['neon'], aud['vfp_d16_insns'], aud['d16_31'], aud['undefs']), (0, 0, 0, 0))
        ram_limit = self.cfg_100s['ram_bytes']
        v11_bytes = set()
        for p in m['patches']:
            raw = bytes.fromhex(p['data'])
            end = p['address'] + len(raw)
            self.assertLessEqual(end, ram_limit)
            self.assertFalse(p['address'] < 0x00990000 and end > 0x00860000)
            v11_bytes.update(range(p['address'], end))

        for other in (
            'gfx100s-v9-og-dual-engine', 'gfx100s-v9-flog2c-iq', 'gfx100s-v10-highrate-50-60p',
            'gfx100s-v10-menu-desqueeze', 'gfx100s-v10-menu-desqueeze-ra', 'gfx100s-v10-cinema-osd',
            'gfx100s-v10-af-super-fusion', 'gfx100s-v10-sys-turbo', 'gfx100s-br-720m-v90',
        ):
            om = json.loads((ROOT / f'assets/modules/{other}.json').read_text('utf-8'))
            ob = set()
            for p in om['patches']:
                ob.update(range(p['address'], p['address'] + len(bytes.fromhex(p['data']))))
            self.assertEqual(len(v11_bytes & ob), 0, f'gfx100s-v11-lsraw-video overlaps {other}')

        profs = json.loads((ROOT / 'configs/profiles.json').read_text('utf-8'))
        for pn in ('gfx100s-v11-lsraw-v60', 'gfx100s-v11-lsraw-v90-720m', 'gfx100s-v11-lsraw-full-ra-v60'):
            self.assertIn(pn, profs)
            self.assertEqual(profs[pn]['revision'], 'gfx100s-213-v11.0.0')
            self.assertIn('gfx100s-v11-lsraw-video', profs[pn]['modules'])

    def test_gfx100s_v12_all_four_groups_collision_and_audit_guards(self):
        """方法说明：校验 GFX100S 2.13 v12.0.0 全部四大王炸组模块的零 NEON/VFP/D16..31 审计、零低端碰撞及配置完整性。"""
        v12_mods = (
            'gfx100s-v12-native-ui-pro',
            'gfx100s-v12-cinema-pro',
            'gfx100s-v12-lsraw-video',
            'gfx100s-v12-stills-computational',
            'gfx100s-v12-subject-ai-cnn',
        )
        ram_limit = self.cfg_100s['ram_bytes']
        mod_bytes = {}
        for mod_name in v12_mods + ('gfx100s-v12-native-ui-pro-ra',):
            m = json.loads((ROOT / f'assets/modules/{mod_name}.json').read_text('utf-8'))
            self.assertEqual(m['model'], 'GFX100S')
            self.assertEqual(m['firmware'], '2.13')
            self.assertIn(m['version'], ('v12.0.0', 'v14.0.0', 'v14.1.0', 'v14.2.0', 'v14.3.0', 'v14.4.0', 'v14.4.1', 'v14.5.0', 'v15.0.0'))
            aud = m['audit']
            self.assertEqual((aud['neon'], aud['vfp_d16_insns'], aud['d16_31'], aud['undefs']), (0, 0, 0, 0))
            s = set()
            for p in m['patches']:
                raw = bytes.fromhex(p['data'])
                end = p['address'] + len(raw)
                self.assertLessEqual(end, ram_limit)
                self.assertFalse(p['address'] < 0x00990000 and end > 0x00860000)
                s.update(range(p['address'], end))
            mod_bytes[mod_name] = s

        for i, a in enumerate(v12_mods):
            for b in v12_mods[i + 1:]:
                self.assertEqual(len(mod_bytes[a] & mod_bytes[b]), 0, f'{a} overlaps {b}')

        # Verify zero overlap against ra/fc records AND v9/v10 co-installed modules!
        # For -ra variant ONLY, intentional chaining is restricted strictly to the 5 RA icon/measure hooks
        # and the 4 Film Sim MenuTable header pointers (cloning REALA ACE + FORTE CHROME + appending Pro Looks).
        ra_chain_allow = set()
        for va in (0x03FD1990, 0x03FD19EC, 0x03FD1A48, 0x03FD1AA4, 0x03FD1B00,
                   0x0150F984, 0x0152A14C, 0x0153A8DC, 0x0153A8FC):
            ra_chain_allow.update(range(va, va + 8))
        fc_chain_allow = set()
        for va in (0x0150F984, 0x0152A14C, 0x0153A8DC, 0x0153A8FC):
            fc_chain_allow.update(range(va, va + 8))
        for base_n in ('ra', 'fc'):
            bm = json.loads((ROOT / f'assets/modules/{base_n}.json').read_text('utf-8'))
            bs = set()
            for addr, _, sz in bm['records']:
                bs.update(range(addr, addr + sz))
            for mod_name in ('gfx100s-v12-native-ui-pro-ra', 'gfx100s-v12-cinema-pro', 'gfx100s-v12-lsraw-video', 'gfx100s-v12-stills-computational', 'gfx100s-v12-subject-ai-cnn'):
                ov = mod_bytes[mod_name] & bs
                if mod_name == 'gfx100s-v12-native-ui-pro-ra':
                    allow = ra_chain_allow if base_n == 'ra' else fc_chain_allow
                    self.assertTrue(ov.issubset(allow), f'Unexpected {mod_name} overlap with {base_n}: {[hex(x) for x in sorted(ov - allow)[:8]]}')
                else:
                    self.assertEqual(len(ov), 0, f'{mod_name} overlaps {base_n} records!')

        for co_mod in ('gfx100s-v9-og-dual-engine', 'gfx100s-v9-flog2c-iq', 'gfx100s-v10-highrate-50-60p',
                       'gfx100s-v10-af-super-fusion', 'gfx100s-v10-sys-turbo', 'gfx100s-br-720m-v90'):
            om = json.loads((ROOT / f'assets/modules/{co_mod}.json').read_text('utf-8'))
            ob = set()
            for p in om['patches']:
                ob.update(range(p['address'], p['address'] + len(bytes.fromhex(p['data']))))
            for mod_name in v12_mods:
                self.assertEqual(len(mod_bytes[mod_name] & ob), 0, f'{mod_name} overlaps {co_mod}')

        profs = json.loads((ROOT / 'configs/profiles.json').read_text('utf-8'))
        for pn in ('gfx100s-v12-apex-v60', 'gfx100s-v12-apex-v90-720m', 'gfx100s-v12-apex-full-ra-v60'):
            self.assertIn(pn, profs)
            self.assertEqual(profs[pn]['revision'], 'gfx100s-213-v12.0.0')
            for req in ('gfx100s-v12-cinema-pro', 'gfx100s-v12-lsraw-video', 'gfx100s-v12-stills-computational', 'gfx100s-v12-subject-ai-cnn'):
                self.assertIn(req, profs[pn]['modules'])

        # Guard ALL v12 runtime scratch/state/LUT/code/BSS ranges strictly outside stock R00..R09 AND Seg 3/4 live BSS!
        stock_regs = [(r['address'], r['address'] + r['decoded_size']) for r in self.cfg_100s['regions']]
        seg_bss_forbidden = ((0x00E44D80, 0x00E7D600), (0x00F20400, 0x00F7D600))
        v12_rt = (
            (0x00ED0000, 0x00ED8800), (0x00EE0000, 0x00EE8800), (0x00EF0000, 0x00EF8800),
            (0x00F00000, 0x00F20000), (0x00F94000, 0x00FAB000), (0x00FC8000, 0x00FF6000),
        )
        for lo, hi in v12_rt:
            for rlo, rhi in stock_regs + list(seg_bss_forbidden):
                self.assertFalse(lo < rhi and rlo < hi, f'v12 range [0x{lo:08X}..0x{hi:08X}) overlaps stock/BSS [0x{rlo:08X}..0x{rhi:08X})!')

    def test_gfx100s_v13_ultra_raid0_native_ui_guards(self):
        """方法说明：校验 GFX100S 2.13 v13.0.0 全套模块（原生格式切换器、双卡 RAID-0、六大超采格式）的零 NEON/VFP、零非法碰撞、PB1/PB2 3072 与配置完整性。"""
        v13_mods = (
            'gfx100s-v13-native-ui-pro',
            'gfx100s-v13-lsraw-raid0',
            'gfx100s-v13-ultra-formats',
            'gfx100s-v12-cinema-pro',
            'gfx100s-v12-subject-ai-cnn',
        )
        ram_limit = self.cfg_100s['ram_bytes']
        mod_bytes = {}
        for mod_name in ('gfx100s-v13-native-ui-pro', 'gfx100s-v13-native-ui-pro-ra',
                         'gfx100s-v13-lsraw-raid0', 'gfx100s-v13-ultra-formats'):
            m = json.loads((ROOT / f'assets/modules/{mod_name}.json').read_text('utf-8'))
            self.assertEqual(m['model'], 'GFX100S')
            self.assertEqual(m['firmware'], '2.13')
            self.assertIn(m['version'], ('v14.0.0', 'v14.1.0', 'v14.2.0', 'v14.3.0', 'v14.4.0', 'v14.4.1', 'v14.5.0', 'v15.0.0'))
            aud = m['audit']
            self.assertEqual((aud['neon'], aud['vfp_d16_insns'], aud['d16_31'], aud['undefs']), (0, 0, 0, 0))
            s = set()
            for p in m['patches']:
                raw = bytes.fromhex(p['data'])
                end = p['address'] + len(raw)
                self.assertLessEqual(end, ram_limit)
                self.assertFalse(p['address'] < 0x00990000 and end > 0x00860000)
                s.update(range(p['address'], end))
            mod_bytes[mod_name] = s
        for mod_name in ('gfx100s-v12-cinema-pro', 'gfx100s-v12-subject-ai-cnn'):
            m = json.loads((ROOT / f'assets/modules/{mod_name}.json').read_text('utf-8'))
            s = set()
            for p in m['patches']:
                s.update(range(p['address'], p['address'] + len(bytes.fromhex(p['data']))))
            mod_bytes[mod_name] = s

        for i, a in enumerate(v13_mods):
            for b in v13_mods[i + 1:]:
                self.assertEqual(len(mod_bytes[a] & mod_bytes[b]), 0, f'{a} overlaps {b}')

        # Verify v13-ultra-formats fixed VU13 header @ 0x00EF0000 (strictly inside HYB2 SLOT_A < 0x00F00000!) & zero 4096x3072 overflow
        m_ul = json.loads((ROOT / 'assets/modules/gfx100s-v13-ultra-formats.json').read_text('utf-8'))
        by_ul = {p['address']: bytes.fromhex(p['data']) for p in m_ul['patches']}
        self.assertEqual(struct.unpack_from('<I', by_ul[0x00EF0000], 0)[0], 0x33315556)
        self.assertLess(0x00EF0000 + len(by_ul[0x00EF0000]), 0x00F00000, 'v13-ultra-formats must sit strictly inside HYB2 SLOT_A!')
        self.assertNotIn(0x0433B28C, by_ul, 'v13.2.0 must keep stock 2880 playback cap (no 4096x3072 ch28 overflow!)')
        self.assertNotIn(0x04380058, by_ul, 'v13.2.0 must keep stock 2880 playback cap (no 4096x3072 ch28 overflow!)')
        self.assertIn(0x021936C0, by_ul, 'v13-ultra-formats must wire Topaz XP4 40-pt DR/DCG hook @ 0x021936C0')
        self.assertIn(0x012DAF3C, by_ul, 'v14-ultra-formats must wire 3200x2400 OG 50/60P getW hook @ 0x012DAF3C')
        self.assertIn(0x012DB0AC, by_ul, 'v14-ultra-formats must wire 3200x2400 OG 50/60P getH hook @ 0x012DB0AC')
        self.assertIn(0x0233D654, by_ul, 'v14-ultra-formats must wire runtime BITRATE PRO hook @ 0x0233D654')
        self.assertEqual(m_ul['version'], 'v15.0.0')
        for tva in (0x01289EB4, 0x0238F9E8, 0x0238FAC4, 0x0254650C, 0x022AA5A4):
            self.assertIn(tva, by_ul, f'v15.0.0 ultra-formats missing post-boot turbo/guard/CPUKIZ hook @0x{tva:08X}')
        self.assertIn(0x022F3DB8, by_ul, 'v14.4.1 ultra-formats must wire safe clarity_resize hook @ 0x022F3DB8')
        self.assertEqual(len(by_ul[0x022F3DB8]), 8)
        self.assertEqual(struct.unpack_from('<I', by_ul[0x022F3DB8], 0)[0], 0xE51FF004, 'clarity_resize must NOT be raw mov r0,#0; bx lr!')
        m_st = json.loads((ROOT / 'assets/modules/gfx100s-v12-stills-computational.json').read_text('utf-8'))
        by_st = {p['address']: bytes.fromhex(p['data']) for p in m_st['patches']}
        self.assertEqual(struct.unpack_from('<I', by_st[0x022F3DB8], 0)[0], 0xE51FF004)
        self.assertIn(0x00EF8000, by_ul, 'v14-ultra-formats must explicitly zero-init .bss @ 0x00EF8000')

        # v14.5: LCDC1 PIC1_POS desqueeze hook wired; dead PIC0_POS (0x0126950C) removed!
        m_cp = json.loads((ROOT / 'assets/modules/gfx100s-v12-cinema-pro.json').read_text('utf-8'))
        by_cp = {p['address']: bytes.fromhex(p['data']) for p in m_cp['patches']}
        self.assertEqual(m_cp['version'], 'v15.0.0')
        self.assertNotIn(0x0126950C, by_cp, 'v14.5 cinema-pro must remove dead LCDC1 PIC0_POS hook')
        self.assertIn(0x012695DC, by_cp, 'v14.5 cinema-pro must wire LCDC1 PIC1_POS desqueeze hook')
        self.assertNotIn(0x0126951C, by_cp, 'v14.1 cinema-pro must NOT hook PIC0_SIZE (corrupted PIC0_SCALE!)')
        self.assertNotIn(0x012695EC, by_cp, 'v14.1 cinema-pro must NOT hook PIC1_SIZE (corrupted PIC1_SCALE!)')
        self.assertIn(0x00EE8000, by_cp, 'v14.1 cinema-pro must explicitly zero-init .bss @ 0x00EE8000')

        # Guard P0-1/P0-2/P0-3 in v13-native-ui-pro[-ra]: fn_dof_main callsite patched (callee untouched) + all 4 RA icon chains present!
        for ui_n, is_ra in (('gfx100s-v13-native-ui-pro', False), ('gfx100s-v13-native-ui-pro-ra', True)):
            m_ui = json.loads((ROOT / f'assets/modules/{ui_n}.json').read_text('utf-8'))
            by_ui = {p['address']: bytes.fromhex(p['data']) for p in m_ui['patches']}
            self.assertEqual(m_ui['version'], 'v15.0.0')
            for r9va in (0x03FD2C60, 0x03FD2D1C, 0x03FD30A8, 0x0117B008, 0x0117B1C8):
                self.assertIn(r9va, by_ui, f'{ui_n} missing v15.0.0 UI turbo/repeat patch @0x{r9va:08X}')
            self.assertIn(0x03FCE294, by_ui, f'{ui_n} must expand arena strlen cap 64->255 @ 0x03FCE294')
            self.assertEqual(by_ui[0x03FCE294], struct.pack('<I', 0xE35000FF))
            self.assertIn('录制格式 MOV/RAW'.encode('utf-8') + b'\x1fREC MOV / RAW', by_ui[0x00EA0000])
            self.assertIn('4K全开门 24P 10b MOV'.encode('utf-8') + b'\x1f4K OG 24P OS 10b MOV', by_ui[0x00EA0000])
            self.assertIn('2K DCI 50P 超采 MOV'.encode('utf-8') + b'\x1f2K DCI 50P OS MOV', by_ui[0x00EA0000])
            self.assertIn('4K宽幅XPAN 12b 45M RAW'.encode('utf-8') + b'\x1f4K XPAN 44mm 45M RAW', by_ui[0x00EA0000])
            self.assertIn('4K全开门 12b 无损双RAW'.encode('utf-8') + b'\x1f4K OG 12b Lossless 2SD', by_ui[0x00EA0000])
            self.assertIn('监看红框波形'.encode('utf-8') + b'\x1fCINEMA SCOPES', by_ui[0x00EA0000])
            self.assertIn('红框+波形(可触屏拖动)'.encode('utf-8') + b'\x1fFRAME+WF (Touch Drag)', by_ui[0x00EA0000])
            self.assertIn('变形反挤压'.encode('utf-8') + b'\x1fANAMORPHIC DESQ', by_ui[0x00EA0000])
            self.assertNotIn('RAW存储模式'.encode('utf-8'), by_ui[0x00EA0000])
            self.assertNotIn(b'3.8K', by_ui[0x00EA0000])
            self.assertNotIn('稳录'.encode('utf-8'), by_ui[0x00EA0000])
            self.assertIn(0x020DF2BC, by_ui, f'{ui_n} must hook fn_dof_main callsite 0x020DF2BC')
            self.assertNotIn(0x020B2A54, by_ui, f'{ui_n} must NEVER overwrite callee entry 0x020B2A54')
            self.assertIn(0x020E2E60, by_ui, f'{ui_n} must hook fn_dof_allow 0x020E2E60')
            self.assertIn(0x00EB8000, by_ui, f'{ui_n} must explicitly zero-init .bss @ 0x00EB8000')
            self.assertIn(0x00F18000, by_ui, f'{ui_n} must explicitly zero-init V12_STATE @ 0x00F18000')
            # v14.0.0: Page-1 placement (right after MOVIE MODE at idx 1..5: REC FORMAT PRO, RAW STORAGE PRO, BITRATE PRO, DR/DCG PRO, CINEMA SCOPES)
            self.assertIn(0x0151A098 + 20, by_ui)
            self.assertIn(0x015180E0 + 20, by_ui)
            self.assertIn(0x01517E20 + 20, by_ui)
            mv_ent_va = struct.unpack_from('<I', by_ui[0x0151A098 + 20], 0)[0]
            mv_off = mv_ent_va - 0x00EA0000
            ui_arena = by_ui[0x00EA0000]
            self.assertEqual(
                [struct.unpack_from('<I', ui_arena, mv_off + k * 8)[0] for k in (1, 2, 3, 4)],
                [0x306, 0x318, 0x310, 0x301],
                f'{ui_n} must mount unified REC MOV/RAW / BITRATE PRO / DR-DCG PRO / CINEMA SCOPES on MOVIE Page 1!',
            )
            if is_ra:
                ui_code = by_ui[0x00EB0000]
                for tgt in (0x00860000, 0x00860008, 0x00860010, 0x00860018, 0x00860160):
                    self.assertIn(struct.pack('<I', tgt), ui_code, f'{ui_n} missing RA chain literal 0x{tgt:08X}')

        # Check co-installed modules: 0 bytes of overlap across ALL v13/v14 modules!
        for co_mod in ('gfx100s-v9-og-dual-engine', 'gfx100s-v9-flog2c-iq', 'gfx100s-v10-highrate-50-60p',
                       'gfx100s-v10-af-super-fusion'):
            om = json.loads((ROOT / f'assets/modules/{co_mod}.json').read_text('utf-8'))
            ob = set()
            for p in om['patches']:
                ob.update(range(p['address'], p['address'] + len(bytes.fromhex(p['data']))))
            for mod_name in ('gfx100s-v13-native-ui-pro', 'gfx100s-v13-lsraw-raid0', 'gfx100s-v13-ultra-formats'):
                ov = mod_bytes[mod_name] & ob
                self.assertEqual(len(ov), 0, f'{mod_name} overlaps {co_mod}')

        # Verify RA/FC chain allowlist
        ra_chain_allow = set()
        for va in (0x03FD1990, 0x03FD19EC, 0x03FD1A48, 0x03FD1AA4, 0x03FD1B00,
                   0x0150F984, 0x0152A14C, 0x0153A8DC, 0x0153A8FC):
            ra_chain_allow.update(range(va, va + 8))
        fc_chain_allow = set()
        for va in (0x0150F984, 0x0152A14C, 0x0153A8DC, 0x0153A8FC):
            fc_chain_allow.update(range(va, va + 8))
        for base_n in ('ra', 'fc'):
            bm = json.loads((ROOT / f'assets/modules/{base_n}.json').read_text('utf-8'))
            bs = set()
            for addr, _, sz in bm['records']:
                bs.update(range(addr, addr + sz))
            for mod_name in ('gfx100s-v13-native-ui-pro-ra', 'gfx100s-v13-lsraw-raid0', 'gfx100s-v13-ultra-formats'):
                ov = mod_bytes[mod_name] & bs
                if mod_name == 'gfx100s-v13-native-ui-pro-ra':
                    allow = ra_chain_allow if base_n == 'ra' else fc_chain_allow
                    self.assertTrue(ov.issubset(allow))
                else:
                    self.assertEqual(len(ov), 0, f'{mod_name} overlaps {base_n}')

        profs = json.loads((ROOT / 'configs/profiles.json').read_text('utf-8'))
        for pn in ('gfx100s-v13-apex-v60', 'gfx100s-v13-apex-v90-720m', 'gfx100s-v13-apex-full-ra-v60',
                   'gfx100s-v14-apex-v60', 'gfx100s-v14-apex-v90', 'gfx100s-v14-apex-full-ra-v60'):
            self.assertIn(pn, profs)
            self.assertEqual(profs[pn]['revision'], 'gfx100s-213-v15.0.0')
            self.assertNotIn('gfx100s-v10-sys-turbo', profs[pn]['modules'],
                             f'{pn} must NOT include gfx100s-v10-sys-turbo (Stage 8F real-HW cold-boot zero-interference guard)!')
            self.assertNotIn('gfx100s-br-720m-v90', profs[pn]['modules'],
                             f'{pn} must NOT co-install static br-720m-v90 (superseded by live BITRATE PRO in v13-ultra-formats)!')
            for req in ('gfx100s-v12-cinema-pro', 'gfx100s-v13-lsraw-raid0', 'gfx100s-v13-ultra-formats', 'gfx100s-v12-subject-ai-cnn'):
                self.assertIn(req, profs[pn]['modules'])

        # Guard ALL v13 SDRAM arenas strictly outside stock R00..R09 AND Seg 3/4 live BSS!
        stock_regs = [(r['address'], r['address'] + r['decoded_size']) for r in self.cfg_100s['regions']]
        seg_bss_forbidden = ((0x00E44D80, 0x00E7D600), (0x00F20400, 0x00F7D600))
        v13_rt = (
            (0x00EA0000, 0x00EC0000), (0x00ED0000, 0x00ED9000), (0x00EE0000, 0x00EE8800),
            (0x00EF0000, 0x00F00000), (0x00F00000, 0x00F20000), (0x00FC8000, 0x00FF6000),
        )
        for lo, hi in v13_rt:
            for rlo, rhi in stock_regs + list(seg_bss_forbidden):
                self.assertFalse(lo < rhi and rlo < hi, f'v13 range [0x{lo:08X}..0x{hi:08X}) overlaps stock/BSS [0x{rlo:08X}..0x{rhi:08X})!')
        for mod_name in v13_mods:
            for slo, shi in seg_bss_forbidden:
                self.assertFalse(any(slo <= a < shi for a in mod_bytes[mod_name]), f'{mod_name} touches Seg3/Seg4 BSS!')

        # Permanent Stage 8F Real-HW Cold-Boot Zero-Interference & R7->XN-R8 MMU guards!
        # NO v13-apex-* module may patch R0/R1 (< 0x000A0000), early-boot R7 libc/EEPROM/SPI4,
        # turbo arena (0x00EC0000..0x00ECFFFF), or branch from R7 into XN=1 R8/R9 (>= 0x01F50000)!
        def is_exec_r7_early(va):
            return (0x00004000 <= va < 0x01411000) or (0x01775000 <= va < 0x01776000)

        banned_cold_boot = {
            0x00059224, 0x0005B2A0,
            0x0129D568, 0x0129D578, 0x0129D5C4,
            0x012B9FBC, 0x012BA18C, 0x012BA1B4,
            0x02393774, 0x023938A8,
        }
        for mn in profs['gfx100s-v13-apex-v60']['modules'] + ['gfx100s-v13-native-ui-pro-ra', 'gfx100s-br-720m-v90']:
            dm = json.loads((ROOT / f'assets/modules/{mn}.json').read_text('utf-8'))
            for p in dm.get('patches', []):
                a = p['address']
                b = bytes.fromhex(p['data'])
                e = a + len(b)
                self.assertGreaterEqual(
                    a, 0x000A0000,
                    f'Stage 8F-1 R0/R1 guard: {mn} must NEVER patch R0/R1 @0x{a:08X}!',
                )
                self.assertNotIn(
                    a, banned_cold_boot,
                    f'Stage 8F-2/3 cold-boot guard: {mn} must NEVER hook 0x{a:08X}!',
                )
                self.assertFalse(
                    a < 0x00ED0000 and 0x00EC0000 < e,
                    f'Stage 8F-5 turbo-arena guard: {mn} touches retired 0x00EC0000..0x00ECFFFF @0x{a:08X}!',
                )
                if len(b) not in (4, 8) or not is_exec_r7_early(a):
                    continue
                w0 = struct.unpack_from('<I', b, 0)[0]
                tgt = None
                if len(b) == 4 and ((w0 >> 24) & 0xF) in (0xA, 0xB):
                    im = w0 & 0xFFFFFF
                    if im & 0x800000:
                        im -= 0x1000000
                    tgt = a + 8 + (im << 2)
                elif len(b) == 8 and w0 == 0xE51FF004:
                    tgt = struct.unpack_from('<I', b, 4)[0]
                if tgt is not None:
                    self.assertTrue(
                        is_exec_r7_early(tgt),
                        f'R7->XN-R8 MMU violation in {mn}: 0x{a:08X} -> 0x{tgt:08X} ({p.get("note", "")})',
                    )


if __name__ == '__main__':
    unittest.main()
