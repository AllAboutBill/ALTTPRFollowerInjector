"""Escort-only follower palette: two small 65816 hooks.

OBJ palettes 1-4 are loaded for the whole game by Palette_Load_SpriteMain
($1B:EC9E), so writing the follower's colors into the palette data would change
every sprite that shares that row, everywhere. Instead the ROM's palette data
stays vanilla and the follower's 7 colors are written into the palette buffer
only while Zelda is around:

Hook 1, end of Palette_Load_SpriteMain ($1B:ECBF). Runs on every area/dungeon
palette load. Applies the colors when Zelda is following ($7EF3CC == 1), or when
the sanctuary (room 0x12) loads while she's standing in it (rescued: $7EF3C6
bit 2, and no Master Sword yet: $7EF359 < 2). Otherwise the row stays vanilla.
The original JSR to Palette_LoadMultiple ($1B:EF4B) is reached through a
PEA/JML trampoline so no bank $1B space is needed.

Hook 2, SpritePrep_Zelda ($05:EBF2, the JSL to LoadFollowerGraphics). Runs when
the standing Zelda sprite (0x76) spawns. Covers her cell, which you reach
without a palette reload. Applies when she will stay: in the sanctuary after
the rescue, anywhere else before it. Writes both palette buffers and asks NMI
to upload CGRAM.

The next palette load after she's gone (leaving the castle or the sanctuary)
puts the vanilla colors back on their own.

Both hook sites are identical in vanilla JP 1.0 and ALTTPR (VT and door rando)
apart from the FastROM bank bit, which is read from the ROM and kept.
"""

SIG = b"FLWR"
VERSION = 1

HOOK1_SITE = 0xDECBF          # $1B:ECBF  JSR $EF4B ; SEP #$30 ; RTL
HOOK1_ORIG = bytes([0x20, 0x4B, 0xEF, 0xE2, 0x30, 0x6B])
HOOK1_BANK_BYTE = 0xDECAE     # bank byte of LDA $1BEC73,X inside the routine (1B or 9B)
HOOK2_SITE = 0x2EBF2          # $05:EBF2  JSL LoadFollowerGraphics ($00:D463)
HOOK2_ORIG = bytes([0x22, 0x63, 0xD4])   # + bank byte 00 or 80

# Free space that is 0xFF-filled in vanilla JP 1.0 and every ALTTPR ROM checked
# (VT 31.x seeds, door rando 1.5.6, holiday seeds, practice hack). The end of
# each gap is used so a rando that grows into the gap from the front is missed.
FREE_REGIONS = [(0xDB270, 0xDB800), (0xE7D8E, 0xE8000), (0x7F4F0, 0x7F780)]
BLOCK_SIZE = 0xC0


class HookError(Exception):
    pass


def file_to_snes(off, fast):
    bank = off >> 15
    return ((bank | (0x80 if fast else 0)) << 16) | 0x8000 | (off & 0x7FFF)


def snes_to_file(addr):
    return ((addr & 0x7F0000) >> 1) | (addr & 0x7FFF)


def _asm(items, base_pc):
    """Tiny two-pass assembler. items: ints (bytes), ('label', n),
    ('rel8', n), ('abs16', n) or ('abs16m1', n) (address minus one, for PEA)."""
    labels, pc = {}, base_pc
    for it in items:
        if isinstance(it, int):
            pc += 1
        elif it[0] == "label":
            labels[it[1]] = pc
        elif it[0] == "rel8":
            pc += 1
        else:
            pc += 2
    out, pc = bytearray(), base_pc
    for it in items:
        if isinstance(it, int):
            out.append(it); pc += 1
        elif it[0] == "label":
            continue
        elif it[0] == "rel8":
            d = labels[it[1]] - (pc + 1)
            if not -128 <= d <= 127:
                raise HookError(f"branch to {it[1]} out of range")
            out.append(d & 0xFF); pc += 1
        else:
            v = labels[it[1]] & 0xFFFF
            if it[0] == "abs16m1":
                v = (v - 1) & 0xFFFF
            out += bytes([v & 0xFF, v >> 8]); pc += 2
    return bytes(out), labels


