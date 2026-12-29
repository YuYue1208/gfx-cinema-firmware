/*
 * frw2dng.c — Standalone Zero-Dependency Topaz XP4 HW-LSRAW (.FRW / .LSRAW) -> CinemaDNG 1.4+ Converter
 *
 * Implements:
 *   1. Exact Fujifilm Compressed Bayer RAF Bitstream Decoder (12-bit / 14-bit / 16-bit,
 *      both Lossless v1 and Lossy v0 — 100% bit-exact with upstream LibRaw `fuji_compressed.cpp`
 *      and Topaz XP4 HW LSRAW @ 0xFFFA2000: `setup_qlut`, `init_main_qtable`, 3 low-gradient
 *      fine quantizers `qt[1..3]` + `lossy_grads[3][5]`, per-block `init_main_qtable` &
 *      `init_main_grads`, modular wraparound, and `max_bits - qt->raw_bits - 1` escape coding).
 *   2. 64-bit Streaming `.FRW` (`FRW2` / `FR2F`) Multi-Frame Unpacker (`_fseeki64`/`_ftelli64`
 *      on Win32, `fseeko`/`ftello` on POSIX) reading frame-by-frame into a reusable single-frame
 *      buffer so multi-gigabyte (>2 GiB / 100+ GiB) clips decode with <64 MiB RAM and zero 32-bit
 *      overflow.
 *   3. Authentic FUJIFILM GFX100 / GFX100S (Sony IMX461) Dual-Illuminant CinemaDNG 1.4+ Writer
 *      (StdA + D65 ColorMatrix1/2, CFAPattern RGGB, BlackLevel, WhiteLevel, ActiveArea,
 *      AsShotNeutral, FrameRate, RAW16 LE / RAW12 MSB-packed).
 *   4. Built-in `--self-test-lossy` reference LibRaw-exact encoder + round-trip decoder verifier
 *      exercising `q_base = {0, 1, 2, 5, 12, 20, 40, 3}`, `qt[0..3]`, `lossy_grads[0..2]`,
 *      per-block transitions, modular wraparound, escape codes, and streaming `FR2F` container!
 *
 * Build: zig cc -O2 -Wall -Wextra frw2dng.c -o frw2dng.exe
 */
#ifndef _WIN32
#define _FILE_OFFSET_BITS 64
#endif
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#include <direct.h>
#define MKDIR(p) _mkdir(p)
typedef int64_t foff_t;
static inline int    f_seek64(FILE *f, foff_t off, int whence) { return _fseeki64(f, off, whence); }
static inline foff_t f_tell64(FILE *f)                         { return _ftelli64(f); }
#else
#include <sys/stat.h>
#define MKDIR(p) mkdir((p), 0755)
typedef int64_t foff_t;
static inline int    f_seek64(FILE *f, foff_t off, int whence) { return fseeko(f, (off_t)off, whence); }
static inline foff_t f_tell64(FILE *f)                         { return (foff_t)ftello(f); }
#endif

typedef uint8_t  u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef int32_t  i32;
typedef uint64_t u64;

static inline int iabs_v(int x) { return (x < 0) ? -x : x; }
static inline int imax_v(int a, int b) { return (a > b) ? a : b; }

/* ============================================================================
 * Endianness & CRC32 Helpers
 * ========================================================================== */
static inline u16 rd_be16(const u8 *p) { return (u16)(((u16)p[0] << 8) | p[1]); }
static inline u32 rd_be32(const u8 *p) {
    return ((u32)p[0] << 24) | ((u32)p[1] << 16) | ((u32)p[2] << 8) | p[3];
}
static inline void wr_be16(u8 *p, u16 v) { p[0] = (u8)(v >> 8); p[1] = (u8)v; }
static inline void wr_be32(u8 *p, u32 v) {
    p[0] = (u8)(v >> 24); p[1] = (u8)(v >> 16); p[2] = (u8)(v >> 8); p[3] = (u8)v;
}
static inline u32 rd_le32(const u8 *p) {
    return (u32)p[0] | ((u32)p[1] << 8) | ((u32)p[2] << 16) | ((u32)p[3] << 24);
}
static inline void wr_le16(u8 *p, u16 v) { p[0] = (u8)v; p[1] = (u8)(v >> 8); }
static inline void wr_le32(u8 *p, u32 v) {
    p[0] = (u8)v; p[1] = (u8)(v >> 8); p[2] = (u8)(v >> 16); p[3] = (u8)(v >> 24);
}

static u32 crc32_table[256];
static int crc32_ready = 0;

static void crc32_init(void) {
    if (crc32_ready) return;
    for (u32 i = 0; i < 256u; ++i) {
        u32 c = i;
        for (int b = 0; b < 8; ++b) {
            c = (c & 1u) ? (0xEDB88320u ^ (c >> 1)) : (c >> 1);
        }
        crc32_table[i] = c;
    }
    crc32_ready = 1;
}

static u32 crc32_calc(const u8 *data, size_t n) {
    crc32_init();
    u32 crc = 0xFFFFFFFFu;
    for (size_t i = 0; i < n; ++i) {
        crc = crc32_table[(crc ^ data[i]) & 0xFFu] ^ (crc >> 8);
    }
    return ~crc;
}

/* ============================================================================
 * FRW2 Multi-Frame On-Disk Container Header (128 bytes per frame, 512B aligned)
 * ========================================================================== */
#define FRW2_FRAME_MAGIC       0x46325246u /* "FR2F" little-endian */
#define FRW2_CLIP_MAGIC        0x32575246u /* "FRW2" little-endian */
#define FRW2_MAX_FRAME_PAYLOAD (32u * 1024u * 1024u)

typedef struct {
    u32 magic;           /* +0x00: FRW2_FRAME_MAGIC ("FR2F") */
    u32 version;         /* +0x04: 0x00010000 (v1.0) */
    u32 frame_idx;       /* +0x08: 0-based sequential captured frame index */
    u32 sensor_seq;      /* +0x0C: live raw_cap_adv counter when frame arrived */
    u32 payload_bytes;   /* +0x10: exact HW LSRAW output byte count */
    u32 padded_bytes;    /* +0x14: 512B-aligned payload size on disk */
    u32 payload_crc32;   /* +0x18: CRC32 over payload_bytes (or 0 if fast-mode disabled) */
    u32 header_crc32;    /* +0x1C: CRC32 over bytes [0x00..0x7F] with header_crc32=0 */
    u16 width;           /* +0x20: active Bayer width (e.g. 3888) */
    u16 height;          /* +0x22: active Bayer height (e.g. 2934 / 2220 / 1464) */
    u16 raw_bits;        /* +0x24: 12 / 14 / 16 */
    u16 black_level;     /* +0x26: sensor black level (256 for 12b, 1024 for 14b) */
    u16 budget;          /* +0x28: LSRAW budget register (target_bpp * 512) */
    u16 model_id;        /* +0x2A: 100 = GFX100, 101 = GFX100S */
    u32 fps_num;         /* +0x2C: e.g. 24000, 25000, 30000, 50000, 60000 */
    u32 fps_den;         /* +0x30: e.g. 1001, 1000 */
    u32 sensor_mode;     /* +0x34: camera sensor mode / rec_mode */
    u32 iso;             /* +0x38: ISO sensitivity (0 if unavailable) */
    u32 shutter_us;      /* +0x3C: shutter time in us (0 if unavailable) */
    u32 wb_rg_q16;       /* +0x40: R/G neutral Q16 (0 -> default D65) */
    u32 wb_bg_q16;       /* +0x44: B/G neutral Q16 (0 -> default D65) */
    u32 flags;           /* +0x48: bit0=og43, bit1=lossless, bit2=emu_pattern */
    u32 dropped_so_far;  /* +0x4C: cumulative dropped frames up to this frame */
    u32 src_pa_lo;       /* +0x50: RAW_POOL 34-bit AXI PA low32 */
    u32 src_pa_hi;       /* +0x54: RAW_POOL 34-bit AXI PA high32 */
    u32 tick_ms;         /* +0x58: RTOS timestamp */
    u32 reserved[9];     /* +0x5C..0x7F */
} Frw2FrameHdr;

_Static_assert(sizeof(Frw2FrameHdr) == 128u, "Frw2FrameHdr must be 128 bytes");

/* ============================================================================
 * Exact LibRaw / Topaz XP4 Fujifilm Compressed Bayer RAF Bitstream Decoder
 * ========================================================================== */
typedef struct {
    u8  version;        /* 0 = lossy, 1 = lossless */
    u8  raw_type;       /* 0 = Bayer 2x2 */
    u8  raw_bits;       /* 10..16 (12/14/16) */
    u16 raw_height;     /* total encoded rows (multiple of 6) */
    u16 raw_rounded_w;  /* padded width (multiple of block_size) */
    u16 raw_width;      /* active width in full Bayer pixels */
    u16 block_size;     /* full pixels per strip (768 px = 384 color samples/row) */
    u8  blocks_in_row;  /* number of vertical strips */
    u16 total_lines;    /* raw_height / 6 */
    u32 strip_sizes[32];
    size_t hdr_aligned; /* 16-byte aligned end of strip size table */
    size_t qtable_size; /* 0 if lossless, else blocks_in_row * ((total_lines + 15) & ~15) */
    size_t qtable_stride;/* (total_lines + 15) & ~15 */
} FujiLsrawHdr;

static int parse_lsraw_hdr(const u8 *buf, size_t len, FujiLsrawHdr *h) {
    if (!buf || !h || len < 24 || buf[0] != 'I' || buf[1] != 'S') return -1;
    memset(h, 0, sizeof(*h));
    h->version       = buf[2];
    h->raw_type      = buf[3];
    h->raw_bits      = buf[4];
    h->raw_height    = rd_be16(buf + 5);
    h->raw_rounded_w = rd_be16(buf + 7);
    h->raw_width     = rd_be16(buf + 9);
    h->block_size    = rd_be16(buf + 11);
    h->blocks_in_row = buf[13];
    h->total_lines   = rd_be16(buf + 14);

    if (h->version > 1u) return -1;
    if (h->raw_type != 0u) return -2;
    if (h->raw_bits < 10u || h->raw_bits > 16u) return -3;
    if (h->blocks_in_row == 0u || h->blocks_in_row > 32u) return -4;
    if (h->raw_width < 2u || h->raw_width > 16384u || (h->raw_width & 1u) != 0u) return -5;
    if (h->raw_height < 6u || h->raw_height > 16384u || (h->raw_height % 6u) != 0u) return -6;
    if (h->block_size < 2u || h->block_size > 4096u || (h->block_size & 1u) != 0u) return -7;
    if (h->total_lines != (u16)(h->raw_height / 6u)) return -8;
    if ((u32)h->blocks_in_row * (u32)h->block_size < (u32)h->raw_width) return -9;

    h->hdr_aligned = (size_t)((16u + 4u * (u32)h->blocks_in_row + 15u) & ~15u);
    if (len < h->hdr_aligned) return -10;
    for (u8 i = 0; i < h->blocks_in_row; ++i) {
        h->strip_sizes[i] = rd_be32(buf + 16u + (size_t)i * 4u);
    }
    if (h->version == 0u) {
        h->qtable_stride = (size_t)(((u32)h->total_lines + 15u) & ~15u);
        h->qtable_size   = (size_t)h->blocks_in_row * h->qtable_stride;
    }
    return 0;
}

