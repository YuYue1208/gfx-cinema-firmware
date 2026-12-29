"""中文模块说明：GFX100S 2.13 可选 HYB2 混合内部 NOR 极速启动打包器（<1 MB FFBOOT.BIN，约 4-5 秒开机，含三重机身版本核验与红灯停机保护）。

仅适用于机身内部 NOR 固件已为官方 GFX100S Ver. 2.13 的机器；若机身内部 NOR 非 2.13，运行时将自动点亮常亮红灯并安全停机（零写入内部闪存）。
所有非 Slot A/B 变更均按 32 位原字核验条目写入 edits，确保每字均通过原字节校验与 DCCMVAC 缓存一致性清洗。
"""

import hashlib
import struct
import zlib

GFX100S_RAM_SIZE = 0x0466C000
GFX100S_GPIO_PORT14_DATA_ADDR = 0x0000A6EC

ID_CHECK_1_ADDR = 0x0129D2D8
ID_CHECK_1_SIZE = 36
ID_CHECK_1_SHA256 = 'fd4cb46daf766b1ad67d16bc74fae342c928c0fd6a5acec5bae9118f6f037ed1'

ID_CHECK_2_ADDR = 0x02357010
ID_CHECK_2_SIZE = 180
ID_CHECK_2_SHA256 = '31c1701425c61d6fdd01165ca253f19a63f4791e079c3291d7240c09fb1e14fd'

HYBRID_STUB_BASE = 0x00020000
HYBRID_META_MAX_BYTES = 0x0001F000
HYBRID_MAGIC_HYB2 = 0x32425948
HYBRID_HDR_SIZE = 0x60

SLOT_A_BASE = 0x00E80000
SLOT_B_BASE = 0x00F80000
SLOT_MAX_BYTES = 0x00080000