def _lda_long(addr):
    return [0xAF, addr & 0xFF, (addr >> 8) & 0xFF, addr >> 16]


def build_block(pal, colors555, base_pc, bank_1b, bank_00):
    """Assemble the data + both hook bodies for a block at SNES address base_pc."""
    if pal not in (1, 2, 3, 4):
        raise HookError("palette must be 1-4")
    rowoff = (8 + pal) * 32 + 2              # byte offset of color 1 in the buffers
    aux, main = 0x7EC300 + rowoff, 0x7EC500 + rowoff
    data = list(SIG) + [VERSION, pal]
    for w in colors555:
        data += [w & 0xFF, (w >> 8) & 0xFF]
    assert len(colors555) == 7
    items = [("label", "colors_m6")] + data[:6] + [("label", "colors")] + data[6:]

    # ---- hook 1: after Palette_Load_SpriteMain's copy ----
    items += [("label", "h1"),
              0x4B,                                   # PHK
              0xF4, ("abs16m1", "h1_ret"),            # PEA h1_ret-1
              0xF4, 0xC2, 0xEC,                       # PEA $ECC2 -> RTS lands on RTL @ $ECC3
              0x5C, 0x4B, 0xEF, bank_1b,              # JML Palette_LoadMultiple
              ("label", "h1_ret"),
              0xE2, 0x30]                             # SEP #$30
    items += _lda_long(0x7EF3CC) + [0xC9, 0x01, 0xF0, ("rel8", "h1_apply")]
    items += _lda_long(0x7E001B) + [0xF0, ("rel8", "h1_done")]
    items += _lda_long(0x7EF359) + [0xC9, 0x02, 0xB0, ("rel8", "h1_done")]
    items += _lda_long(0x7EF3C6) + [0x29, 0x04, 0xF0, ("rel8", "h1_done")]
    items += _lda_long(0x7E00A1) + [0xD0, ("rel8", "h1_done")]
    items += _lda_long(0x7E00A0) + [0xC9, 0x12, 0xD0, ("rel8", "h1_done")]
    items += [("label", "h1_apply"),
              0xC2, 0x30,                             # REP #$30
              0x8B, 0x4B, 0xAB]                       # PHB PHK PLB
    items += _lda_long(0x7E0AA8)                      # aux or main (0 / $200)
    items += [0x18, 0x69, (rowoff + 12) & 0xFF, (rowoff + 12) >> 8,   # CLC ADC
              0xAA,                                   # TAX
              0xA0, 0x0C, 0x00,                       # LDY #$000C
              ("label", "h1_loop"),
              0xB9, ("abs16", "colors"),              # LDA colors,Y
              0x9F, 0x00, 0xC3, 0x7E,                 # STA $7EC300,X
              0xCA, 0xCA, 0x88, 0x88,                 # DEX DEX DEY DEY
              0x10, ("rel8", "h1_loop"),
              0xAB,                                   # PLB
              ("label", "h1_done"),
              0xE2, 0x30, 0x6B]                       # SEP #$30 ; RTL

    # ---- hook 2: SpritePrep_Zelda, after LoadFollowerGraphics ----
    items += [("label", "h2"),
              0x22, 0x63, 0xD4, bank_00,              # JSL LoadFollowerGraphics
              0x08, 0xE2, 0x30]                       # PHP ; SEP #$30
    items += _lda_long(0x7EF3C6) + [0x29, 0x04, 0xF0, ("rel8", "h2_notresc")]
    items += _lda_long(0x7E00A1) + [0xD0, ("rel8", "h2_out")]
    items += _lda_long(0x7E00A0) + [0xC9, 0x12, 0xD0, ("rel8", "h2_out"),
                                    0x80, ("rel8", "h2_apply")]
    items += [("label", "h2_notresc")]
    items += _lda_long(0x7E00A0) + [0xC9, 0x12, 0xF0, ("rel8", "h2_out")]
    items += [("label", "h2_apply"),
              0xC2, 0x30, 0x8B, 0x4B, 0xAB,           # REP #$30 ; PHB PHK PLB
              0xA2, 0x0C, 0x00,                       # LDX #$000C
              ("label", "h2_loop"),
              0xBD, ("abs16", "colors"),              # LDA colors,X
              0x9F, aux & 0xFF, (aux >> 8) & 0xFF, 0x7E,
              0x9F, main & 0xFF, (main >> 8) & 0xFF, 0x7E,
              0xCA, 0xCA, 0x10, ("rel8", "h2_loop"),
              0xAB, 0xE2, 0x30,                       # PLB ; SEP #$30
              0xA9, 0x01, 0x8F, 0x15, 0x00, 0x7E,     # flag_update_cgram_in_nmi = 1
              ("label", "h2_out"),
              0x28, 0x6B]                             # PLP ; RTL
    code, labels = _asm(items, base_pc)
    if len(code) > BLOCK_SIZE:
        raise HookError(f"hook block is {len(code)} bytes, room for {BLOCK_SIZE}")
    return code, labels