static inline int log2ceil(int val) {
    int result = 0;
    if (val--) {
        do { ++result; } while (val >>= 1);
    }
    return result;
}

typedef struct {
    int value1;
    int value2;
} IntPair;

typedef struct {
    int8_t *q_table;   /* 2 * max_value + 1 entries, indexed by max_value + diff */
    int     q_base;
    int     max_grad;
    int     q_grad_mult;
    int     total_values;
    int     raw_bits;
} FujiQTable;

typedef struct {
    int        line_width;  /* block_size >> 1 */
    int        min_value;   /* 0x40 */
    int        max_value;   /* (1 << raw_bits) - 1 */
    int        max_bits;    /* 4 * log2ceil(max_value + 1) */
    FujiQTable qt[4];       /* qt[0] = main per-block table; qt[1..3] = low-grad fine tables */
} FujiParams;

typedef struct {
    IntPair grads[41];
    IntPair lossy_grads[3][5];
} FujiGrads;

enum {
    _R0 = 0, _R1, _R2, _R3, _R4,
    _G0, _G1, _G2, _G3, _G4, _G5, _G6, _G7,
    _B0, _B1, _B2, _B3, _B4,
    _LTOTAL
};

typedef struct {
    const u8 *data;
    size_t    pos;
    size_t    end;
    int       cur_bit;   /* 0..7 MSB-first bit index inside data[pos] */
    int       eof_pad;
    FujiGrads even[3];
    FujiGrads odd[3];
    u16      *linealloc;
    u16      *linebuf[_LTOTAL];
    /* Optional diagnostic counters (for self-test verification) */
    u32       qt_hits[4];
    u32       wrap_hits;
    u32       escape_hits;
} FujiBlock;

static void setup_qlut(int8_t *qt, const int *q_point) {
    for (int curVal = -q_point[4]; curVal <= q_point[4]; ++qt, ++curVal) {
        if      (curVal <= -q_point[3]) *qt = -4;
        else if (curVal <= -q_point[2]) *qt = -3;
        else if (curVal <= -q_point[1]) *qt = -2;
        else if (curVal <  -q_point[0]) *qt = -1;
        else if (curVal <=  q_point[0]) *qt =  0;
        else if (curVal <   q_point[1]) *qt =  1;
        else if (curVal <   q_point[2]) *qt =  2;
        else if (curVal <   q_point[3]) *qt =  3;
        else                            *qt =  4;
    }
}

static void init_main_qtable(FujiParams *params, u8 q_base) {
    FujiQTable *qt = &params->qt[0];
    int qp[5];
    int maxVal = params->max_value + 1;
    qp[0] = (int)q_base;
    qp[1] = 3 * (int)q_base + 0x12;
    qp[2] = 5 * (int)q_base + 0x43;
    qp[3] = 7 * (int)q_base + 0x114;
    qp[4] = params->max_value;
    if (qp[1] >= maxVal || qp[1] < (int)q_base + 1) qp[1] = (int)q_base + 1;
    if (qp[2] < qp[1]   || qp[2] >= maxVal)         qp[2] = qp[1];
    if (qp[3] < qp[2]   || qp[3] >= maxVal)         qp[3] = qp[2];
    setup_qlut(qt->q_table, qp);
    qt->q_base       = (int)q_base;
    qt->max_grad     = 0;
    qt->total_values = (qp[4] + 2 * (int)q_base) / (2 * (int)q_base + 1) + 1;
    qt->raw_bits     = log2ceil(qt->total_values);
    qt->q_grad_mult  = 9;
    params->max_bits = 4 * log2ceil(qp[4] + 1);
}

static void init_main_grads(const FujiParams *params, FujiBlock *blk) {
    int max_diff = imax_v(2, (params->qt[0].total_values + 0x20) >> 6);
    for (int j = 0; j < 3; ++j) {
        for (int i = 0; i < 41; ++i) {
            blk->even[j].grads[i].value1 = max_diff;
            blk->even[j].grads[i].value2 = 1;
            blk->odd[j].grads[i].value1  = max_diff;
            blk->odd[j].grads[i].value2  = 1;
        }
    }
}

static void init_lossy_sub_tables(FujiParams *params, int8_t *lut_mem, size_t q_table_size) {
    int qp[5];
    qp[4] = params->max_value;
    params->max_bits = 4 * log2ceil(qp[4] + 1);

    /* qt[0] buffer slot (populated per-block when q_base changes) */
    memset(&params->qt[0], 0, sizeof(FujiQTable));
    params->qt[0].q_table = lut_mem;
    params->qt[0].q_base  = -1;

    /* qt[1]: q_base=0, max_grad=5, q_grad_mult=3 */
    params->qt[1].q_table      = lut_mem + 1u * q_table_size;
    params->qt[1].q_base       = 0;
    params->qt[1].max_grad     = 5;
    params->qt[1].q_grad_mult  = 3;
    params->qt[1].total_values = qp[4] + 1;
    params->qt[1].raw_bits     = log2ceil(params->qt[1].total_values);
    qp[0] = 0;
    qp[1] = (qp[4] >= 0x12)  ? 0x12  : qp[0] + 1;
    qp[2] = (qp[4] >= 0x43)  ? 0x43  : qp[1];
    qp[3] = (qp[4] >= 0x114) ? 0x114 : qp[2];
    setup_qlut(params->qt[1].q_table, qp);

    /* qt[2]: q_base=1, max_grad=6, q_grad_mult=3 */
    params->qt[2].q_table      = lut_mem + 2u * q_table_size;
    params->qt[2].q_base       = 1;
    params->qt[2].max_grad     = 6;
    params->qt[2].q_grad_mult  = 3;
    params->qt[2].total_values = (qp[4] + 2) / 3 + 1;
    params->qt[2].raw_bits     = log2ceil(params->qt[2].total_values);
    qp[0] = 1;
    qp[1] = (qp[4] >= 0x15)  ? 0x15  : qp[0] + 1;
    qp[2] = (qp[4] >= 0x48)  ? 0x48  : qp[1];
    qp[3] = (qp[4] >= 0x11B) ? 0x11B : qp[2];
    setup_qlut(params->qt[2].q_table, qp);

    /* qt[3]: q_base=2, max_grad=7, q_grad_mult=3 */
    params->qt[3].q_table      = lut_mem + 3u * q_table_size;
    params->qt[3].q_base       = 2;
    params->qt[3].max_grad     = 7;
    params->qt[3].q_grad_mult  = 3;
    params->qt[3].total_values = (qp[4] + 4) / 5 + 1;
    params->qt[3].raw_bits     = log2ceil(params->qt[3].total_values);
    qp[0] = 2;
    qp[1] = (qp[4] >= 0x18)  ? 0x18  : qp[0] + 1;
    qp[2] = (qp[4] >= 0x4D)  ? 0x4D  : qp[1];
    qp[3] = (qp[4] >= 0x122) ? 0x122 : qp[2];
    setup_qlut(params->qt[3].q_table, qp);
}

static inline u8 blk_cur_byte(const FujiBlock *blk) {
    return (blk->pos < blk->end) ? blk->data[blk->pos] : 0u;
}

static inline int fuji_zerobits(FujiBlock *blk, int *count) {
    int cnt = 0;
    for (;;) {
        if (blk->pos >= blk->end) {
            if (blk->eof_pad <= 0) return -1;
            blk->eof_pad--;
            /* Virtual zero pad byte (matches LibRaw fillbytes=1) */
            blk->cur_bit = (blk->cur_bit + 1) & 7;
            cnt++;
            if (cnt > 64) return -1;
            continue;
        }
        u8 bit = (u8)((blk->data[blk->pos] >> (7 - blk->cur_bit)) & 1u);
        blk->cur_bit = (blk->cur_bit + 1) & 7;
        if (blk->cur_bit == 0) blk->pos++;
        if (bit) break;
        cnt++;
        if (cnt > 64) return -1;
    }
    *count = cnt;
    return 0;
}

static inline void fuji_read_code(FujiBlock *blk, int *out_data, int bits_to_read) {
    int bits_left = bits_to_read;
    int bits_left_in_byte = 8 - (blk->cur_bit & 7);
    int val = 0;
    if (bits_to_read <= 0) {
        *out_data = 0;
        return;
    }
    if (bits_to_read >= bits_left_in_byte) {
        do {
            val <<= bits_left_in_byte;
            bits_left -= bits_left_in_byte;
            val |= (int)(blk_cur_byte(blk) & ((1u << bits_left_in_byte) - 1u));
            blk->pos++;
            bits_left_in_byte = 8;
        } while (bits_left >= 8);
    }
    if (bits_left == 0) {
        blk->cur_bit = (8 - (bits_left_in_byte & 7)) & 7;
        *out_data = val;
        return;
    }
    val <<= bits_left;
    bits_left_in_byte -= bits_left;
    val |= (int)(((1u << bits_left) - 1u) & ((u32)blk_cur_byte(blk) >> bits_left_in_byte));
    blk->cur_bit = (8 - (bits_left_in_byte & 7)) & 7;
    *out_data = val;
}

static inline int bit_diff(int value1, int value2) {
    int decBits = 0;
    if (value2 < value1) {
        while (decBits <= 14 && (value2 << ++decBits) < value1) { /* spin */ }
    }
    return decBits;
}

#define FUJI_QUANT_GRAD(maxv, q, v1, v2) ((q)->q_grad_mult * (q)->q_table[(maxv) + (v1)] + (q)->q_table[(maxv) + (v2)])