# Audited ARMv7-A (Cortex-A7, soft-float, 0 NEON, 0 VFP, 0 UND) Hybrid Internal-NOR stub (1,792 bytes).
HYBRID_STUB_WORDS = (
    0xE1A0B00E, 0xE3004000, 0xE3404004, 0xE5945000, 0xE3056948, 0xE3436242, 0xE1550006, 0x1A000173,
    0xE5941004, 0xE3510060, 0x3A000170, 0xE241100C, 0xE284000C, 0xEB00018F, 0xE5945008, 0xE1500005,
    0x1A00016A, 0xE30056FC, 0xE3405002, 0xE3A06000, 0xE5856000, 0xE594200C, 0xE30F5000, 0xE3405001,
    0xE1520005, 0x8A000161, 0xE3011000, 0xE3401002, 0xE1A00004, 0xEB00016A, 0xE5940018, 0xE594201C,
    0xE3520000, 0x0A000003, 0xE0840000, 0xE3001000, 0xE34010E8, 0xEB000162, 0xE5940020, 0xE5942024,
    0xE3520000, 0x0A000003, 0xE0840000, 0xE3001000, 0xE34010F8, 0xEB00015A, 0xF57FF04F, 0xE3A00000,
    0xE1A0E00B, 0xE301C5DC, 0xE340C000, 0xE12FFF1C, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000,
    0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000,
    0xE92D4FF0, 0xEBFF8426, 0xE28F0F4A, 0xEB000020, 0xE28F0F4D, 0xEB00001E, 0xE28F0D05, 0xEB00001C,
    0xE3005000, 0xE340508E, 0xE3007000, 0xE34071DC, 0xE3004000, 0xE340400C, 0xE3540000, 0x0A00000D,
    0xE3A06802, 0xE1540006, 0x31A06004, 0xE1A00007, 0xEBFFA191, 0xE1A01000, 0xE1A00005, 0xE1A02006,
    0xE3A03000, 0xEBFF9CBB, 0xE0855006, 0xE0877006, 0xE0444006, 0xEAFFFFEF, 0xE3003008, 0xE34030E2,
    0xE3A02001, 0xE5832000, 0xF57FF04F, 0xE3A00000, 0xE8BD8FF0, 0xE92D47F0, 0xE1A09000, 0xE3A08001,
    0xE5991008, 0xE3510000, 0x0A000003, 0xE5990004, 0xE3A02000, 0xEBFF89B3, 0xE1A08000, 0xE30B33DC,
    0xE3403000, 0xE5935000, 0xE599700C, 0xE5994010, 0xE5990000, 0xE1A01005, 0xEBFF89BF, 0xE3A06802,
    0xE1540006, 0x3A00000C, 0xE1A00007, 0xEBFFA16A, 0xE1A01000, 0xE1A00005, 0xE3A02802, 0xE3A03000,
    0xEBFF9C94, 0xE2855802, 0xE2877802, 0xE1A00006, 0xEBFF89EB, 0xE2866802, 0xEAFFFFF0, 0xEBFF89F0,
    0xE3580000, 0x1A000002, 0xEBFF899E, 0xE3500000, 0x0AFFFFFC, 0xE8BD87F0, 0x01F28000, 0x028EE000,
    0x01305000, 0x00620000, 0x00540000, 0x03BF3000, 0x00000000, 0x00000000, 0x00B60000, 0x004C0000,
    0x001E0000, 0x00000000, 0x00000000, 0x01900000, 0x00360000, 0xE320F000, 0xE320F000, 0xE320F000,
    0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000,
    0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000,
    0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000,
    0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000,
    0xE92D4030, 0xE3A04004, 0xE30C523C, 0xE3405000, 0xEBFF89C8, 0xF57FF04F, 0xE2544001, 0x0A000003,
    0xE5950000, 0xE3500002, 0x0AFFFFFC, 0xEAFFFFF7, 0xE8BD8030, 0xE320F000, 0xE320F000, 0xE320F000,
    0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000,
    0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000,
    0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000,
    0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000,
    0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000,
    0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000, 0xE320F000,
    0xE1A08000, 0xE1A09001, 0xE1A0A003, 0xEE100FB0, 0xE2100003, 0x1A000066, 0xE3014000, 0xE3404002,
    0xE5945000, 0xE3056948, 0xE3436242, 0xE1550006, 0x1A00006E, 0xE5940028, 0xE594202C, 0xE5941030,
    0xE0841001, 0xEB00007C, 0xE3500000, 0x1A000067, 0xE5940034, 0xE5942038, 0xE594103C, 0xE0841001,
    0xEB000075, 0xE3500000, 0x1A000060, 0xE5945010, 0xE5946040, 0xE0846006, 0xE1A07005, 0xE1A0C006,
    0xE3570000, 0x0A000007, 0xE59C0000, 0xE59C1004, 0xE5902000, 0xE1520001, 0x1A000054, 0xE28CC00C,
    0xE2477001, 0xEAFFFFF5, 0xE5947048, 0xE594B04C, 0xE084B00B, 0xE3A01000, 0xE3570000, 0x0A000009,
    0xE59B0000, 0xE59B2004, 0xE3520000, 0x0A000002, 0xE4801004, 0xE2422004, 0xEAFFFFFA, 0xE28BB008,
    0xE2477001, 0xEAFFFFF3, 0xE5947014, 0xE594B044, 0xE084B00B, 0xE3570000, 0x0A000007, 0xE59B1000,
    0xE59B2004, 0xE59B0008, 0xE0840000, 0xEB000044, 0xE28BB00C, 0xE2477001, 0xEAFFFFF5, 0xE1A07005,
    0xE1A0C006, 0xE3570000, 0x0A000006, 0xE59C0000, 0xE59C1008, 0xE5801000, 0xEE070F3A, 0xE28CC00C,
    0xE2477001, 0xEAFFFFF6, 0xE3000000, 0xE3400086, 0xE3001000, 0xE340108A, 0xEB000041, 0xE3000000,
    0xE34000E8, 0xE3001000, 0xE34010F2, 0xEB00003C, 0xE3000000, 0xE34000F8, 0xE3001000, 0xE3401100,
    0xEB000037, 0xE3A00000, 0xF57FF04F, 0xEE070F15, 0xF57FF04F, 0xF57FF06F, 0xE30056FC, 0xE3405002,
    0xE3A06001, 0xE5856000, 0xF57FF04F, 0xE320F004, 0xEA00000A, 0xE30056FC, 0xE3405002, 0xE5956000,
    0xE3560001, 0x1320F002, 0x1AFFFFFB, 0xE3A00000, 0xF57FF04F, 0xEE070F15, 0xF57FF04F, 0xF57FF06F,
    0xE1A00008, 0xE1A01009, 0xE1A0300A, 0xE12FFF13, 0xE3010384, 0xE34F0FF4, 0xE300100C, 0xE340100C,
    0xE5801000, 0xE3010380, 0xE34F0FF4, 0xE3001004, 0xE340100C, 0xE5801000, 0xF57FF04F, 0xE320F002,
    0xEAFFFFFD, 0xE3520000, 0x012FFF1E, 0xE4903004, 0xE4813004, 0xE2422004, 0xEAFFFFF9, 0xE3520000,
    0x03A00000, 0x012FFF1E, 0xE4903004, 0xE491C004, 0xE153000C, 0x13A00001, 0x112FFF1E, 0xE2422004,
    0xEAFFFFF5, 0xE1500001, 0x012FFF1E, 0xEE070F3A, 0xE2800020, 0xEAFFFFFA, 0xE92D4030, 0xE3E02000,
    0xE28F4034, 0xE3510000, 0x0A000009, 0xE4D03001, 0xE0222003, 0xE202500F, 0xE7945105, 0xE0252222,
    0xE202500F, 0xE7945105, 0xE0252222, 0xE2511001, 0xEAFFFFF3, 0xE1E00002, 0xE8BD8030, 0x00000000,
    0x1DB71064, 0x3B6E20C8, 0x26D930AC, 0x76DC4190, 0x6B6B51F4, 0x4DB26158, 0x5005713C, 0xEDB88320,
    0xF00F9344, 0xD6D6A3E8, 0xCB61B38C, 0x9B64C2B0, 0x86D3D2D4, 0xA00AE278, 0xBDBDF21C, 0x00000000,
)