def _is_fast(rom):
    return rom[HOOK1_BANK_BYTE] & 0x80 != 0


def find_existing(rom):
    """File offset of a block written by an earlier run, or None."""
    if rom[HOOK1_SITE] != 0x22:
        return None
    off = snes_to_file(rom[HOOK1_SITE + 1] | rom[HOOK1_SITE + 2] << 8 | rom[HOOK1_SITE + 3] << 16)
    # hook 1 starts right after the signature + colors
    start = off - (6 + 14)
    if 0 <= start < len(rom) and rom[start:start + 4] == SIG:
        return start
    return None


def can_hook(rom):
    """(ok, reason). ok means both hook sites look vanilla (or already ours)
    and there's free space."""
    if find_existing(rom) is not None:
        return True, "already hooked by this tool; updating it"
    if bytes(rom[HOOK1_SITE:HOOK1_SITE + 6]) != HOOK1_ORIG:
        return False, "this ROM changes the sprite palette loader"
    if bytes(rom[HOOK2_SITE:HOOK2_SITE + 3]) != HOOK2_ORIG or rom[HOOK2_SITE + 3] not in (0x00, 0x80):
        return False, "this ROM changes Zelda's spawn code"
    if _free_block(rom) is None:
        return False, "no free space found"
    return True, "ok"


def _free_block(rom):
    for lo, hi in FREE_REGIONS:
        start = hi - BLOCK_SIZE
        if hi <= len(rom) and start >= lo and all(b == 0xFF for b in rom[start:hi]):
            return start
    return None


def install(rom, pal, colors555):
    """Write the hook block and both hook jumps. Returns a dict describing
    what was written. Raises HookError if the ROM can't take it."""
    ok, why = can_hook(rom)
    if not ok:
        raise HookError(why)
    fast = _is_fast(rom)
    start = find_existing(rom)
    if start is None:
        start = _free_block(rom)
    bank_00 = 0x80 if fast else 0x00         # matches the original JSL's bank byte
    bank_1b = 0x9B if fast else 0x1B
    base = file_to_snes(start, fast)
    code, labels = build_block(pal, colors555, base, bank_1b, bank_00)
    rom[start:start + BLOCK_SIZE] = code + b"\xFF" * (BLOCK_SIZE - len(code))
    h1, h2 = labels["h1"], labels["h2"]
    rom[HOOK1_SITE:HOOK1_SITE + 6] = bytes([0x22, h1 & 0xFF, (h1 >> 8) & 0xFF, h1 >> 16, 0x6B, 0x6B])
    rom[HOOK2_SITE:HOOK2_SITE + 4] = bytes([0x22, h2 & 0xFF, (h2 >> 8) & 0xFF, h2 >> 16])
    return {"file": start, "snes": base, "size": len(code), "fast": fast}