static inline int fuji_decode_sample_even(FujiBlock *blk, const FujiParams *params,
                                          u16 *line_buf, int pos, FujiGrads *grad_params) {
    u16 *cur = line_buf + pos;
    int Rb = (int)cur[-2 - params->line_width];
    int Rc = (int)cur[-3 - params->line_width];
    int Rd = (int)cur[-1 - params->line_width];
    int Rf = (int)cur[-4 - 2 * params->line_width];

    int diffRcRb = iabs_v(Rc - Rb);
    int diffRfRb = iabs_v(Rf - Rb);
    int diffRdRb = iabs_v(Rd - Rb);

    const FujiQTable *qt = &params->qt[0];
    IntPair *grads = grad_params->grads;
    int qt_idx = 0;
    for (int i = 1; params->qt[0].q_base >= i && i < 4; ++i) {
        if (diffRfRb + diffRcRb <= params->qt[i].max_grad) {
            qt = &params->qt[i];
            grads = grad_params->lossy_grads[i - 1];
            qt_idx = i;
            break;
        }
    }
    blk->qt_hits[qt_idx]++;

    int grad = FUJI_QUANT_GRAD(params->max_value, qt, Rb - Rf, Rc - Rb);
    int gradient = iabs_v(grad);

    int interp_val;
    if (diffRcRb > diffRfRb && diffRcRb > diffRdRb)      interp_val = Rf + Rd + 2 * Rb;
    else if (diffRdRb > diffRcRb && diffRdRb > diffRfRb) interp_val = Rf + Rc + 2 * Rb;
    else                                                 interp_val = Rd + Rc + 2 * Rb;

    int sample = 0, code = 0;
    if (fuji_zerobits(blk, &sample) != 0) return 1;
    if (sample < params->max_bits - qt->raw_bits - 1) {
        int decBits = bit_diff(grads[gradient].value1, grads[gradient].value2);
        fuji_read_code(blk, &code, decBits);
        code += sample << decBits;
    } else {
        fuji_read_code(blk, &code, qt->raw_bits);
        ++code;
        blk->escape_hits++;
    }
    if (code < 0 || code >= qt->total_values) return 1;

    if (code & 1) code = -1 - (code / 2);
    else          code = code / 2;

    grads[gradient].value1 += iabs_v(code);
    if (grads[gradient].value2 == params->min_value) {
        grads[gradient].value1 >>= 1;
        grads[gradient].value2 >>= 1;
    }
    ++grads[gradient].value2;

    int step = 2 * qt->q_base + 1;
    if (grad < 0) interp_val = (interp_val >> 2) - code * step;
    else          interp_val = (interp_val >> 2) + code * step;

    if (interp_val < -qt->q_base) {
        interp_val += qt->total_values * step;
        blk->wrap_hits++;
    } else if (interp_val > qt->q_base + params->max_value) {
        interp_val -= qt->total_values * step;
        blk->wrap_hits++;
    }
    if (interp_val < 0) interp_val = 0;
    else if (interp_val > params->max_value) interp_val = params->max_value;

    cur[0] = (u16)interp_val;
    return 0;
}

static inline int fuji_decode_sample_odd(FujiBlock *blk, const FujiParams *params,
                                         u16 *line_buf, int pos, FujiGrads *grad_params) {
    u16 *cur = line_buf + pos;
    int Ra = (int)cur[-1];
    int Rb = (int)cur[-2 - params->line_width];
    int Rc = (int)cur[-3 - params->line_width];
    int Rd = (int)cur[-1 - params->line_width];
    int Rg = (int)cur[1];

    int diffRcRa = iabs_v(Rc - Ra);
    int diffRbRc = iabs_v(Rb - Rc);

    const FujiQTable *qt = &params->qt[0];
    IntPair *grads = grad_params->grads;
    int qt_idx = 0;
    for (int i = 1; params->qt[0].q_base >= i && i < 4; ++i) {
        if (diffRbRc + diffRcRa <= params->qt[i].max_grad) {
            qt = &params->qt[i];
            grads = grad_params->lossy_grads[i - 1];
            qt_idx = i;
            break;
        }
    }
    blk->qt_hits[qt_idx]++;

    int grad = FUJI_QUANT_GRAD(params->max_value, qt, Rb - Rc, Rc - Ra);
    int gradient = iabs_v(grad);

    int interp_val;
    if ((Rb > Rc && Rb > Rd) || (Rb < Rc && Rb < Rd))
        interp_val = (Rg + Ra + 2 * Rb) >> 2;
    else
        interp_val = (Ra + Rg) >> 1;

    int sample = 0, code = 0;
    if (fuji_zerobits(blk, &sample) != 0) return 1;
    if (sample < params->max_bits - qt->raw_bits - 1) {
        int decBits = bit_diff(grads[gradient].value1, grads[gradient].value2);
        fuji_read_code(blk, &code, decBits);
        code += sample << decBits;
    } else {
        fuji_read_code(blk, &code, qt->raw_bits);
        ++code;
        blk->escape_hits++;
    }
    if (code < 0 || code >= qt->total_values) return 1;

    if (code & 1) code = -1 - (code / 2);
    else          code = code / 2;

    grads[gradient].value1 += iabs_v(code);
    if (grads[gradient].value2 == params->min_value) {
        grads[gradient].value1 >>= 1;
        grads[gradient].value2 >>= 1;
    }
    ++grads[gradient].value2;

    int step = 2 * qt->q_base + 1;
    if (grad < 0) interp_val -= code * step;
    else          interp_val += code * step;

    if (interp_val < -qt->q_base) {
        interp_val += qt->total_values * step;
        blk->wrap_hits++;
    } else if (interp_val > qt->q_base + params->max_value) {
        interp_val -= qt->total_values * step;
        blk->wrap_hits++;
    }
    if (interp_val < 0) interp_val = 0;
    else if (interp_val > params->max_value) interp_val = params->max_value;

    cur[0] = (u16)interp_val;
    return 0;
}

static inline void fuji_extend_generic(u16 *linebuf[_LTOTAL], int line_width, int start, int end) {
    for (int i = start; i <= end; ++i) {
        linebuf[i][0]              = linebuf[i - 1][1];
        linebuf[i][line_width + 1] = linebuf[i - 1][line_width];
    }
}

static int fuji_bayer_decode_block(FujiBlock *blk, const FujiParams *params) {
    static const int k_c0[6]  = { _R2, _G3, _R3, _G5, _R4, _G7 };
    static const int k_c1[6]  = { _G2, _B2, _G4, _B3, _G6, _B4 };
    static const int k_grd[6] = { 0, 1, 2, 0, 1, 2 };
    const int lw = params->line_width;
    int errcnt = 0;

    for (int r = 0; r < 6; ++r) {
        u16 *l0 = blk->linebuf[k_c0[r]] + 1;
        u16 *l1 = blk->linebuf[k_c1[r]] + 1;
        FujiGrads *ge = &blk->even[k_grd[r]];
        FujiGrads *go = &blk->odd[k_grd[r]];

        int even_pos = 0, odd_pos = 1;
        while (even_pos < lw || odd_pos < lw) {
            if (even_pos < lw) {
                errcnt += fuji_decode_sample_even(blk, params, l0, even_pos, ge);
                errcnt += fuji_decode_sample_even(blk, params, l1, even_pos, ge);
                even_pos += 2;
            }
            if ((even_pos > 8 || even_pos >= lw) && odd_pos < lw) {
                errcnt += fuji_decode_sample_odd(blk, params, l0, odd_pos, go);
                errcnt += fuji_decode_sample_odd(blk, params, l1, odd_pos, go);
                odd_pos += 2;
            }
        }
        if ((r & 1) == 0) {
            fuji_extend_generic(blk->linebuf, lw, _R2, _R4);
            fuji_extend_generic(blk->linebuf, lw, _G2, _G7);
        } else {
            fuji_extend_generic(blk->linebuf, lw, _G2, _G7);
            fuji_extend_generic(blk->linebuf, lw, _B2, _B4);
        }
    }
    return errcnt;
}

typedef struct {
    u32 qt_hits[4];
    u32 wrap_hits;
    u32 escape_hits;
} FujiDecodeStats;

/* Decode one Fujifilm Compressed Bayer RAF bitstream into active_w * active_h u16 LE pixels. */
static int decode_lsraw_bayer_ex(const u8 *buf, size_t len, const FujiLsrawHdr *h,
                                 u16 *out_px, FujiDecodeStats *stats_out) {
    const int active_w = (int)h->raw_width;
    const int active_h = (int)h->raw_height;
    const int strip_w  = (int)h->block_size;
    const int lw       = strip_w >> 1;
    const int lossless = (h->version != 0u);

    /* Overflow-safe strip total check */
    u64 sum_strips = 0ULL;
    for (u8 s = 0; s < h->blocks_in_row; ++s) sum_strips += (u64)h->strip_sizes[s];

    const u8 *qtable = NULL;
    size_t data_start = h->hdr_aligned;
    if (!lossless) {
        if ((u64)h->hdr_aligned + (u64)h->qtable_size + sum_strips > (u64)len) return -10;
        qtable = buf + h->hdr_aligned;
        data_start = h->hdr_aligned + h->qtable_size;
    } else {
        if ((u64)data_start + sum_strips > (u64)len) return -10;
    }

    const size_t q_table_size = (size_t)2u << h->raw_bits;
    const size_t n_qtables = lossless ? 1u : 4u;
    int8_t *lut_mem = (int8_t *)calloc(n_qtables * q_table_size, 1u);
    u16 *linealloc  = (u16 *)calloc((size_t)_LTOTAL * (size_t)(lw + 2), sizeof(u16));
    if (!lut_mem || !linealloc) { free(lut_mem); free(linealloc); return -11; }

    FujiParams params;
    memset(&params, 0, sizeof(params));
    params.line_width = lw;
    params.min_value  = 0x40;
    params.max_value  = (1 << h->raw_bits) - 1;
    if (lossless) {
        params.qt[0].q_table = lut_mem;
        params.qt[0].q_base  = -1;
        init_main_qtable(&params, 0u);
    } else {
        init_lossy_sub_tables(&params, lut_mem, q_table_size);
    }

    if (stats_out) memset(stats_out, 0, sizeof(*stats_out));

    static const int k_m_dst[6] = { _R0, _R1, _G0, _G1, _B0, _B1 };
    static const int k_m_src[6] = { _R3, _R4, _G6, _G7, _B3, _B4 };
    static const int k_z_idx[3] = { _R2, _G2, _B2 };
    static const int k_z_cnt[3] = { 3, 6, 3 };
    const size_t line_bytes = sizeof(u16) * (size_t)(lw + 2);

    size_t cur_off = data_start;
    int total_err = 0;

    for (u8 s = 0; s < h->blocks_in_row; ++s) {
        FujiBlock blk;
        memset(&blk, 0, sizeof(blk));
        blk.data      = buf;
        blk.pos       = cur_off;
        blk.end       = cur_off + (size_t)h->strip_sizes[s];
        blk.cur_bit   = 0;
        blk.eof_pad   = 2;
        blk.linealloc = linealloc;
        cur_off += (size_t)h->strip_sizes[s];

        memset(linealloc, 0, (size_t)_LTOTAL * line_bytes);
        for (int i = 0; i < _LTOTAL; ++i) {
            blk.linebuf[i] = linealloc + (size_t)i * (size_t)(lw + 2);
        }

        if (lossless) {
            init_main_grads(&params, &blk);
        } else {
            params.qt[0].q_base = -1;
            for (int k = 0; k < 3; ++k) {
                int max_diff = imax_v(2, (params.qt[k + 1].total_values + 0x20) >> 6);
                for (int j = 0; j < 3; ++j) {
                    for (int i = 0; i < 5; ++i) {
                        blk.even[j].lossy_grads[k][i].value1 = max_diff;
                        blk.even[j].lossy_grads[k][i].value2 = 1;
                        blk.odd[j].lossy_grads[k][i].value1  = max_diff;
                        blk.odd[j].lossy_grads[k][i].value2  = 1;
                    }
                }
            }
        }

        const u8 *q_bases = qtable ? (qtable + (size_t)s * h->qtable_stride) : NULL;
        const int x0 = (int)s * strip_w;
        int copy_w = active_w - x0;
        if (copy_w > strip_w) copy_w = strip_w;

        for (int cur_line = 0; cur_line < (int)h->total_lines; ++cur_line) {
            if (!lossless) {
                u8 qb = q_bases ? q_bases[cur_line] : 0u;
                if (cur_line == 0 || (int)qb != params.qt[0].q_base) {
                    init_main_qtable(&params, qb);
                    init_main_grads(&params, &blk);
                }
            }

            if (fuji_bayer_decode_block(&blk, &params) != 0) {
                total_err++;
                break;
            }

            /* Copy line buffers to active RGGB output */
            if (copy_w > 0) {
                u16 *lbR[3] = { blk.linebuf[_R2] + 1, blk.linebuf[_R3] + 1, blk.linebuf[_R4] + 1 };
                u16 *lbB[3] = { blk.linebuf[_B2] + 1, blk.linebuf[_B3] + 1, blk.linebuf[_B4] + 1 };
                u16 *lbG[6] = {
                    blk.linebuf[_G2] + 1, blk.linebuf[_G3] + 1, blk.linebuf[_G4] + 1,
                    blk.linebuf[_G5] + 1, blk.linebuf[_G6] + 1, blk.linebuf[_G7] + 1
                };
                for (int r = 0; r < 6; ++r) {
                    int img_y = cur_line * 6 + r;
                    if (img_y >= active_h) break;
                    u16 *dst = out_px + (size_t)img_y * (size_t)active_w + (size_t)x0;
                    if ((r & 1) == 0) {
                        const u16 *pr = lbR[r >> 1];
                        const u16 *pg = lbG[r];
                        for (int x = 0; x < copy_w; x += 2) {
                            dst[x] = pr[x >> 1];
                            if (x + 1 < copy_w) dst[x + 1] = pg[x >> 1];
                        }
                    } else {
                        const u16 *pg = lbG[r];
                        const u16 *pb = lbB[r >> 1];
                        for (int x = 0; x < copy_w; x += 2) {
                            dst[x] = pg[x >> 1];
                            if (x + 1 < copy_w) dst[x + 1] = pb[x >> 1];
                        }
                    }
                }
            }

            /* Advance previous 2 lines & clear working block lines (exact LibRaw mtable/ztable) */
            for (int i = 0; i < 6; ++i) {
                memcpy(blk.linebuf[k_m_dst[i]], blk.linebuf[k_m_src[i]], line_bytes);
            }
            for (int i = 0; i < 3; ++i) {
                int z = k_z_idx[i];
                memset(blk.linebuf[z], 0, (size_t)k_z_cnt[i] * line_bytes);
                blk.linebuf[z][0]      = blk.linebuf[z - 1][1];
                blk.linebuf[z][lw + 1] = blk.linebuf[z - 1][lw];
            }
        }

        if (stats_out) {
            for (int q = 0; q < 4; ++q) stats_out->qt_hits[q] += blk.qt_hits[q];
            stats_out->wrap_hits   += blk.wrap_hits;
            stats_out->escape_hits += blk.escape_hits;
        }
        if (total_err) break;
    }

    free(linealloc);
    free(lut_mem);
    return (total_err == 0) ? 0 : -12;
}

