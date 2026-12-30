"""中文模块说明：GFX100 5.12 独立防砖安全门禁、打包边界与 v9.3.0 电影机模块全量不变量验证。"""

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
            'gfx100-v10-highrate-50-60p', 'gfx100-v10-menu-desqueeze',
            'gfx100-v10-menu-desqueeze-ra', 'gfx100-v10-cinema-osd',
            'gfx100-v10-af-super-fusion', 'gfx100-v10-sys-turbo',
            'gfx100-v11-lsraw-video',
            'gfx100-v12-native-ui-pro', 'gfx100-v12-native-ui-pro-ra',
            'gfx100-v12-cinema-pro', 'gfx100-v12-lsraw-video',
            'gfx100-v12-stills-computational', 'gfx100-v12-subject-ai-cnn',
            'gfx100-v13-native-ui-pro', 'gfx100-v13-native-ui-pro-ra',
            'gfx100-v13-lsraw-raid0', 'gfx100-v13-ultra-formats',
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
        # v14.4.1 Live VDECODE: FULL stock 3x54 MiB bitstream ring restored (0x043E4A84 NOT shrunk!) + fb[2]=0xB0000000 (Thumb-only pool, 0 MasterMem overlap!)
        # + V61 clock width threshold 3840->3072 (0xC00) at Thumb & Live + find_frame_in_queue anti-avalanche guard + External OG hooks + AF/7x #0x2B!
        self.assertNotIn(0x043E4A84, by_og, 'v14.4.1 must preserve full stock 3x54 MiB bitstream ring (0x043E4A84 untouched!)')
        self.assertEqual(by_og[0x043E4AAC], struct.pack('<I', 0xE3A024B0).hex())
        self.assertEqual(by_og[0x043E4AC8], struct.pack('<I', 0xE3A0361A).hex())
        self.assertEqual(by_og[0x043BD994], struct.pack('<I', 0xE3520C0C).hex())
        self.assertEqual(by_og[0x043BD998], struct.pack('<I', 0x33A00000).hex())
        self.assertEqual(by_og[0x043E4B58], struct.pack('<I', 0xE3530C0C).hex())
        self.assertEqual(by_og[0x043E4B60], struct.pack('<I', 0x33A00000).hex())
        self.assertEqual(by_og[0x043E91C4], struct.pack('<I', 0xE320F000).hex())
        self.assertIn(0x043E91E8, by_og)
        fbs = struct.unpack_from('<4I', bytes.fromhex(by_og[0x0447C44C]), 0)
        self.assertEqual(fbs[2], 0xB0000000)
        self.assertFalse(fbs[2] < 0x78D00000 and fbs[2] + 0x01A00000 > 0x76D06000, f'VDECODE fb[2] overlaps 0x76D06000: {hex(fbs[2])}')
        for va_bs_stock in (0x0447C324, 0x043E5140):
            self.assertNotIn(va_bs_stock, by_og, f'v14.4.1 must preserve stock 3x54 MiB bitstream ring @ 0x{va_bs_stock:08X}!')
        for ext_va in (0x043A88F4, 0x043A9260, 0x043EDE60, 0x0447C44C, 0x0231F410):
            self.assertIn(ext_va, by_og)
        self.assertIn(0x025E1CE4, by_og)
        self.assertEqual(by_og[0x02452838], struct.pack('<I', 0x1A000006).hex())
        for va_2b in (0x01085DF8, 0x01085E74, 0x01087364, 0x010878F0, 0x01087964, 0x010879E0, 0x01087A5C):
            self.assertIn(va_2b, by_og)
        for va_sd in (0x01FBCA80, 0x00EED000, 0x01254B68, 0x0124FAB8):
            self.assertNotIn(va_sd, by_og, f'Banned clock-gated SDHCI MMIO / pin-teardown / XN-R8 SD stub must NEVER be present: 0x{va_sd:08X}!')
        # v13.2.2 Non-shadowing +16 CCDTG/OB hooks & single-line w=560 native FDL specs!
        for va_16 in (0x02597428, 0x0259AB68, 0x023EB238):
            self.assertIn(va_16, by_og, f'v13.2.2 non-shadowing +16 CCDTG/OB hook missing: 0x{va_16:08X}')
        for va_0 in (0x02597418, 0x0259AB58, 0x023EB228):
            self.assertNotIn(va_0, by_og, f'Shadowed +0 CCDTG/OB hook must NOT be present: 0x{va_0:08X}')
        fdl_blob = bytes.fromhex(by_og[0x04054C90])
        for fidx in (0, 1, 3, 4):
            self.assertEqual(struct.unpack_from('<hb', fdl_blob, fidx * 8), (560, 1))
        self.assertEqual(by_og[0x041B348C], struct.pack('<H', 330).hex())

        # v9.3.0 Mod2: True-Color F-Gamut C (CCM[12]+FG_TO_FGC_Q10+ChromaMat/Luma-Chroma bypass) + LIVE 31/40-pt LUT + 4x Pure-AE HLG-AE hooks + ALL 19 #0x8E normalizers
        m_iq = json.loads((ROOT / 'assets/modules/gfx100-v8-flog2c-iq.json').read_text('utf-8'))
        by_iq = {p['address']: p['data'] for p in m_iq['patches']}
        self.assertIn(0x0222B71C, by_iq)
        self.assertIn(0x022248C8, by_iq)
        self.assertNotIn(0x0242A86C, by_iq)
        self.assertNotIn(0x021F4FC8, by_iq, 'BUG-143-SS14: rogue unconditional 0x5D/0x63 shutter_180 hook must NEVER be present!')
        for va_color in (0x0222592C, 0x02225FFC, 0x0222BA14, 0x0222BB0C):
            self.assertIn(va_color, by_iq)
        self.assertIn(struct.pack('<9h', 825, 161, 38, 46, 875, 103, 0, 26, 998).hex(), by_iq[0x0189C560])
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
            self.assertEqual(profs[pn]['revision'], 'gfx100-512-v9.3.0')

        dat100 = ROOT / 'inputs/GXUP0003.DAT'
        if dat100.is_file():
            fw = FirmwareImage(dat100, self.cfg_100)
            for pn in ('gfx100-v8-cinema-v60', 'gfx100-v8-cinema-noosd-v60', 'gfx100-v8-og-only-v60',
                       'gfx100-v8-cinema-v90-720m', 'gfx100-v8-cinema-full-ra-v60',
                       'gfx100-v10-apex-v60', 'gfx100-v10-apex-v90-720m', 'gfx100-v10-apex-full-ra-v60',
                       'gfx100-v11-lsraw-v60', 'gfx100-v11-lsraw-v90-720m', 'gfx100-v11-lsraw-full-ra-v60',
                       'gfx100-v12-apex-v60', 'gfx100-v12-apex-v90-720m', 'gfx100-v12-apex-full-ra-v60',
                       'gfx100-v13-apex-v60', 'gfx100-v13-apex-v90-720m', 'gfx100-v13-apex-full-ra-v60',
                       'gfx100-v14-apex-v60', 'gfx100-v14-apex-v90', 'gfx100-v14-apex-full-ra-v60'):
                ram_buf = bytearray(fw.ram())
                FeatureModules(ROOT).apply(ram_buf, profs[pn]['modules'], config=self.cfg_100)
                self.assertEqual(len(ram_buf), ram_limit)

    def test_gfx100_v10_apex_modules_collision_and_early_led_guards(self):
        """方法说明：校验 GFX100 5.12 全部 v10.0.0 模块不变量、零碰撞矩阵、早亮绿灯校验拒绝及 v10 配置完整性。"""
        v10_core = (
            'gfx100-v10-highrate-50-60p',
            'gfx100-v10-menu-desqueeze',
            'gfx100-v10-cinema-osd',
            'gfx100-v10-af-super-fusion',
            'gfx100-v10-sys-turbo',
        )
        ram_limit = self.cfg_100['ram_bytes']
        mod_bytes = {}
        for mod_name in v10_core + ('gfx100-v10-menu-desqueeze-ra',):
            m = json.loads((ROOT / f'assets/modules/{mod_name}.json').read_text('utf-8'))
            self.assertEqual(m['model'], 'GFX100')
            self.assertEqual(m['firmware'], '5.12')
            self.assertIn(m['version'], ('v10.0.0', 'v11.0.0'))
            self.assertEqual(m['kind'], 'patches')
            self.assertGreater(len(m['patches']), 0)
            s = set()
            for p in m['patches']:
                raw = bytes.fromhex(p['data'])
                end = p['address'] + len(raw)
                self.assertLessEqual(end, ram_limit)
                self.assertFalse(p['address'] < 0x00940000 and end > 0x008B0000)
                s.update(range(p['address'], end))
            mod_bytes[mod_name] = s

        for i, a in enumerate(v10_core):
            for b in v10_core[i + 1:]:
                self.assertEqual(len(mod_bytes[a] & mod_bytes[b]), 0, f'{a} overlaps {b}')

        # Verify RA chain variant strictly requires gfx100-ra and checks RA measure hook bytes
        m_ra_menu = json.loads((ROOT / 'assets/modules/gfx100-v10-menu-desqueeze-ra.json').read_text('utf-8'))
        self.assertIn('gfx100-ra', m_ra_menu['requires'])
        by_rm = {p['address']: p['old'] for p in m_ra_menu['patches']}
        self.assertEqual(by_rm[0x0402314C], '04f01fe560218b00')

        # Verify early_led rejects corrupted/empty RAM descriptors
        loader = SdLoader(ROOT, self.cfg_100)
        with self.assertRaises(ValueError):
            loader.verified_green_led_writes(bytes(ram_limit))

        profs = json.loads((ROOT / 'configs/profiles.json').read_text('utf-8'))
        for pn in ('gfx100-v10-apex-v60', 'gfx100-v10-apex-v90-720m', 'gfx100-v10-apex-full-ra-v60'):
            self.assertIn(pn, profs)
            self.assertEqual(profs[pn]['revision'], 'gfx100-512-v10.0.0')
            self.assertIn('gfx100-v10-highrate-50-60p', profs[pn]['modules'])
            self.assertIn('gfx100-v10-af-super-fusion', profs[pn]['modules'])
            self.assertIn('gfx100-v10-sys-turbo', profs[pn]['modules'])

    def test_gfx100_v11_lsraw_video_module_and_profiles(self):
        """方法说明：校验 GFX100 5.12 v11.0.0 硬件 LSRAW 压缩内录 RAW 模块的零 NEON/VFP 审计、零碰撞矩阵及配置完整性。"""
        m = json.loads((ROOT / 'assets/modules/gfx100-v11-lsraw-video.json').read_text('utf-8'))
        self.assertEqual(m['model'], 'GFX100')
        self.assertEqual(m['firmware'], '5.12')
        self.assertEqual(m['version'], 'v11.0.0')
        self.assertEqual(m['kind'], 'patches')
        aud = m['audit']
        self.assertEqual((aud['neon'], aud['vfp_d16_insns'], aud['d16_31'], aud['undefs']), (0, 0, 0, 0))
        ram_limit = self.cfg_100['ram_bytes']
        v11_bytes = set()
        for p in m['patches']:
            raw = bytes.fromhex(p['data'])
            end = p['address'] + len(raw)
            self.assertLessEqual(end, ram_limit)
            self.assertFalse(p['address'] < 0x00940000 and end > 0x008B0000)
            v11_bytes.update(range(p['address'], end))

        for other in (
            'gfx100-v8-og-dual-engine', 'gfx100-v8-flog2c-iq', 'gfx100-v10-highrate-50-60p',
            'gfx100-v10-menu-desqueeze', 'gfx100-v10-menu-desqueeze-ra', 'gfx100-v10-cinema-osd',
            'gfx100-v10-af-super-fusion', 'gfx100-v10-sys-turbo', 'gfx100-br-720m-v90',
        ):
            om = json.loads((ROOT / f'assets/modules/{other}.json').read_text('utf-8'))
            ob = set()
            for p in om['patches']:
                ob.update(range(p['address'], p['address'] + len(bytes.fromhex(p['data']))))
            self.assertEqual(len(v11_bytes & ob), 0, f'gfx100-v11-lsraw-video overlaps {other}')

        profs = json.loads((ROOT / 'configs/profiles.json').read_text('utf-8'))
        for pn in ('gfx100-v11-lsraw-v60', 'gfx100-v11-lsraw-v90-720m', 'gfx100-v11-lsraw-full-ra-v60'):
            self.assertIn(pn, profs)
            self.assertEqual(profs[pn]['revision'], 'gfx100-512-v11.0.0')
            self.assertIn('gfx100-v11-lsraw-video', profs[pn]['modules'])

    def test_gfx100_v12_all_four_groups_collision_and_audit_guards(self):
        """方法说明：校验 GFX100 5.12 v12.0.0 全部四大王炸组模块的零 NEON/VFP/D16..31 审计、零低端碰撞及配置完整性。"""
        v12_mods = (
            'gfx100-v12-native-ui-pro',
            'gfx100-v12-cinema-pro',
            'gfx100-v12-lsraw-video',
            'gfx100-v12-stills-computational',
            'gfx100-v12-subject-ai-cnn',
        )
        ram_limit = self.cfg_100['ram_bytes']
        mod_bytes = {}
        for mod_name in v12_mods + ('gfx100-v12-native-ui-pro-ra',):
            m = json.loads((ROOT / f'assets/modules/{mod_name}.json').read_text('utf-8'))
            self.assertEqual(m['model'], 'GFX100')
            self.assertEqual(m['firmware'], '5.12')
            self.assertIn(m['version'], ('v12.0.0', 'v14.0.0', 'v14.1.0', 'v14.2.0', 'v14.3.0', 'v14.4.0', 'v14.4.1', 'v14.5.0', 'v15.0.0'))
            aud = m['audit']
            self.assertEqual((aud['neon'], aud['vfp_d16_insns'], aud['d16_31'], aud['undefs']), (0, 0, 0, 0))
            s = set()
            for p in m['patches']:
                raw = bytes.fromhex(p['data'])
                end = p['address'] + len(raw)
                self.assertLessEqual(end, ram_limit)
                self.assertFalse(p['address'] < 0x00940000 and end > 0x008B0000)
                s.update(range(p['address'], end))
            mod_bytes[mod_name] = s

        for i, a in enumerate(v12_mods):
            for b in v12_mods[i + 1:]:
                self.assertEqual(len(mod_bytes[a] & mod_bytes[b]), 0, f'{a} overlaps {b}')

        ra_chain_allow = set()
        for va in (0x04022FDC, 0x04023038, 0x04023094, 0x040230F0, 0x0402314C,
                   0x0157962C, 0x015945DC, 0x015A4AA4, 0x015A4AC4):
            ra_chain_allow.update(range(va, va + 8))
        fc_chain_allow = set()
        for va in (0x0157962C, 0x015945DC, 0x015A4AA4, 0x015A4AC4):
            fc_chain_allow.update(range(va, va + 8))
        for base_n in ('gfx100-ra', 'gfx100-fc'):
            bm = json.loads((ROOT / f'assets/modules/{base_n}.json').read_text('utf-8'))
            bs = set()
            for addr, _, sz in bm['records']:
                bs.update(range(addr, addr + sz))
            for mod_name in ('gfx100-v12-native-ui-pro-ra', 'gfx100-v12-cinema-pro', 'gfx100-v12-lsraw-video', 'gfx100-v12-stills-computational', 'gfx100-v12-subject-ai-cnn'):
                ov = mod_bytes[mod_name] & bs
                if mod_name == 'gfx100-v12-native-ui-pro-ra':
                    allow = ra_chain_allow if base_n == 'gfx100-ra' else fc_chain_allow
                    self.assertTrue(ov.issubset(allow), f'Unexpected {mod_name} overlap with {base_n}: {[hex(x) for x in sorted(ov - allow)[:8]]}')
                else:
                    self.assertEqual(len(ov), 0, f'{mod_name} overlaps {base_n} records!')

        for co_mod in ('gfx100-v8-og-dual-engine', 'gfx100-v8-flog2c-iq', 'gfx100-v10-highrate-50-60p',
                       'gfx100-v10-af-super-fusion', 'gfx100-v10-sys-turbo', 'gfx100-br-720m-v90'):
            om = json.loads((ROOT / f'assets/modules/{co_mod}.json').read_text('utf-8'))
            ob = set()
            for p in om['patches']:
                ob.update(range(p['address'], p['address'] + len(bytes.fromhex(p['data']))))
            for mod_name in v12_mods:
                self.assertEqual(len(mod_bytes[mod_name] & ob), 0, f'{mod_name} overlaps {co_mod}')

        profs = json.loads((ROOT / 'configs/profiles.json').read_text('utf-8'))
        for pn in ('gfx100-v12-apex-v60', 'gfx100-v12-apex-v90-720m', 'gfx100-v12-apex-full-ra-v60'):
            self.assertIn(pn, profs)
            self.assertEqual(profs[pn]['revision'], 'gfx100-512-v12.0.0')
            for req in ('gfx100-v12-cinema-pro', 'gfx100-v12-lsraw-video', 'gfx100-v12-stills-computational', 'gfx100-v12-subject-ai-cnn'):
                self.assertIn(req, profs[pn]['modules'])

        # Guard ALL v12 runtime scratch/state/LUT/code/BSS ranges strictly outside stock R00..R09 AND Seg 3/4 live BSS!
        stock_regs = [(r['address'], r['address'] + r['decoded_size']) for r in self.cfg_100['regions']]
        seg_bss_forbidden = ((0x00EA4D80, 0x00EDDA00), (0x00F80400, 0x00FDDA00))
        v12_rt = (
            (0x00F30000, 0x00F38800), (0x00F40000, 0x00F48800), (0x00F50000, 0x00F58800),
            (0x00F60000, 0x00F80000), (0x00FF4000, 0x0100B000), (0x01028000, 0x01056000),
        )
        for lo, hi in v12_rt:
            for rlo, rhi in stock_regs + list(seg_bss_forbidden):
                self.assertFalse(lo < rhi and rlo < hi, f'v12 range [0x{lo:08X}..0x{hi:08X}) overlaps stock/BSS [0x{rlo:08X}..0x{rhi:08X})!')

    def test_gfx100_v13_ultra_raid0_native_ui_guards(self):
        """方法说明：校验 GFX100 5.12 v13.0.0 全套模块（原生格式切换器、双卡 RAID-0、六大超采格式）的零 NEON/VFP、零非法碰撞、PB1/PB2 3072 与配置完整性。"""
        v13_mods = (
            'gfx100-v13-native-ui-pro',
            'gfx100-v13-lsraw-raid0',
            'gfx100-v13-ultra-formats',
            'gfx100-v12-cinema-pro',
            'gfx100-v12-subject-ai-cnn',
        )
        ram_limit = self.cfg_100['ram_bytes']
        mod_bytes = {}
        for mod_name in ('gfx100-v13-native-ui-pro', 'gfx100-v13-native-ui-pro-ra',
                         'gfx100-v13-lsraw-raid0', 'gfx100-v13-ultra-formats'):
            m = json.loads((ROOT / f'assets/modules/{mod_name}.json').read_text('utf-8'))
            self.assertEqual(m['model'], 'GFX100')
            self.assertEqual(m['firmware'], '5.12')
            self.assertIn(m['version'], ('v14.0.0', 'v14.1.0', 'v14.2.0', 'v14.3.0', 'v14.4.0', 'v14.4.1', 'v14.5.0', 'v15.0.0'))
            aud = m['audit']
            self.assertEqual((aud['neon'], aud['vfp_d16_insns'], aud['d16_31'], aud['undefs']), (0, 0, 0, 0))
            s = set()
            for p in m['patches']:
                raw = bytes.fromhex(p['data'])
                end = p['address'] + len(raw)
                self.assertLessEqual(end, ram_limit)
                self.assertFalse(p['address'] < 0x00940000 and end > 0x008B0000)
                s.update(range(p['address'], end))
            mod_bytes[mod_name] = s
        for mod_name in ('gfx100-v12-cinema-pro', 'gfx100-v12-subject-ai-cnn'):
            m = json.loads((ROOT / f'assets/modules/{mod_name}.json').read_text('utf-8'))
            s = set()
            for p in m['patches']:
                s.update(range(p['address'], p['address'] + len(bytes.fromhex(p['data']))))
            mod_bytes[mod_name] = s

        for i, a in enumerate(v13_mods):
            for b in v13_mods[i + 1:]:
                self.assertEqual(len(mod_bytes[a] & mod_bytes[b]), 0, f'{a} overlaps {b}')

        m_ul = json.loads((ROOT / 'assets/modules/gfx100-v13-ultra-formats.json').read_text('utf-8'))
        by_ul = {p['address']: bytes.fromhex(p['data']) for p in m_ul['patches']}
        self.assertEqual(struct.unpack_from('<I', by_ul[0x00F50000], 0)[0], 0x33315556)
        self.assertLess(0x00F50000 + len(by_ul[0x00F50000]), 0x00F58000)
        self.assertNotIn(0x043A9260, by_ul, 'v13.2.0 must keep stock 2880 playback cap (no 4096x3072 ch28 overflow!)')
        self.assertNotIn(0x043EDE60, by_ul, 'v13.2.0 must keep stock 2880 playback cap (no 4096x3072 ch28 overflow!)')
        self.assertIn(0x022248D4, by_ul, 'v13-ultra-formats must wire Topaz XP4 40-pt DR/DCG hook @ 0x022248D4')
        self.assertIn(0x01341DC8, by_ul, 'v14-ultra-formats must wire 3200x2400 OG 50/60P getW hook @ 0x01341DC8')
        self.assertIn(0x01341F38, by_ul, 'v14-ultra-formats must wire 3200x2400 OG 50/60P getH hook @ 0x01341F38')
        self.assertIn(0x023CC4D8, by_ul, 'v14-ultra-formats must wire runtime BITRATE PRO hook @ 0x023CC4D8')
        self.assertEqual(m_ul['version'], 'v15.0.0')
        for tva in (0x012EFB98, 0x0241E910, 0x0241E9EC, 0x025D4188, 0x02339BDC):
            self.assertIn(tva, by_ul, f'v15.0.0 ultra-formats missing post-boot turbo/guard/CPUKIZ hook @0x{tva:08X}')
        self.assertIn(0x0238335C, by_ul, 'v14.4.1 ultra-formats must wire safe clarity_resize hook @ 0x0238335C')
        self.assertEqual(len(by_ul[0x0238335C]), 8)
        self.assertEqual(struct.unpack_from('<I', by_ul[0x0238335C], 0)[0], 0xE51FF004, 'clarity_resize must NOT be raw mov r0,#0; bx lr!')
        m_st = json.loads((ROOT / 'assets/modules/gfx100-v12-stills-computational.json').read_text('utf-8'))
        by_st = {p['address']: bytes.fromhex(p['data']) for p in m_st['patches']}
        self.assertEqual(struct.unpack_from('<I', by_st[0x0238335C], 0)[0], 0xE51FF004)
        self.assertIn(0x00F58000, by_ul, 'v14-ultra-formats must explicitly zero-init .bss @ 0x00F58000')

        # v14.5: LCDC1 PIC1_POS desqueeze hook wired; dead PIC0_POS (0x012CEB78) removed!
        m_cp = json.loads((ROOT / 'assets/modules/gfx100-v12-cinema-pro.json').read_text('utf-8'))
        by_cp = {p['address']: bytes.fromhex(p['data']) for p in m_cp['patches']}
        self.assertEqual(m_cp['version'], 'v15.0.0')
        self.assertNotIn(0x012CEB78, by_cp, 'v14.5 cinema-pro must remove dead LCDC1 PIC0_POS hook')
        self.assertIn(0x012CEC48, by_cp, 'v14.5 cinema-pro must wire LCDC1 PIC1_POS desqueeze hook')
        self.assertNotIn(0x012CEB88, by_cp, 'v14.1 cinema-pro must NOT hook PIC0_SIZE (corrupted PIC0_SCALE!)')
        self.assertNotIn(0x012CEC58, by_cp, 'v14.1 cinema-pro must NOT hook PIC1_SIZE (corrupted PIC1_SCALE!)')
        self.assertIn(0x00F48000, by_cp, 'v14.1 cinema-pro must explicitly zero-init .bss @ 0x00F48000')

        # Guard P0-1/P0-2/P0-3 in v13-native-ui-pro[-ra]: fn_dof_main callsite patched (callee untouched) + all 4 RA icon chains present!
        for ui_n, is_ra in (('gfx100-v13-native-ui-pro', False), ('gfx100-v13-native-ui-pro-ra', True)):
            m_ui = json.loads((ROOT / f'assets/modules/{ui_n}.json').read_text('utf-8'))
            by_ui = {p['address']: bytes.fromhex(p['data']) for p in m_ui['patches']}
            self.assertEqual(m_ui['version'], 'v15.0.0')
            for r9va in (0x040242AC, 0x04024368, 0x040246F4, 0x011E1534, 0x011E16F4):
                self.assertIn(r9va, by_ui, f'{ui_n} missing v15.0.0 UI turbo/repeat patch @0x{r9va:08X}')
            self.assertIn(0x0401F8E0, by_ui, f'{ui_n} must expand arena strlen cap 64->255 @ 0x0401F8E0')
            self.assertEqual(by_ui[0x0401F8E0], struct.pack('<I', 0xE35000FF))
            self.assertIn('录制格式 MOV/RAW'.encode('utf-8') + b'\x1fREC MOV / RAW', by_ui[0x00F00000])
            self.assertIn('4K全开门 24P 10b MOV'.encode('utf-8') + b'\x1f4K OG 24P OS 10b MOV', by_ui[0x00F00000])
            self.assertIn('2K DCI 50P 超采 MOV'.encode('utf-8') + b'\x1f2K DCI 50P OS MOV', by_ui[0x00F00000])
            self.assertIn('4K宽幅XPAN 12b 45M RAW'.encode('utf-8') + b'\x1f4K XPAN 44mm 45M RAW', by_ui[0x00F00000])
            self.assertIn('4K全开门 12b 无损双RAW'.encode('utf-8') + b'\x1f4K OG 12b Lossless 2SD', by_ui[0x00F00000])
            self.assertIn('监看红框波形'.encode('utf-8') + b'\x1fCINEMA SCOPES', by_ui[0x00F00000])
            self.assertIn('红框+波形(可触屏拖动)'.encode('utf-8') + b'\x1fFRAME+WF (Touch Drag)', by_ui[0x00F00000])
            self.assertIn('变形反挤压'.encode('utf-8') + b'\x1fANAMORPHIC DESQ', by_ui[0x00F00000])
            self.assertNotIn('RAW存储模式'.encode('utf-8'), by_ui[0x00F00000])
            self.assertNotIn(b'3.8K', by_ui[0x00F00000])
            self.assertNotIn('稳录'.encode('utf-8'), by_ui[0x00F00000])
            self.assertIn(0x02174098, by_ui, f'{ui_n} must hook fn_dof_main callsite 0x02174098')
            self.assertNotIn(0x02147BA8, by_ui, f'{ui_n} must NEVER overwrite callee entry 0x02147BA8')
            self.assertIn(0x02177BFC, by_ui, f'{ui_n} must hook fn_dof_allow 0x02177BFC')
            self.assertIn(0x00F18000, by_ui, f'{ui_n} must explicitly zero-init .bss @ 0x00F18000')
            self.assertIn(0x00F78000, by_ui, f'{ui_n} must explicitly zero-init V12_STATE @ 0x00F78000')
            # v14.0.0: Page-1 placement (right after MOVIE MODE at idx 2..6: REC FORMAT PRO, RAW STORAGE PRO, BITRATE PRO, DR/DCG PRO, CINEMA SCOPES)
            self.assertIn(0x01584108 + 20, by_ui)
            self.assertIn(0x01581F88 + 20, by_ui)
            self.assertIn(0x01581CC8 + 20, by_ui)
            mv_ent_va = struct.unpack_from('<I', by_ui[0x01584108 + 20], 0)[0]
            mv_off = mv_ent_va - 0x00F00000
            ui_arena = by_ui[0x00F00000]
            self.assertEqual(
                [struct.unpack_from('<I', ui_arena, mv_off + k * 8)[0] for k in (2, 3, 4, 5)],
                [0x306, 0x318, 0x310, 0x301],
                f'{ui_n} must mount unified REC MOV/RAW / BITRATE PRO / DR-DCG PRO / CINEMA SCOPES on MOVIE Page 1!',
            )
            if is_ra:
                for mv_fs_va in (0x015A4A50 + 20, 0x015A4A70 + 20, 0x01579510 + 20, 0x01579530 + 20, 0x015945A8 + 20):
                    self.assertIn(mv_fs_va, by_ui, f'{ui_n} missing Movie 0x0455 Film Sim table patch @0x{mv_fs_va:08X}')
                ui_code = by_ui[0x00F10000]
                for tgt in (0x008B2000, 0x008B2008, 0x008B2010, 0x008B2018, 0x008B2160):
                    self.assertIn(struct.pack('<I', tgt), ui_code, f'{ui_n} missing RA chain literal 0x{tgt:08X}')

        for co_mod in ('gfx100-v8-og-dual-engine', 'gfx100-v8-flog2c-iq', 'gfx100-v10-highrate-50-60p',
                       'gfx100-v10-af-super-fusion'):
            om = json.loads((ROOT / f'assets/modules/{co_mod}.json').read_text('utf-8'))
            ob = set()
            for p in om['patches']:
                ob.update(range(p['address'], p['address'] + len(bytes.fromhex(p['data']))))
            for mod_name in ('gfx100-v13-native-ui-pro', 'gfx100-v13-lsraw-raid0', 'gfx100-v13-ultra-formats'):
                ov = mod_bytes[mod_name] & ob
                self.assertEqual(len(ov), 0, f'{mod_name} overlaps {co_mod}')

        ra_chain_allow = set()
        for va in (0x04022FDC, 0x04023038, 0x04023094, 0x040230F0, 0x0402314C,
                   0x0157962C, 0x015945DC, 0x015A4AA4, 0x015A4AC4):
            ra_chain_allow.update(range(va, va + 8))
        fc_chain_allow = set()
        for va in (0x0157962C, 0x015945DC, 0x015A4AA4, 0x015A4AC4):
            fc_chain_allow.update(range(va, va + 8))
        for base_n in ('gfx100-ra', 'gfx100-fc'):
            bm = json.loads((ROOT / f'assets/modules/{base_n}.json').read_text('utf-8'))
            bs = set()
            for addr, _, sz in bm['records']:
                bs.update(range(addr, addr + sz))
            for mod_name in ('gfx100-v13-native-ui-pro-ra', 'gfx100-v13-lsraw-raid0', 'gfx100-v13-ultra-formats'):
                ov = mod_bytes[mod_name] & bs
                if mod_name == 'gfx100-v13-native-ui-pro-ra':
                    allow = ra_chain_allow if base_n == 'gfx100-ra' else fc_chain_allow
                    self.assertTrue(ov.issubset(allow))
                else:
                    self.assertEqual(len(ov), 0, f'{mod_name} overlaps {base_n}')

        profs = json.loads((ROOT / 'configs/profiles.json').read_text('utf-8'))
        for pn in ('gfx100-v13-apex-v60', 'gfx100-v13-apex-v90-720m', 'gfx100-v13-apex-full-ra-v60',
                   'gfx100-v14-apex-v60', 'gfx100-v14-apex-v90', 'gfx100-v14-apex-full-ra-v60'):
            self.assertIn(pn, profs)
            self.assertEqual(profs[pn]['revision'], 'gfx100-512-v15.0.0')
            self.assertNotIn('gfx100-v10-sys-turbo', profs[pn]['modules'],
                             f'{pn} must NOT include gfx100-v10-sys-turbo (Stage 8F real-HW cold-boot zero-interference guard)!')
            self.assertNotIn('gfx100-br-720m-v90', profs[pn]['modules'],
                             f'{pn} must NOT co-install static br-720m-v90 (superseded by live BITRATE PRO in v13-ultra-formats)!')
            for req in ('gfx100-v12-cinema-pro', 'gfx100-v13-lsraw-raid0', 'gfx100-v13-ultra-formats', 'gfx100-v12-subject-ai-cnn'):
                self.assertIn(req, profs[pn]['modules'])

        stock_regs = [(r['address'], r['address'] + r['decoded_size']) for r in self.cfg_100['regions']]
        seg_bss_forbidden = ((0x00EA4D80, 0x00EDDA00), (0x00F80400, 0x00FDDA00))
        v13_rt = (
            (0x00F00000, 0x00F20000), (0x00F30000, 0x00F39000), (0x00F40000, 0x00F48800),
            (0x00F50000, 0x00F60000), (0x00F60000, 0x00F80000), (0x01028000, 0x01056000),
        )
        for lo, hi in v13_rt:
            for rlo, rhi in stock_regs + list(seg_bss_forbidden):
                self.assertFalse(lo < rhi and rlo < hi, f'v13 range [0x{lo:08X}..0x{hi:08X}) overlaps stock/BSS [0x{rlo:08X}..0x{rhi:08X})!')
        for mod_name in v13_mods:
            for slo, shi in seg_bss_forbidden:
                self.assertFalse(any(slo <= a < shi for a in mod_bytes[mod_name]), f'{mod_name} touches Seg3/Seg4 BSS!')

        # Permanent Stage 8F Real-HW Cold-Boot Zero-Interference & R7->XN-R8 MMU guards!
        # NO v13-apex-* module may patch R0/R1 (< 0x000A0000), early-boot R7 libc/EEPROM/SPI4,
        # turbo arena (0x00F20000..0x00F2FFFF), or branch from R7 into XN=1 R8/R9 (>= 0x01FBC000)!
        def is_exec_r7_early(va):
            return (0x00004000 <= va < 0x01477000) or (0x017E8000 <= va < 0x017E9000)

        banned_cold_boot = {
            0x00059224, 0x0005B2A0,
            0x0130324C, 0x0130325C, 0x013032A8,
            0x01320C5C, 0x01320E2C, 0x01320E54,
            0x02422524, 0x02422658,
        }
        for mn in profs['gfx100-v13-apex-v60']['modules'] + ['gfx100-v13-native-ui-pro-ra', 'gfx100-br-720m-v90']:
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
                    a < 0x00F30000 and 0x00F20000 < e,
                    f'Stage 8F-5 turbo-arena guard: {mn} touches retired 0x00F20000..0x00F2FFFF @0x{a:08X}!',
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

        # Permanent GFX100 v15.0.0 FC Still-Capture 0x158D Shoulder LCD & RA r3=0 Regression Guard!
        fc_m = json.loads((ROOT / 'assets/modules/gfx100-fc.json').read_text('utf-8'))
        fc_bin = (ROOT / 'assets/modules/gfx100-fc.bin').read_bytes()
        fc_012b = [r for r in fc_m['records'] if r[0] <= 0x012B0834 < r[0] + r[2]]
        self.assertEqual(len(fc_012b), 1, 'gfx100-fc must fix 0x012B0834 Shoulder LCD 0x158D!')
        self.assertEqual(fc_bin[fc_012b[0][1] + (0x012B0834 - fc_012b[0][0])], 0x8C)
        ra_m = json.loads((ROOT / 'assets/modules/gfx100-ra.json').read_text('utf-8'))
        ra_bin = (ROOT / 'assets/modules/gfx100-ra.bin').read_bytes()
        for r3_va in (0x008B2908, 0x008B2A48, 0x008B2AC8):
            hit = [r for r in ra_m['records'] if r[0] <= r3_va < r[0] + r[2]]
            self.assertEqual(len(hit), 1, f'gfx100-ra missing 0x{r3_va:08X}')
            off = hit[0][1] + (r3_va - hit[0][0])
            self.assertEqual(struct.unpack_from('<I', ra_bin, off)[0] & 0xFFFFF000, 0x93022000)


if __name__ == '__main__':
    unittest.main()