def _branch_cond(pc, target, cond, link):
    delta = target - (pc + 8)
    if (delta & 3) != 0 or not (-(1 << 25) <= delta < (1 << 25)):
        raise ValueError(f'ARM 分支越界：{pc:#x} -> {target:#x}')
    return ((cond & 0xF) << 28) | (0x0B000000 if link else 0x0A000000) | ((delta >> 2) & 0x00FFFFFF)


class HybridNorImage:
    """中文类说明：将 GFX100S 2.13 修改差分打包为 <1 MB HYB2 混合内部 NOR 快速启动 FFBOOT.BIN。"""

    @staticmethod
    def verify(boot):
        """方法说明：独立核验 HYB2 魔数、总长度、IEEE CRC-32 与双身份指纹。"""
        if len(boot) < 0x00040000 + HYBRID_HDR_SIZE:
            raise ValueError('HYB2 FFBOOT.BIN 过小')
        payload = boot[0x00040000:]
        magic, total, expected_crc, meta_bytes = struct.unpack_from('<4I', payload, 0)
        if magic != HYBRID_MAGIC_HYB2:
            raise ValueError(f'HYB2 魔数错误：{magic:#010x}')
        if total != len(payload):
            raise ValueError(f'HYB2 长度不符：hdr={total}, actual={len(payload)}')
        if meta_bytes > HYBRID_META_MAX_BYTES:
            raise ValueError(f'HYB2 元数据超限：{meta_bytes} > {HYBRID_META_MAX_BYTES}')
        actual_crc = zlib.crc32(memoryview(payload)[0x0C:]) & 0xFFFFFFFF
        if expected_crc != actual_crc:
            raise ValueError(f'HYB2 CRC-32 不符：hdr={expected_crc:#010x}, actual={actual_crc:#010x}')
        id1_off = struct.unpack_from('<I', payload, 0x30)[0]
        id2_off = struct.unpack_from('<I', payload, 0x3C)[0]
        s1 = hashlib.sha256(payload[id1_off:id1_off + ID_CHECK_1_SIZE]).hexdigest()
        s2 = hashlib.sha256(payload[id2_off:id2_off + ID_CHECK_2_SIZE]).hexdigest()
        if s1 != ID_CHECK_1_SHA256 or s2 != ID_CHECK_2_SHA256:
            raise ValueError('HYB2 内嵌 GFX100S 2.13 身份指纹校验失败')

    @classmethod
    def build(cls, inverted_dat, stock_ram, patched_ram):
        """方法说明：提取 Slot A/B 与所有非槽位 32 位差分，生成带完整 DCCMVAC 保护的 HYB2 FFBOOT.BIN。"""
        if len(stock_ram) != GFX100S_RAM_SIZE or len(patched_ram) != GFX100S_RAM_SIZE:
            raise ValueError(
                'HYB2 仅支持未扩展原厂 RAM 边界的 GFX100S 2.13 配置（含 RA/FC 图稿的 full-ra 组合请使用 --layout packed）'
            )

        id1 = bytes(stock_ram[ID_CHECK_1_ADDR:ID_CHECK_1_ADDR + ID_CHECK_1_SIZE])
        id2 = bytes(stock_ram[ID_CHECK_2_ADDR:ID_CHECK_2_ADDR + ID_CHECK_2_SIZE])
        if hashlib.sha256(id1).hexdigest() != ID_CHECK_1_SHA256 or hashlib.sha256(id2).hexdigest() != ID_CHECK_2_SHA256:
            raise ValueError('原厂 RAM 身份指纹不匹配 GFX100S 2.13，拒绝生成 HYB2')
        if (
            bytes(patched_ram[ID_CHECK_1_ADDR:ID_CHECK_1_ADDR + ID_CHECK_1_SIZE]) != id1
            or bytes(patched_ram[ID_CHECK_2_ADDR:ID_CHECK_2_ADDR + ID_CHECK_2_SIZE]) != id2
        ):
            raise ValueError('功能补丁触碰了只读身份指纹区，拒绝生成 HYB2')

        if bytes(patched_ram[:0x00040000]) != bytes(stock_ram[:0x00040000]):
            raise ValueError('HYB2 禁止修改低地址 loader 区 0x00000000..0x0003FFFF')

        if any(stock_ram[SLOT_A_BASE:SLOT_A_BASE + SLOT_MAX_BYTES]) or any(stock_ram[SLOT_B_BASE:SLOT_B_BASE + SLOT_MAX_BYTES]):
            raise ValueError('原厂 Slot A/B 区域非全零，无法安全启用 HYB2')

        # Extract Slot A (0x00E80000..+512KiB) and Slot B (0x00F80000..+512KiB)
        def extract_slot(base):
            span = patched_ram[base:base + SLOT_MAX_BYTES]
            last = len(span)
            while last > 0 and span[last - 1] == 0:
                last -= 1
            last = (last + 3) & ~3
            return bytes(span[:last])

        slot_a = extract_slot(SLOT_A_BASE)
        slot_b = extract_slot(SLOT_B_BASE)

        # Every modified 32-bit word outside Slot A/B becomes a verified, DCCMVAC-cleaned edit entry!
        forbidden_zeros = (
            (0x00085520, 0x001E0000),
            (0x00860000, 0x008A0000),
            (0x00983EC0, 0x009A0000),
            (0x00E44D80, 0x00E7E000),  # Seg 3 live BSS (0x00E44D80..0x00E7D600) — NEVER touch!
            (0x00F00000, 0x00F20000),  # v12/v13 zero-init runtime LUT/State/Icon pool
            (0x00F20000, 0x00F7E000),  # Seg 4 .data + live BSS (0x00F20400..0x00F7D600) — NEVER touch!
        )
        edits = []
        mv_s = memoryview(stock_ram).cast('I')
        mv_p = memoryview(patched_ram).cast('I')
        for idx in range(0x00040000 // 4, GFX100S_RAM_SIZE // 4):
            w_s = mv_s[idx]
            w_p = mv_p[idx]
            if w_s == w_p:
                continue
            addr = idx * 4
            if (SLOT_A_BASE <= addr < SLOT_A_BASE + SLOT_MAX_BYTES) or (SLOT_B_BASE <= addr < SLOT_B_BASE + SLOT_MAX_BYTES):
                continue
            for zlo, zhi in forbidden_zeros:
                if zlo <= addr < zhi:
                    raise ValueError(f'修改落在 HYB2 清零区 {zlo:#x}..{zhi:#x} 内：addr={addr:#x}（请改用 --layout packed）')
            edits.append((addr, w_s, w_p))

        loader = bytearray(inverted_dat[0x00020274:0x00060274])
        if struct.unpack_from('<I', loader, 0xB3D8)[0] != 1:
            raise ValueError('HYB2 要求未修改的原厂 loader mode_flag (0xB3D8) == 1')

        hooks = (
            (GFX100S_GPIO_PORT14_DATA_ADDR, 0xFFFF0000, 0xFFFF0008),
            (0x00000154, 0x0B000520, _branch_cond(0x00000154, HYBRID_STUB_BASE, 0x0, True)),
            (0x00000678, 0xEB0002C9, _branch_cond(0x00000678, HYBRID_STUB_BASE + 0x100, 0xE, True)),
            (0x000010F0, 0xEB000650, _branch_cond(0x000010F0, HYBRID_STUB_BASE + 0x300, 0xE, True)),
            (0x00000180, 0xE1A0F003, _branch_cond(0x00000180, HYBRID_STUB_BASE + 0x400, 0xE, False)),
        )
        for addr, old_w, new_w in hooks:
            actual = struct.unpack_from('<I', loader, addr)[0]
            if actual != old_w:
                raise ValueError(f'HYB2 loader hook@{addr:#x} 校验失败：got={actual:#010x}, exp={old_w:#010x}')
            struct.pack_into('<I', loader, addr, new_w)

        stub_bytes = struct.pack(f'<{len(HYBRID_STUB_WORDS)}I', *HYBRID_STUB_WORDS)
        if any(b not in (0x00, 0xFF) for b in loader[HYBRID_STUB_BASE:0x00040000]):
            raise ValueError('loader 0x00020000..0x0003FFFF 存在非填充字节')
        loader[HYBRID_STUB_BASE:HYBRID_STUB_BASE + len(stub_bytes)] = stub_bytes

        zeros = [(0x00860000, 0x00040000)]
        if len(slot_a) < SLOT_MAX_BYTES:
            zeros.append((SLOT_A_BASE + len(slot_a), SLOT_MAX_BYTES - len(slot_a)))
        if len(slot_b) < SLOT_MAX_BYTES:
            zeros.append((SLOT_B_BASE + len(slot_b), SLOT_MAX_BYTES - len(slot_b)))
        zeros.append((0x00085520, 0x001E0000 - 0x00085520))
        zeros.append((0x00983EC0, 0x009A0000 - 0x00983EC0))
        zeros.append((0x00F00000, 0x00020000))  # Zero v12/v13 runtime LUT/State/Icon pool (0x00F00000..0x00F1FFFF, strictly < Seg 4!)

        meta = bytearray(HYBRID_HDR_SIZE)
        id1_off = len(meta)
        meta.extend(id1)
        id2_off = len(meta)
        meta.extend(id2)
        patches_off = len(meta)
        for addr, old_w, new_w in edits:
            meta.extend(struct.pack('<3I', addr, old_w, new_w))
        zeros_off = len(meta)
        for z_addr, z_sz in zeros:
            meta.extend(struct.pack('<2I', z_addr, z_sz))
        regions_off = len(meta)

        meta_copy_bytes = len(meta)
        if meta_copy_bytes > HYBRID_META_MAX_BYTES:
            raise ValueError(
                f'HYB2 元数据 {meta_copy_bytes} B 超出上限 {HYBRID_META_MAX_BYTES} B（edits={len(edits)}；请使用 --layout packed）'
            )

        payload = meta
        slot_a_off = len(payload)
        payload.extend(slot_a)
        slot_b_off = len(payload)
        payload.extend(slot_b)
        payload_total = len(payload)

        struct.pack_into(
            '<20I', payload, 0,
            HYBRID_MAGIC_HYB2, payload_total, 0, meta_copy_bytes,
            len(edits), 0, slot_a_off, len(slot_a), slot_b_off, len(slot_b),
            ID_CHECK_1_ADDR, ID_CHECK_1_SIZE, id1_off,
            ID_CHECK_2_ADDR, ID_CHECK_2_SIZE, id2_off,
            patches_off, regions_off, len(zeros), zeros_off,
        )
        struct.pack_into('<I', payload, 0x08, zlib.crc32(memoryview(payload)[0x0C:]) & 0xFFFFFFFF)

        loader.extend(payload)
        boot = bytes(loader)
        cls.verify(boot)
        info = dict(
            format='HYB2',
            requires_internal_nor='GFX100S 2.13',
            slot_a_bytes=len(slot_a),
            slot_b_bytes=len(slot_b),
            verified_word_edits=len(edits),
            meta_bytes=meta_copy_bytes,
            ffboot_bytes=len(boot),
            flash_writes=0,
        )
        return boot, info