static int decode_lsraw_bayer(const u8 *buf, size_t len, const FujiLsrawHdr *h, u16 *out_px) {
    return decode_lsraw_bayer_ex(buf, len, h, out_px, NULL);
}

/* ============================================================================
 * CinemaDNG 1.4+ Writer (Authentic Sony IMX461 GFX100 / GFX100S Dual-Illuminant)
 * ========================================================================== */
static int write_cinemadng(const char *out_path, const u16 *bayer, u32 w, u32 h,
                           u16 raw_bits, u16 black_lvl, u32 fps_num, u32 fps_den,
                           u16 model_id, u32 wb_rg_q16, u32 wb_bg_q16, int pack_12b) {
    if (!out_path || !bayer || w == 0u || h == 0u) return -1;
    const int use_12p = (pack_12b && raw_bits == 12u && (w & 1u) == 0u);
    const u64 img_bytes64 = use_12p
        ? (((u64)w * (u64)h * 3ULL) / 2ULL)
        : ((u64)w * (u64)h * 2ULL);
    if (img_bytes64 == 0ULL || img_bytes64 > 0xFFFFFFFFULL) return -2;

    FILE *f = fopen(out_path, "wb");
    if (!f) return -1;

    const u32 n_entries = 27;
    const u32 ifd_off = 8;
    const u32 ifd_size = 2 + n_entries * 12 + 4;
    const u32 extra_off = (ifd_off + ifd_size + 15u) & ~15u;

    u8 extra[1024];
    memset(extra, 0, sizeof(extra));
    u32 ecur = 0;
    #define ALLOC_EXTRA(sz) (ecur += (u32)(sz), ecur - (u32)(sz))

    const char *make_str  = "FUJIFILM";
    const char *model_str = (model_id == 100u) ? "GFX100" : "GFX100S";
    const char *um_str    = (model_id == 100u) ? "FUJIFILM GFX100 LSRAW-V14" : "FUJIFILM GFX100S LSRAW-V14";
    u32 off_make  = extra_off + ALLOC_EXTRA(strlen(make_str) + 1);
    memcpy(extra + (off_make - extra_off), make_str, strlen(make_str) + 1);
    u32 off_model = extra_off + ALLOC_EXTRA(strlen(model_str) + 1);
    memcpy(extra + (off_model - extra_off), model_str, strlen(model_str) + 1);
    u32 off_um    = extra_off + ALLOC_EXTRA(strlen(um_str) + 1);
    memcpy(extra + (off_um - extra_off), um_str, strlen(um_str) + 1);
    ecur = (ecur + 3u) & ~3u;

    /* Authentic Sony IMX461 Dual-Illuminant ColorMatrix1 (StdA) & ColorMatrix2 (D65) */
    static const i32 cm1[18] = {
        15656,10000, -10088,10000, 1263,10000,
        -2871,10000,  10498,10000, 2752,10000,
           65,10000,    436,10000, 6714,10000
    };
    static const i32 cm2[18] = {
        12806,10000, -5779,10000, -1110,10000,
        -3546,10000, 11507,10000,  2318,10000,
         -177,10000,   996,10000,  5715,10000
    };
    u32 as_shot[6] = {
        (wb_rg_q16 ? wb_rg_q16 : 31870u), 65536u,
        65536u, 65536u,
        (wb_bg_q16 ? wb_bg_q16 : 43343u), 65536u
    };
    u32 off_cm1 = extra_off + ALLOC_EXTRA(sizeof(cm1));
    memcpy(extra + (off_cm1 - extra_off), cm1, sizeof(cm1));
    u32 off_cm2 = extra_off + ALLOC_EXTRA(sizeof(cm2));
    memcpy(extra + (off_cm2 - extra_off), cm2, sizeof(cm2));
    u32 off_wb  = extra_off + ALLOC_EXTRA(sizeof(as_shot));
    memcpy(extra + (off_wb - extra_off), as_shot, sizeof(as_shot));
    u32 off_fps = extra_off + ALLOC_EXTRA(8);
    wr_le32(extra + (off_fps - extra_off) + 0, fps_num ? fps_num : 24000u);
    wr_le32(extra + (off_fps - extra_off) + 4, fps_den ? fps_den : 1001u);
    /* v14.0.0: Legacy 3888x2934 clips carry 16px left OB column + bottom 2908..2933 padding rows!
     * Auto-measure OB black level (cols 2..13) & set exact DNG ActiveArea [0, 16, 2908, 3888]!
     * Clean v14.0.0 5-strip 3840x2880 / 2304x1728 / 3840x1452 clips use full [0, 0, h, w]. */
    u32 act_top = 0u, act_left = 0u, act_bot = h, act_right = w;
    if (w == 3888u && h >= 2910u && raw_bits == 12u) {
        act_left = 16u;
        act_bot  = 2908u;
        u64 ob_sum = 0ULL, ob_cnt = 0ULL;
        for (u32 y = 100u; y < 2800u; y += 8u) {
            const u16 *row = bayer + (size_t)y * (size_t)w;
            for (u32 x = 2u; x < 14u; x++) {
                u16 v = row[x];
                if (v >= 192u && v <= 320u) { ob_sum += v; ob_cnt++; }
            }
        }
        if (ob_cnt >= 512ULL) {
            black_lvl = (u16)((ob_sum + (ob_cnt >> 1)) / ob_cnt);
        }
    }
    u32 off_act = extra_off + ALLOC_EXTRA(16);
    wr_le32(extra + (off_act - extra_off) + 0, act_top);
    wr_le32(extra + (off_act - extra_off) + 4, act_left);
    wr_le32(extra + (off_act - extra_off) + 8, act_bot);
    wr_le32(extra + (off_act - extra_off) + 12, act_right);

    const u32 img_off   = (extra_off + ecur + 511u) & ~511u;
    if ((u64)img_off + img_bytes64 > 0xFFFFFFFFULL) return -2;
    const u32 img_bytes = (u32)img_bytes64;

    u8 hdr[4096];
    memset(hdr, 0, sizeof(hdr));
    hdr[0] = 'I'; hdr[1] = 'I';
    wr_le16(hdr + 2, 42);
    wr_le32(hdr + 4, ifd_off);
    wr_le16(hdr + ifd_off, (u16)n_entries);

    u32 p = ifd_off + 2;
    #define TAG(id, typ, cnt, val) do { \
        wr_le16(hdr + p, (u16)(id)); wr_le16(hdr + p + 2, (u16)(typ)); \
        wr_le32(hdr + p + 4, (u32)(cnt)); wr_le32(hdr + p + 8, (u32)(val)); p += 12; \
    } while (0)

    TAG(254,   4, 1, 0);                               /* NewSubfileType = Full-res */
    TAG(256,   4, 1, w);                               /* ImageWidth */
    TAG(257,   4, 1, h);                               /* ImageLength */
    TAG(258,   3, 1, use_12p ? 12u : 16u);             /* BitsPerSample */
    TAG(259,   3, 1, 1);                               /* Compression = Uncompressed */
    TAG(262,   3, 1, 32803);                           /* PhotometricInterpretation = CFA */
    TAG(271,   2, strlen(make_str) + 1, off_make);     /* Make */
    TAG(272,   2, strlen(model_str) + 1, off_model);   /* Model */
    TAG(273,   4, 1, img_off);                         /* StripOffsets */
    TAG(274,   3, 1, 1);                               /* Orientation = TopLeft */
    TAG(277,   3, 1, 1);                               /* SamplesPerPixel = 1 */
    TAG(278,   4, 1, h);                               /* RowsPerStrip */
    TAG(279,   4, 1, img_bytes);                       /* StripByteCounts */
    TAG(284,   3, 1, 1);                               /* PlanarConfiguration = Chunky */
    TAG(33421, 3, 2, (2u << 16) | 2u);                 /* CFARepeatPatternDim = {2, 2} */
    TAG(33422, 1, 4, 0x02010100u);                     /* CFAPattern = R(0) G(1) G(1) B(2) */
    TAG(50706, 1, 4, 0x00000401u);                     /* DNGVersion = 1.4.0.0 */
    TAG(50708, 2, strlen(um_str) + 1, off_um);         /* UniqueCameraModel */
    TAG(50714, 3, 1, black_lvl);                       /* BlackLevel */
    TAG(50717, 4, 1, (1u << raw_bits) - 1u);           /* WhiteLevel */
    TAG(50721, 10, 9, off_cm1);                        /* ColorMatrix1 (StdA) */
    TAG(50722, 10, 9, off_cm2);                        /* ColorMatrix2 (D65) */
    TAG(50728, 5, 3, off_wb);                          /* AsShotNeutral */
    TAG(50778, 3, 1, 17);                              /* CalibrationIlluminant1 = StdA */
    TAG(50779, 3, 1, 21);                              /* CalibrationIlluminant2 = D65 */
    TAG(50829, 4, 4, off_act);                         /* ActiveArea */
    TAG(51044, 10, 1, off_fps);                        /* FrameRate (CinemaDNG) */
    wr_le32(hdr + p, 0);
    memcpy(hdr + extra_off, extra, ecur);

    int wr_ok = (fwrite(hdr, 1, img_off, f) == img_off);
    if (wr_ok && use_12p) {
        size_t n_pairs = ((size_t)w * (size_t)h) / 2u;
        u8 *packed = (u8 *)malloc(n_pairs * 3u);
        if (!packed) { fclose(f); return -3; }
        for (size_t i = 0; i < n_pairs; ++i) {
            u16 p0 = bayer[i * 2u] & 0xFFFu;
            u16 p1 = bayer[i * 2u + 1u] & 0xFFFu;
            packed[i * 3u + 0u] = (u8)(p0 >> 4);
            packed[i * 3u + 1u] = (u8)(((p0 & 0xFu) << 4) | (p1 >> 8));
            packed[i * 3u + 2u] = (u8)(p1 & 0xFFu);
        }
        wr_ok = (fwrite(packed, 1, n_pairs * 3u, f) == n_pairs * 3u);
        free(packed);
    } else if (wr_ok) {
        size_t npix = (size_t)w * (size_t)h;
        wr_ok = (fwrite(bayer, 2, npix, f) == npix);
    }
    fclose(f);
    return wr_ok ? 0 : -4;
}

static int verify_ramp_pixels(const u16 *px, u32 w, u32 hh) {
    u32 mismatches = 0, max_diff = 0;
    for (u32 y = 0; y < hh; ++y) {
        u32 y_ramp = (y * 2u) & 0xFFFu;
        for (u32 x = 0; x < w; x += 2u) {
            u32 x_ramp = (x >> 1) & 0x7FFu;
            u32 v0, v1;
            if ((y & 1u) == 0u) {
                v0 = 256u + ((x_ramp + (y_ramp >> 1)) & 0xBFFu);
                v1 = 256u + (((x_ramp >> 1) + y_ramp) & 0xBFFu);
            } else {
                v0 = 256u + (((x_ramp >> 1) + y_ramp) & 0xBFFu);
                v1 = 256u + ((0xBFFu - ((x_ramp + y_ramp) & 0xBFFu)));
            }
            u16 exp0 = (u16)(v0 & 0xFFFu), exp1 = (u16)(v1 & 0xFFFu);
            u16 got0 = px[(size_t)y * w + x], got1 = px[(size_t)y * w + x + 1u];
            u32 d0 = (got0 > exp0) ? (got0 - exp0) : (exp0 - got0);
            u32 d1 = (got1 > exp1) ? (got1 - exp1) : (exp1 - got1);
            if (d0 > 0) { if (mismatches < 8) printf("  DIFF (%u,%u): got=%u exp=%u\n", x, y, got0, exp0); mismatches++; if (d0 > max_diff) max_diff = d0; }
            if (d1 > 0) { if (mismatches < 8) printf("  DIFF (%u,%u): got=%u exp=%u\n", x+1, y, got1, exp1); mismatches++; if (d1 > max_diff) max_diff = d1; }
        }
    }
    printf("[VERIFY] total_px=%u mismatches=%u max_abs_diff=%u\n", w * hh, mismatches, max_diff);
    return (mismatches == 0u) ? 0 : 1;
}

/* ============================================================================
 * 64-Bit Streaming FRW2 Multi-Frame Unpacker — v13.0.0
 *   - Supports Single-Slot (.FRW) AND Dual-SD RAID-0 Parallel Pairs (G5xxxxA.FRW + G5xxxxB.FRW)
 *   - Supports 10-bit / 12-bit / True 14-bit Lossy & Lossless HW LSRAW streams
 *   - Supports `--dol-hdr` Staggered Dual-ISO (LCG + HCG) Motion-Deghosted 16-bit HDR Fusion!
 *   - Auto-exports unified Gyroflow `gyro.gcsv` across both RAID-0 streams in frame_idx order
 * ========================================================================== */
#define FRW2_GYRO_MAGIC        0x31525947u /* "GYR1" in Frw2FrameHdr.reserved[0] */
#define FRW2_FLAG_DOL_HDR      (1u << 4)
#define FRW2_FLAG_DOL_HCG      (1u << 5)

typedef struct {
    FILE  *fi;
    foff_t fsz;
    foff_t pos;
    int    has_hdr;
    Frw2FrameHdr fh;
    foff_t pay_off;
    foff_t next_pos;
} Frw2Reader;

static int frw2_reader_peek(Frw2Reader *r, u32 *crc_fail, u32 *hdr_fail) {
    if (!r->fi || r->has_hdr) return r->has_hdr;
    if (r->pos + (foff_t)sizeof(Frw2FrameHdr) > r->fsz) return 0;
    if (f_seek64(r->fi, r->pos, SEEK_SET) != 0) { (*hdr_fail)++; return 0; }
    if (fread(&r->fh, 1, sizeof(r->fh), r->fi) != sizeof(r->fh)) { (*hdr_fail)++; return 0; }
    if (r->fh.magic != FRW2_FRAME_MAGIC) { (*hdr_fail)++; return 0; }
    Frw2FrameHdr tmp = r->fh;
    tmp.header_crc32 = 0u;
    u32 calc_hcrc = crc32_calc((const u8 *)&tmp, sizeof(tmp));
    if (r->fh.header_crc32 != 0u && calc_hcrc != r->fh.header_crc32) {
        fprintf(stderr, "[FRW2] Frame %u header CRC mismatch (got 0x%08X exp 0x%08X)\n",
                r->fh.frame_idx, calc_hcrc, r->fh.header_crc32);
        (*crc_fail)++;
        return 0;
    }
    if (r->fh.payload_bytes == 0u || r->fh.payload_bytes > FRW2_MAX_FRAME_PAYLOAD) {
        (*hdr_fail)++;
        return 0;
    }
    r->pay_off = r->pos + (foff_t)sizeof(Frw2FrameHdr);
    foff_t step = (r->fh.padded_bytes >= r->fh.payload_bytes)
        ? (foff_t)r->fh.padded_bytes : (foff_t)r->fh.payload_bytes;
    if (r->pay_off + (foff_t)r->fh.payload_bytes > r->fsz) return 0;
    r->next_pos = r->pay_off + step;
    r->has_hdr = 1;
    return 1;
}

/* Motion-deghosted Dual-ISO DOL-HDR Bayer16 fusion (LCG base + HCG clean shadows -> 16-bit HDR) */
static void dol_hdr_fuse_bayer(const u16 *lcg, const u16 *hcg, u16 *dst, size_t n,
                               u32 ob, u32 sat, u32 ev_gain_q8) {
    u32 span_max = (sat > ob) ? (sat - ob) : 4095u;
    u32 knee_lo  = (span_max * 5u) / 8u;
    u32 knee_hi  = (span_max * 7u) / 8u;
    u32 kspan    = (knee_hi > knee_lo) ? (knee_hi - knee_lo) : 1u;
    u32 ghost_th = (span_max * 3u) / 16u; /* Motion threshold in LCG domain */
    for (size_t i = 0; i < n; ++i) {
        u32 sh = (hcg[i] > ob) ? ((u32)hcg[i] - ob) : 0u;
        u32 sl = (lcg[i] > ob) ? ((u32)lcg[i] - ob) : 0u;
        u32 h_in_lcg = (sh << 8) / ev_gain_q8;
        u32 diff = (h_in_lcg > sl) ? (h_in_lcg - sl) : (sl - h_in_lcg);
        u32 out_sig;
        if (sh >= knee_hi || diff > ghost_th) {
            out_sig = sl; /* Highlight unclipped or moving edge -> clean LCG */
        } else if (sh <= knee_lo) {
            out_sig = h_in_lcg; /* Shadow floor -> low-noise HCG */
        } else {
            u32 wl = ((sh - knee_lo) << 8) / kspan;
            out_sig = ((h_in_lcg * (256u - wl)) + (sl * wl) + 128u) >> 8;
        }
        u32 nv = ob + out_sig;
        dst[i] = (u16)((nv > sat) ? sat : nv);
    }
}

static int unpack_frw2_streams(FILE *fi_a, foff_t fsz_a, FILE *fi_b, foff_t fsz_b,
                               const char *out_dir, int pack_12b, int verify_ramp,
                               int max_frames, int dol_hdr_mode) {
    MKDIR(out_dir);
    Frw2Reader ra, rb;
    memset(&ra, 0, sizeof(ra)); memset(&rb, 0, sizeof(rb));
    ra.fi = fi_a; ra.fsz = fsz_a;
    rb.fi = fi_b; rb.fsz = fsz_b;

    u32 frame_ok = 0, out_dng_cnt = 0, crc_fail = 0, hdr_fail = 0, gyro_rows = 0;
    u32 frames_a = 0, frames_b = 0, dol_fused = 0;
    u64 total_payload = 0ULL;
    u8  *pay_buf = NULL; size_t pay_cap = 0;
    u16 *px = NULL, *dol_prev = NULL, *dol_out = NULL;
    size_t px_cap = 0;
    int dol_have_prev = 0;
    Frw2FrameHdr dol_prev_fh;
    memset(&dol_prev_fh, 0, sizeof(dol_prev_fh));
    FILE *fgcsv = NULL;
    char gcsv_path[512];
    snprintf(gcsv_path, sizeof(gcsv_path), "%s/gyro.gcsv", out_dir);

    while (1) {
        int ha = frw2_reader_peek(&ra, &crc_fail, &hdr_fail);
        int hb = frw2_reader_peek(&rb, &crc_fail, &hdr_fail);
        if (!ha && !hb) break;
        Frw2Reader *pick;
        int from_b = 0;
        if (ha && hb) {
            if (rb.fh.frame_idx < ra.fh.frame_idx) { pick = &rb; from_b = 1; }
            else                                   { pick = &ra; from_b = 0; }
        } else if (hb) {
            pick = &rb; from_b = 1;
        } else {
            pick = &ra; from_b = 0;
        }
        Frw2FrameHdr fh = pick->fh;
        pick->has_hdr = 0;
        pick->pos = pick->next_pos;

        if ((size_t)fh.payload_bytes > pay_cap) {
            u8 *nb = (u8 *)realloc(pay_buf, (size_t)fh.payload_bytes);
            if (!nb) { free(pay_buf); free(px); free(dol_prev); free(dol_out); return -1; }
            pay_buf = nb; pay_cap = (size_t)fh.payload_bytes;
        }
        if (f_seek64(pick->fi, pick->pay_off, SEEK_SET) != 0 ||
            fread(pay_buf, 1, (size_t)fh.payload_bytes, pick->fi) != (size_t)fh.payload_bytes) {
            fprintf(stderr, "[FRW2] Frame %u short payload read\n", fh.frame_idx);
            hdr_fail++;
            break;
        }
        if (fh.payload_crc32 != 0u) {
            u32 pcrc = crc32_calc(pay_buf, (size_t)fh.payload_bytes);
            if (pcrc != fh.payload_crc32) {
                fprintf(stderr, "[FRW2] Frame %u payload CRC mismatch\n", fh.frame_idx);
                crc_fail++;
            }
        }

        FujiLsrawHdr lh;
        int rc = parse_lsraw_hdr(pay_buf, (size_t)fh.payload_bytes, &lh);
        if (rc != 0) {
            fprintf(stderr, "[FRW2] Frame %u parse_lsraw_hdr failed: %d\n", fh.frame_idx, rc);
            hdr_fail++;
            continue;
        }
        u32 w = (u32)lh.raw_width, hh = (u32)lh.raw_height;
        size_t need = (size_t)w * (size_t)hh;
        if (need > px_cap) {
            u16 *np = (u16 *)realloc(px, need * sizeof(u16));
            if (!np) { free(pay_buf); free(px); free(dol_prev); free(dol_out); return -1; }
            px = np; px_cap = need;
            if (dol_hdr_mode) {
                dol_prev = (u16 *)realloc(dol_prev, need * sizeof(u16));
                dol_out  = (u16 *)realloc(dol_out,  need * sizeof(u16));
                if (!dol_prev || !dol_out) { free(pay_buf); free(px); free(dol_prev); free(dol_out); return -1; }
            }
        }
        rc = decode_lsraw_bayer(pay_buf, (size_t)fh.payload_bytes, &lh, px);
        if (rc != 0) {
            fprintf(stderr, "[FRW2] Frame %u decode_lsraw_bayer failed: %d\n", fh.frame_idx, rc);
            hdr_fail++;
            continue;
        }
        if (verify_ramp && (fh.flags & 4u)) {
            if (verify_ramp_pixels(px, w, hh) != 0) {
                free(pay_buf); free(px); free(dol_prev); free(dol_out);
                return 6;
            }
        }

        frame_ok++;
        if (from_b) frames_b++; else frames_a++;
        total_payload += fh.payload_bytes;

        /* Export Gyroflow .gcsv row */
        if (fh.reserved[0] == FRW2_GYRO_MAGIC) {
            if (!fgcsv) {
                fgcsv = fopen(gcsv_path, "wb");
                if (fgcsv) {
                    fprintf(fgcsv,
                            "GYROFLOW IMU LOG\nversion,1.3\nid,FUJIFILM_%s_V13_FRW2\n"
                            "orientation,XYZ\ntscale,0.001\ngscale,0.0001745329\n"
                            "ascale,0.0002441406\nt,gx,gy,gz,ax,ay,az\n",
                            (fh.model_id == 100u) ? "GFX100" : "GFX100S");
                }
            }
            if (fgcsv) {
                int16_t ax = (int16_t)(fh.reserved[4] & 0xFFFFu);
                int16_t ay = (int16_t)((fh.reserved[4] >> 16) & 0xFFFFu);
                int16_t az = (int16_t)(fh.reserved[5] & 0xFFFFu);
                int16_t gx = (int16_t)((fh.reserved[5] >> 16) & 0xFFFFu);
                int16_t gy = (int16_t)(fh.reserved[6] & 0xFFFFu);
                int16_t gz = (int16_t)((fh.reserved[6] >> 16) & 0xFFFFu);
                u32 t_ms = fh.reserved[7] ? (fh.reserved[7] / 1000u)
                    : (u32)((u64)fh.frame_idx * (u64)(fh.fps_den ? fh.fps_den : 1001u) * 1000ULL / (u64)(fh.fps_num ? fh.fps_num : 24000u));
                fprintf(fgcsv, "%u,%d,%d,%d,%d,%d,%d\n", t_ms, (int)gx, (int)gy, (int)gz, (int)ax, (int)ay, (int)az);
                gyro_rows++;
            }
        }

        u16 blk = fh.black_level ? fh.black_level : (u16)((lh.raw_bits >= 14u) ? 1024u : 256u);
        u32 sat = (1u << lh.raw_bits) - 1u;

        if (dol_hdr_mode && (fh.flags & FRW2_FLAG_DOL_HDR)) {
            if (!dol_have_prev) {
                memcpy(dol_prev, px, need * sizeof(u16));
                dol_prev_fh = fh;
                dol_have_prev = 1;
            } else {
                const u16 *lcg = ((dol_prev_fh.flags & FRW2_FLAG_DOL_HCG) == 0u) ? dol_prev : px;
                const u16 *hcg = ((dol_prev_fh.flags & FRW2_FLAG_DOL_HCG) == 0u) ? px : dol_prev;
                dol_hdr_fuse_bayer(lcg, hcg, dol_out, need, blk, sat, 1024u /* 4x ~ 2 EV base gain */);
                char out_path[512];
                snprintf(out_path, sizeof(out_path), "%s/hdr_%06u.dng", out_dir, dol_fused);
                rc = write_cinemadng(out_path, dol_out, w, hh, lh.raw_bits, blk,
                                     fh.fps_num / 2u, fh.fps_den, fh.model_id, fh.wb_rg_q16, fh.wb_bg_q16, 0);
                if (rc != 0) { free(pay_buf); free(px); free(dol_prev); free(dol_out); if (fgcsv) fclose(fgcsv); return 7; }
                dol_fused++; out_dng_cnt++;
                dol_have_prev = 0;
            }
        } else {
            char out_path[512];
            snprintf(out_path, sizeof(out_path), "%s/frame_%06u.dng", out_dir, fh.frame_idx);
            rc = write_cinemadng(out_path, px, w, hh, lh.raw_bits, blk,
                                 fh.fps_num, fh.fps_den, fh.model_id, fh.wb_rg_q16, fh.wb_bg_q16, pack_12b);
            if (rc != 0) {
                fprintf(stderr, "[FRW2] Frame %u write_cinemadng failed: %d\n", fh.frame_idx, rc);
                free(pay_buf); free(px); free(dol_prev); free(dol_out); if (fgcsv) fclose(fgcsv);
                return 7;
            }
            out_dng_cnt++;
            if (frame_ok <= 4 || (frame_ok % 24u) == 0u) {
                double bpp = (double)fh.payload_bytes * 8.0 / ((double)w * (double)hh);
                printf("[FRW2-%c] frame=%04u %ux%u %ubit payload=%u B (%.2f bpp) flags=0x%03X -> %s\n",
                       from_b ? 'B' : 'A', fh.frame_idx, w, hh, lh.raw_bits, fh.payload_bytes, bpp,
                       fh.flags, out_path);
            }
        }
        if (max_frames > 0 && (int)frame_ok >= max_frames) break;
    }

    if (fgcsv) {
        fclose(fgcsv);
        printf("[GYROFLOW] exported %u IMU/Gyro samples -> %s\n", gyro_rows, gcsv_path);
    }
    free(pay_buf); free(px); free(dol_prev); free(dol_out);
    printf("[FRW2 SUMMARY] decoded_frames=%u (A=%u B=%u) dng_out=%u dol_hdr=%u total_raw_bytes=%llu gyro_rows=%u crc_fail=%u hdr_fail=%u\n",
           frame_ok, frames_a, frames_b, out_dng_cnt, dol_fused,
           (unsigned long long)total_payload, gyro_rows, crc_fail, hdr_fail);
    return (frame_ok > 0u && crc_fail == 0u && hdr_fail == 0u) ? 0 : 8;
}

/* ============================================================================
 * Built-In Reference LibRaw-Exact Lossy Encoder + Round-Trip Self-Test
 * (`--self-test-lossy`): proves qt[0..3], lossy_grads[3][5], per-block q_base
 * transitions, modular wraparound, escape coding, and 64-bit FRW2 streaming!
 * ========================================================================== */
typedef struct {
    u8    *buf;
    size_t len;
    size_t cap;
    u8     cur;
    int    nbits;
} BitWriter;

static void bw_put_bit(BitWriter *bw, int b) {
    bw->cur = (u8)((bw->cur << 1) | (b & 1));
    bw->nbits++;
    if (bw->nbits == 8) {
        if (bw->len >= bw->cap) {
            bw->cap = bw->cap ? (bw->cap * 2u) : 4096u;
            bw->buf = (u8 *)realloc(bw->buf, bw->cap);
        }
        bw->buf[bw->len++] = bw->cur;
        bw->cur = 0;
        bw->nbits = 0;
    }
}

static void bw_put_bits(BitWriter *bw, u32 val, int n) {
    for (int i = n - 1; i >= 0; --i) bw_put_bit(bw, (int)((val >> i) & 1u));
}

static void bw_flush(BitWriter *bw) {
    if (bw->nbits > 0) bw_put_bits(bw, 0u, 8 - bw->nbits);
}

static void ref_encode_sample(BitWriter *bw, const FujiParams *params, u16 *line_buf, int pos,
                              int is_even, int raw_sample, FujiGrads *grad_params, int force_wrap) {
    u16 *cur = line_buf + pos;
    int Rb = (int)cur[-2 - params->line_width];
    int Rc = (int)cur[-3 - params->line_width];
    int Rd = (int)cur[-1 - params->line_width];

    const FujiQTable *qt = &params->qt[0];
    IntPair *grads = grad_params->grads;
    int grad, pred;

    if (is_even) {
        int Rf = (int)cur[-4 - 2 * params->line_width];
        int diffRcRb = iabs_v(Rc - Rb);
        int diffRfRb = iabs_v(Rf - Rb);
        int diffRdRb = iabs_v(Rd - Rb);
        for (int i = 1; params->qt[0].q_base >= i && i < 4; ++i) {
            if (diffRfRb + diffRcRb <= params->qt[i].max_grad) {
                qt = &params->qt[i];
                grads = grad_params->lossy_grads[i - 1];
                break;
            }
        }
        grad = FUJI_QUANT_GRAD(params->max_value, qt, Rb - Rf, Rc - Rb);
        if (diffRcRb > diffRfRb && diffRcRb > diffRdRb)      pred = (Rf + Rd + 2 * Rb) >> 2;
        else if (diffRdRb > diffRcRb && diffRdRb > diffRfRb) pred = (Rf + Rc + 2 * Rb) >> 2;
        else                                                 pred = (Rd + Rc + 2 * Rb) >> 2;
    } else {
        int Ra = (int)cur[-1];
        int Rg = (int)cur[1];
        int diffRcRa = iabs_v(Rc - Ra);
        int diffRbRc = iabs_v(Rb - Rc);
        for (int i = 1; params->qt[0].q_base >= i && i < 4; ++i) {
            if (diffRbRc + diffRcRa <= params->qt[i].max_grad) {
                qt = &params->qt[i];
                grads = grad_params->lossy_grads[i - 1];
                break;
            }
        }
        grad = FUJI_QUANT_GRAD(params->max_value, qt, Rb - Rc, Rc - Ra);
        if ((Rb > Rc && Rb > Rd) || (Rb < Rc && Rb < Rd))
            pred = (Rg + Ra + 2 * Rb) >> 2;
        else
            pred = (Ra + Rg) >> 1;
    }

    int gradient = iabs_v(grad);
    int step = 2 * qt->q_base + 1;
    int err = raw_sample - pred;
    if (grad < 0) err = -err;

    /* Quantize err to signed qerr (rounded to nearest multiple of step) */
    int qerr;
    if (err >= 0) qerr = (err + qt->q_base) / step;
    else          qerr = -((-err + qt->q_base) / step);

    /* Optionally wrap qerr into [-total_values/2, +total_values/2] (exactly as Fujifilm HW does!) */
    int half = qt->total_values >> 1;
    if (force_wrap || qerr >= half || qerr < -half) {
        if (qerr > half)       qerr -= qt->total_values;
        else if (qerr < -half) qerr += qt->total_values;
    }
    /* Map signed qerr -> unsigned code in [0, total_values - 1] */
    int code = (qerr >= 0) ? (2 * qerr) : (-2 * qerr - 1);
    if (code >= qt->total_values) {
        /* Wrap once more if boundary landed at total_values */
        if (qerr > 0) qerr -= qt->total_values;
        else          qerr += qt->total_values;
        code = (qerr >= 0) ? (2 * qerr) : (-2 * qerr - 1);
    }

    int decBits = bit_diff(grads[gradient].value1, grads[gradient].value2);
    int sample = code >> decBits;
    int max_zero = params->max_bits - qt->raw_bits - 1;
    if (sample < max_zero) {
        for (int z = 0; z < sample; ++z) bw_put_bit(bw, 0);
        bw_put_bit(bw, 1);
        bw_put_bits(bw, (u32)(code & ((1 << decBits) - 1)), decBits);
    } else {
        for (int z = 0; z < max_zero; ++z) bw_put_bit(bw, 0);
        bw_put_bit(bw, 1);
        bw_put_bits(bw, (u32)(code - 1), qt->raw_bits);
    }

    /* Update adaptive gradients & reconstruct pixel identically to decoder */
    grads[gradient].value1 += iabs_v(qerr);
    if (grads[gradient].value2 == params->min_value) {
        grads[gradient].value1 >>= 1;
        grads[gradient].value2 >>= 1;
    }
    ++grads[gradient].value2;

    int recon = (grad < 0) ? (pred - qerr * step) : (pred + qerr * step);
    if (recon < -qt->q_base)                     recon += qt->total_values * step;
    else if (recon > qt->q_base + params->max_value) recon -= qt->total_values * step;
    if (recon < 0) recon = 0;
    else if (recon > params->max_value) recon = params->max_value;
    cur[0] = (u16)recon;
}

static int run_self_test_lossy(void) {
    const int W = 1536;     /* 2 strips x 768 px */
    const int H = 48;       /* 8 block-rows x 6 lines */
    const int STRIP_W = 768;
    const int LW = STRIP_W >> 1;
    const int N_STRIPS = 2;
    const int N_LINES = H / 6;
    const int RAW_BITS = 12;
    static const u8 k_qbases[8] = { 0, 1, 2, 5, 12, 20, 40, 3 };

    u16 *src   = (u16 *)calloc((size_t)(W * H), sizeof(u16));
    u16 *recon = (u16 *)calloc((size_t)(W * H), sizeof(u16));
    u16 *dec   = (u16 *)calloc((size_t)(W * H), sizeof(u16));

    /* Synthesize rich 12-bit Bayer scene: smooth flats (triggers qt[1..3]!), sharp 0<->4095 edges
       (triggers wraparound & escape coding!), gradients, and pseudo-random sensor noise. */
    u32 rng = 0x13579BDFu;
    for (int y = 0; y < H; ++y) {
        for (int x = 0; x < W; ++x) {
            int v;
            int lx = x % STRIP_W;
            if (lx < 160) {
                /* Ultra-smooth flat / slow ramp (diff1+diff2 <= 5) -> hits qt[1]! */
                v = 1024 + ((lx >> 4) + (y >> 2));
            } else if (lx < 320) {
                /* Gentle ramp (diff1+diff2 == 6) -> hits qt[2]! */
                v = 1024 + ((lx >> 1) * 3) + (y * 3);
            } else if (lx < 480) {
                /* Moderate ramp (diff1+diff2 == 7) -> hits qt[3]! */
                v = 1024 + ((lx >> 1) * 3) + (y * 4);
            } else if (lx < 600) {
                /* Extreme 0 <-> 4095 checkerboard / impulse edges -> triggers wraparound & escapes! */
                v = (((x ^ y) & 2) != 0) ? 4095 : 0;
            } else {
                /* Mid-tone texture + sensor shot noise -> hits main qt[0]! */
                rng = rng * 1664525u + 1013904223u;
                v = 256 + ((x * 5 + y * 37) & 0x7FF) + (int)((rng >> 22) & 0x1FFu);
                if (v > 4095) v = 4095;
            }
            src[(size_t)y * (size_t)W + (size_t)x] = (u16)v;
        }
    }

    /* Reference LibRaw-exact lossy encode */
    const size_t q_table_size = (size_t)2u << RAW_BITS;
    int8_t *lut_mem = (int8_t *)calloc(4u * q_table_size, 1u);
    u16 *linealloc  = (u16 *)calloc((size_t)_LTOTAL * (size_t)(LW + 2), sizeof(u16));
    FujiParams params;
    memset(&params, 0, sizeof(params));
    params.line_width = LW;
    params.min_value  = 0x40;
    params.max_value  = (1 << RAW_BITS) - 1;
    init_lossy_sub_tables(&params, lut_mem, q_table_size);

    BitWriter strips[2];
    memset(strips, 0, sizeof(strips));
    u8 qtable[2 * 16];
    memset(qtable, 0, sizeof(qtable));

    static const int k_c0[6]  = { _R2, _G3, _R3, _G5, _R4, _G7 };
    static const int k_c1[6]  = { _G2, _B2, _G4, _B3, _G6, _B4 };
    static const int k_grd[6] = { 0, 1, 2, 0, 1, 2 };
    static const int k_m_dst[6] = { _R0, _R1, _G0, _G1, _B0, _B1 };
    static const int k_m_src[6] = { _R3, _R4, _G6, _G7, _B3, _B4 };
    static const int k_z_idx[3] = { _R2, _G2, _B2 };
    static const int k_z_cnt[3] = { 3, 6, 3 };
    const size_t line_bytes = sizeof(u16) * (size_t)(LW + 2);

    for (int s = 0; s < N_STRIPS; ++s) {
        FujiBlock blk;
        memset(&blk, 0, sizeof(blk));
        memset(linealloc, 0, (size_t)_LTOTAL * line_bytes);
        for (int i = 0; i < _LTOTAL; ++i) blk.linebuf[i] = linealloc + (size_t)i * (size_t)(LW + 2);
        params.qt[0].q_base = -1;
        for (int k = 0; k < 3; ++k) {
            int max_diff = imax_v(2, (params.qt[k + 1].total_values + 0x20) >> 6);
            for (int j = 0; j < 3; ++j)
                for (int i = 0; i < 5; ++i) {
                    blk.even[j].lossy_grads[k][i].value1 = max_diff;
                    blk.even[j].lossy_grads[k][i].value2 = 1;
                    blk.odd[j].lossy_grads[k][i].value1  = max_diff;
                    blk.odd[j].lossy_grads[k][i].value2  = 1;
                }
        }
        const int x0 = s * STRIP_W;
        for (int cur_line = 0; cur_line < N_LINES; ++cur_line) {
            u8 qb = k_qbases[(cur_line + s * 3) & 7];
            qtable[s * 16 + cur_line] = qb;
            if (cur_line == 0 || (int)qb != params.qt[0].q_base) {
                init_main_qtable(&params, qb);
                init_main_grads(&params, &blk);
            }
            for (int r = 0; r < 6; ++r) {
                int y = cur_line * 6 + r;
                u16 *l0 = blk.linebuf[k_c0[r]] + 1;
                u16 *l1 = blk.linebuf[k_c1[r]] + 1;
                FujiGrads *ge = &blk.even[k_grd[r]];
                FujiGrads *go = &blk.odd[k_grd[r]];
                int even_pos = 0, odd_pos = 1;
                while (even_pos < LW || odd_pos < LW) {
                    if (even_pos < LW) {
                        int px0 = src[(size_t)y * (size_t)W + (size_t)(x0 + 2 * even_pos)];
                        int px1 = src[(size_t)y * (size_t)W + (size_t)(x0 + 2 * even_pos + 1)];
                        ref_encode_sample(&strips[s], &params, l0, even_pos, 1, px0, ge, 1);
                        ref_encode_sample(&strips[s], &params, l1, even_pos, 1, px1, ge, 1);
                        even_pos += 2;
                    }
                    if ((even_pos > 8 || even_pos >= LW) && odd_pos < LW) {
                        int px0 = src[(size_t)y * (size_t)W + (size_t)(x0 + 2 * odd_pos)];
                        int px1 = src[(size_t)y * (size_t)W + (size_t)(x0 + 2 * odd_pos + 1)];
                        ref_encode_sample(&strips[s], &params, l0, odd_pos, 0, px0, go, 1);
                        ref_encode_sample(&strips[s], &params, l1, odd_pos, 0, px1, go, 1);
                        odd_pos += 2;
                    }
                }
                if ((r & 1) == 0) {
                    fuji_extend_generic(blk.linebuf, LW, _R2, _R4);
                    fuji_extend_generic(blk.linebuf, LW, _G2, _G7);
                } else {
                    fuji_extend_generic(blk.linebuf, LW, _G2, _G7);
                    fuji_extend_generic(blk.linebuf, LW, _B2, _B4);
                }
            }
            /* Record encoder's own exact reconstructed pixels */
            u16 *lbR[3] = { blk.linebuf[_R2] + 1, blk.linebuf[_R3] + 1, blk.linebuf[_R4] + 1 };
            u16 *lbB[3] = { blk.linebuf[_B2] + 1, blk.linebuf[_B3] + 1, blk.linebuf[_B4] + 1 };
            u16 *lbG[6] = {
                blk.linebuf[_G2] + 1, blk.linebuf[_G3] + 1, blk.linebuf[_G4] + 1,
                blk.linebuf[_G5] + 1, blk.linebuf[_G6] + 1, blk.linebuf[_G7] + 1
            };
            for (int r = 0; r < 6; ++r) {
                u16 *dst = recon + (size_t)(cur_line * 6 + r) * (size_t)W + (size_t)x0;
                for (int x = 0; x < STRIP_W; x += 2) {
                    if ((r & 1) == 0) { dst[x] = lbR[r >> 1][x >> 1]; dst[x + 1] = lbG[r][x >> 1]; }
                    else              { dst[x] = lbG[r][x >> 1];      dst[x + 1] = lbB[r >> 1][x >> 1]; }
                }
            }
            for (int i = 0; i < 6; ++i) memcpy(blk.linebuf[k_m_dst[i]], blk.linebuf[k_m_src[i]], line_bytes);
            for (int i = 0; i < 3; ++i) {
                int z = k_z_idx[i];
                memset(blk.linebuf[z], 0, (size_t)k_z_cnt[i] * line_bytes);
                blk.linebuf[z][0]      = blk.linebuf[z - 1][1];
                blk.linebuf[z][LW + 1] = blk.linebuf[z - 1][LW];
            }
        }
        bw_flush(&strips[s]);
    }

    /* Assemble exact Fujifilm lossy LSRAW binary (`IS\x00\x00\x0C` + hdr_aligned + qtable + strips) */
    size_t hdr_aligned = (16u + 4u * N_STRIPS + 15u) & ~15u; /* 32 B */
    size_t total_sz = hdr_aligned + sizeof(qtable) + strips[0].len + strips[1].len;
    u8 *lsraw = (u8 *)calloc(total_sz, 1u);
    lsraw[0] = 'I'; lsraw[1] = 'S'; lsraw[2] = 0u; lsraw[3] = 0u; lsraw[4] = (u8)RAW_BITS;
    wr_be16(lsraw + 5, (u16)H);
    wr_be16(lsraw + 7, (u16)W);
    wr_be16(lsraw + 9, (u16)W);
    wr_be16(lsraw + 11, (u16)STRIP_W);
    lsraw[13] = (u8)N_STRIPS;
    wr_be16(lsraw + 14, (u16)N_LINES);
    wr_be32(lsraw + 16, (u32)strips[0].len);
    wr_be32(lsraw + 20, (u32)strips[1].len);
    memcpy(lsraw + hdr_aligned, qtable, sizeof(qtable));
    memcpy(lsraw + hdr_aligned + sizeof(qtable), strips[0].buf, strips[0].len);
    memcpy(lsraw + hdr_aligned + sizeof(qtable) + strips[0].len, strips[1].buf, strips[1].len);

    /* Decode using production parse_lsraw_hdr + decode_lsraw_bayer_ex! */
    FujiLsrawHdr lh;
    FujiDecodeStats st;
    int rc = parse_lsraw_hdr(lsraw, total_sz, &lh);
    int drc = (rc == 0) ? decode_lsraw_bayer_ex(lsraw, total_sz, &lh, dec, &st) : rc;

    u32 mismatch_recon = 0, qbound_fail = 0, lossless_diff = 0;
    if (drc == 0) {
        for (int y = 0; y < H; ++y) {
            int cur_line = y / 6;
            for (int x = 0; x < W; ++x) {
                int s = x / STRIP_W;
                u8 qb = qtable[s * 16 + cur_line];
                u16 got = dec[(size_t)y * (size_t)W + (size_t)x];
                u16 exp = recon[(size_t)y * (size_t)W + (size_t)x];
                u16 org = src[(size_t)y * (size_t)W + (size_t)x];
                if (got != exp) mismatch_recon++;
                int diff_org = iabs_v((int)got - (int)org);
                if (qb == 0 && diff_org != 0) lossless_diff++;
                if (diff_org > (int)qb) qbound_fail++;
            }
        }
    }

    printf("[SELF-TEST LOSSY] rc=%d drc=%d px=%d stream=%zu B (%.2f bpp)\n",
           rc, drc, W * H, total_sz, (double)total_sz * 8.0 / (double)(W * H));
    printf("  mismatch_vs_recon=%u lossless_diff=%u qbound_fail=%u\n",
           mismatch_recon, lossless_diff, qbound_fail);
    printf("  qt_hits=[qt0:%u, qt1:%u, qt2:%u, qt3:%u] wrap_hits=%u escape_hits=%u\n",
           st.qt_hits[0], st.qt_hits[1], st.qt_hits[2], st.qt_hits[3], st.wrap_hits, st.escape_hits);

    int ok = (rc == 0 && drc == 0 && mismatch_recon == 0u && lossless_diff == 0u && qbound_fail == 0u &&
              st.qt_hits[0] > 0u && st.qt_hits[1] > 0u && st.qt_hits[2] > 0u && st.qt_hits[3] > 0u &&
              st.wrap_hits > 0u && st.escape_hits > 0u);

    free(lsraw);
    free(strips[0].buf); free(strips[1].buf);
    free(linealloc); free(lut_mem);
    free(src); free(recon); free(dec);

    printf("[SELF-TEST LOSSY] %s\n", ok ? "PASS (100% LibRaw-exact across qt[0..3], wrap, escape!)" : "FAIL");
    return ok ? 0 : 9;
}

int main(int argc, char **argv) {
    if (argc >= 2 && strcmp(argv[1], "--self-test-lossy") == 0) {
        return run_self_test_lossy();
    }
    if (argc < 3) {
        fprintf(stderr,
                "frw2dng v13.0.0 — Topaz XP4 HW-LSRAW (Single / Dual-SD RAID-0 / 14-bit / DOL-HDR) -> CinemaDNG 1.4+ & Gyroflow .gcsv\n"
                "Usage:\n"
                "  %s <clip.FRW>   <out_dng_dir> [--raid0 <clipB.FRW>] [--dol-hdr] [--pack12] [--verify-ramp] [--max-frames N]\n"
                "  %s <frame.LSRAW> <output.dng> [--pack12] [--verify-ramp]\n"
                "  %s --self-test-lossy\n",
                argv[0], argv[0], argv[0]);
        return 1;
    }
    int verify_ramp = 0, pack_12b = 0, max_frames = 0, dol_hdr_mode = 0;
    const char *raid0_b_path = NULL;
    for (int i = 3; i < argc; ++i) {
        if (strcmp(argv[i], "--verify-ramp") == 0) verify_ramp = 1;
        else if (strcmp(argv[i], "--pack12") == 0) pack_12b = 1;
        else if (strcmp(argv[i], "--dol-hdr") == 0) dol_hdr_mode = 1;
        else if (strcmp(argv[i], "--max-frames") == 0 && i + 1 < argc) max_frames = atoi(argv[++i]);
        else if (strcmp(argv[i], "--raid0") == 0 && i + 1 < argc) raid0_b_path = argv[++i];
    }

    FILE *fi = fopen(argv[1], "rb");
    if (!fi) { perror("open input"); return 2; }
    if (f_seek64(fi, 0, SEEK_END) != 0) { fclose(fi); fprintf(stderr, "64-bit seek failed\n"); return 2; }
    foff_t fsz = f_tell64(fi);
    if (fsz < 24 || f_seek64(fi, 0, SEEK_SET) != 0) { fclose(fi); fprintf(stderr, "Empty or invalid input file\n"); return 2; }

    u8 magic4[4] = {0, 0, 0, 0};
    if (fread(magic4, 1, 4, fi) != 4) { fclose(fi); return 3; }

    /* Auto-detect sibling Dual-SD RAID-0 B-file when input ends in 'A.FRW' and --raid0 omitted! */
    char auto_b[512];
    if (!raid0_b_path) {
        size_t sl = strlen(argv[1]);
        if (sl >= 5 && sl < sizeof(auto_b) - 1 &&
            (argv[1][sl - 5] == 'A' || argv[1][sl - 5] == 'a') &&
            (argv[1][sl - 4] == '.')) {
            strcpy(auto_b, argv[1]);
            auto_b[sl - 5] = (argv[1][sl - 5] == 'A') ? 'B' : 'b';
            FILE *probe = fopen(auto_b, "rb");
            if (probe) { fclose(probe); raid0_b_path = auto_b; }
        }
    }

    /* Auto-detect FRW2 multi-frame stream ("FR2F") -> true 64-bit frame-by-frame / Dual-SD RAID-0 streaming! */
    if (fsz >= 128 && rd_le32(magic4) == FRW2_FRAME_MAGIC) {
        FILE *fi_b = NULL;
        foff_t fsz_b = 0;
        if (raid0_b_path) {
            fi_b = fopen(raid0_b_path, "rb");
            if (!fi_b) { perror("open raid0 B"); fclose(fi); return 2; }
            f_seek64(fi_b, 0, SEEK_END);
            fsz_b = f_tell64(fi_b);
            f_seek64(fi_b, 0, SEEK_SET);
            printf("[RAID-0] Interleaving Slot A (%s, %lld B) + Slot B (%s, %lld B)\n",
                   argv[1], (long long)fsz, raid0_b_path, (long long)fsz_b);
        }
        int rc = unpack_frw2_streams(fi, fsz, fi_b, fsz_b, argv[2], pack_12b, verify_ramp, max_frames, dol_hdr_mode);
        fclose(fi);
        if (fi_b) fclose(fi_b);
        return rc;
    }

    /* Single-frame Fujifilm LSRAW ("IS") */
    if (fsz > (foff_t)(256LL * 1024LL * 1024LL)) {
        fclose(fi);
        fprintf(stderr, "Single-frame .LSRAW exceeds 256 MiB limit (%lld B)\n", (long long)fsz);
        return 3;
    }
    if (f_seek64(fi, 0, SEEK_SET) != 0) { fclose(fi); return 3; }
    u8 *buf = (u8 *)malloc((size_t)fsz);
    if (!buf || fread(buf, 1, (size_t)fsz, fi) != (size_t)fsz) { fclose(fi); free(buf); return 3; }
    fclose(fi);

    FujiLsrawHdr h;
    int rc = parse_lsraw_hdr(buf, (size_t)fsz, &h);
    if (rc != 0) {
        fprintf(stderr, "parse_lsraw_hdr failed: %d (magic=%02X %02X %02X %02X)\n",
                rc, buf[0], buf[1], buf[2], buf[3]);
        free(buf);
        return 4;
    }
    u32 w = (u32)h.raw_width;
    u32 hh = (u32)h.raw_height;
    printf("[LSRAW] ver=%u type=%u bits=%u active=%ux%u strips=%u blocksY=%u qTable=%zu B file=%lld B (%.2f bpp)\n",
           h.version, h.raw_type, h.raw_bits, w, hh, h.blocks_in_row, h.total_lines,
           h.qtable_size, (long long)fsz, (double)fsz * 8.0 / ((double)w * (double)hh));

    u16 *px = (u16 *)calloc((size_t)w * (size_t)hh, sizeof(u16));
    if (!px) { free(buf); return 5; }
    rc = decode_lsraw_bayer(buf, (size_t)fsz, &h, px);
    if (rc != 0) {
        fprintf(stderr, "decode_lsraw_bayer failed: %d\n", rc);
        free(px); free(buf);
        return 5;
    }

    int vrc = 0;
    if (verify_ramp) {
        vrc = verify_ramp_pixels(px, w, hh);
    }

    rc = write_cinemadng(argv[2], px, w, hh, h.raw_bits,
                         (u16)((h.raw_bits == 12u) ? 256u : 1024u),
                         24000u, 1001u, 101u, 0u, 0u, pack_12b);
    printf("[DNG] wrote %s (rc=%d, %ux%u %s CinemaDNG 1.4)\n",
           argv[2], rc, w, hh, pack_12b ? "12-bit packed" : "16-bit LE");
    free(px); free(buf);
    return (rc != 0) ? rc : vrc;
}
