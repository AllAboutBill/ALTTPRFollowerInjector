"""Who else uses each sprite palette, read from the ROM itself.

ALTTP gives every sprite type a default OBJ palette in SpriteData_OAMProp
($0D:B359, one byte per sprite id, palette = (byte >> 1) & 7). Palettes 1-4 are
loaded globally, so a follower on palette N shares its colors 1-7 with every
sprite whose default is N. All four are shared; this module just counts who
is affected, so the picker can say it plainly.

Reading the tables from the loaded ROM (not hard-coded) means randomizer ROMs
with shuffled enemies or prize packs are covered too.

"During the escape" = the Hyrule Castle / sewer / sanctuary rooms Zelda is in,
plus whatever those rooms' enemies and pots can drop.
"""

OAMPROP_OFF = 0x6B359      # SpriteData_OAMProp / kSpriteInit_Flags3, 243 bytes
FLAGS5_OFF = 0x6B632       # kSpriteInit_Flags5; low nibble = prize pack (1-based)
PRIZE_ITEMS_OFF = None     # resolved by search (kPrizeItems, 56 bytes)
ROOM_SPRITE_PTRS = 0x4D62E  # $09:D62E, 2 bytes per room, bank $09
ROOM_SECRET_PTRS = 0xDB69   # $01:DB69, pot / bush secrets per room, bank $01
NUM_SPRITES = 243

# Rooms Zelda is in, or that you walk through with her, in the standard escape:
# the castle, the cell (0x80), the sewers, the uncle's passage (0x55) and the
# sanctuary (0x12).
ESCAPE_ROOMS = (0x01, 0x02, 0x11, 0x12, 0x21, 0x22, 0x32, 0x41, 0x42, 0x50, 0x51,
                0x52, 0x55, 0x60, 0x61, 0x62, 0x70, 0x71, 0x72, 0x80, 0x81, 0x82)
_PRIZE_MASKS = (1, 1, 1, 0, 1, 1, 1)   # pack 4 always drops, the rest half the time

# Vanilla prize table (used to find it in the ROM; the rando may change values).
_PRIZE_ITEMS_VANILLA = bytes([
    0xd8, 0xd8, 0xd8, 0xd8, 0xd9, 0xd8, 0xd8, 0xd9, 0xda, 0xd9, 0xda, 0xdb, 0xda, 0xd9, 0xda, 0xda,
    0xe0, 0xdf, 0xdf, 0xda, 0xe0, 0xdf, 0xd8, 0xdf, 0xdc, 0xdc, 0xdc, 0xdd, 0xdc, 0xdc, 0xde, 0xdc,
    0xe1, 0xd8, 0xe1, 0xe2, 0xe1, 0xd8, 0xe1, 0xe2, 0xdf, 0xd9, 0xd8, 0xe1, 0xdf, 0xdc, 0xd9, 0xd8,
    0xd8, 0xe3, 0xe0, 0xdb, 0xde, 0xd8, 0xdb, 0xe2])

# Pot / bush secret id (1-based) -> sprite id it spawns (zelda3 kSpriteDropToNameIdx).
_SECRET_TO_SPRITE = [0xd9, 0x3e, 0x79, 0xd9, 0xdc, 0xd8, 0xda, 0xe4, 0xe1, 0xdc, 0xd8,
                     0xdf, 0xe0, 0x0b, 0x42, 0xd3, 0x41, 0xd4, 0xd9, 0xe3, 0xd8]

# Plain names for the sprite ids. Ids left out are internal helpers.
NAMES = {
    0x00: "Crow", 0x01: "Vulture", 0x03: "Big cannon", 0x04: "Pull switch",
    0x05: "Switch", 0x06: "Trap switch", 0x07: "Moving floor", 0x08: "Octorok",
    0x09: "Moldorm (boss)", 0x0A: "4-way Octorok", 0x0B: "Cucco", 0x0C: "Octorok rock",
    0x0D: "Buzzblob", 0x0E: "Snapdragon", 0x0F: "Octoballoon", 0x11: "Hinox",
    0x12: "Moblin", 0x13: "Mini Helmasaur", 0x14: "Gargoyle grate", 0x15: "Anti-fairy",
    0x16: "Sahasrahla", 0x17: "Bush hoarder", 0x18: "Mini Moldorm", 0x19: "Poe",
    0x1A: "Smithy", 0x1B: "Arrow in wall", 0x1C: "Statue", 0x1D: "Weathervane",
    0x1E: "Crystal switch", 0x1F: "Sick kid", 0x20: "Bomb slug", 0x21: "Push switch",
    0x22: "Ropa", 0x23: "Red Bari", 0x24: "Blue Bari", 0x25: "Talking tree",
    0x26: "Hardhat beetle", 0x27: "Deadrock", 0x28: "Dark world hint guy",
    0x29: "Thief (Blind's hideout)", 0x2A: "Sweeping lady", 0x2B: "Hobo",
    0x2C: "Lumberjacks", 0x2D: "Telepathic tile", 0x2E: "Flute boy",
    0x2F: "Race game lady", 0x30: "Person", 0x31: "Fortune teller",
    0x32: "Angry brothers", 0x33: "Pull-for-rupees", 0x34: "Young snitch",
    0x35: "Innkeeper", 0x36: "Witch", 0x37: "Waterfall", 0x38: "Eye statue",
    0x39: "Locksmith", 0x3A: "Magic bat", 0x3B: "Bonk item", 0x3C: "Kid in Kakariko",
    0x3D: "Old snitch", 0x3E: "Hoarder", 0x3F: "Tutorial guard", 0x40: "Lightning gate",
    0x41: "Blue soldier", 0x42: "Green soldier", 0x43: "Red spear soldier",
    0x44: "Blue sword soldier", 0x45: "Green spear soldier", 0x46: "Blue archer",
    0x47: "Green bush archer", 0x48: "Red javelin soldier", 0x49: "Red bush soldier",
    0x4A: "Bomb soldier", 0x4B: "Green knife soldier", 0x4C: "Geldman", 0x4D: "Toppo",
    0x4E: "Popo", 0x4F: "Popo", 0x50: "Cannonball", 0x51: "Armos", 0x52: "King Zora",
    0x53: "Armos knight", 0x54: "Lanmolas", 0x55: "Zora (fireball)", 0x56: "Zora",
    0x57: "Desert statue", 0x58: "Crab", 0x59: "Lost woods bird", 0x5A: "Lost woods squirrel",
    0x5B: "Spark", 0x5C: "Spark", 0x5D: "Roller", 0x5E: "Roller", 0x5F: "Roller",
    0x60: "Roller", 0x61: "Beamos", 0x62: "Master Sword", 0x63: "Devalant",
    0x64: "Devalant", 0x65: "Archery game guy", 0x66: "Wall cannon", 0x67: "Wall cannon",
    0x68: "Wall cannon", 0x69: "Wall cannon", 0x6A: "Ball and chain trooper",
    0x6B: "Cannon soldier", 0x6C: "Mirror portal", 0x6D: "Rat", 0x6E: "Rope", 0x6F: "Keese",
    0x70: "Helmasaur fireball", 0x71: "Leever", 0x72: "Fairy pond", 0x73: "Uncle / priest",
    0x74: "Running man", 0x75: "Bottle vendor", 0x76: "Zelda", 0x77: "Anti-fairy",
    0x78: "Old woman", 0x79: "Bee", 0x7A: "Agahnim", 0x7B: "Agahnim's ball",
    0x7C: "Green Stalfos", 0x7D: "Big spike trap", 0x7E: "Firebar", 0x7F: "Firebar",
    0x80: "Fire snake", 0x81: "Hover", 0x82: "Anti-fairy circle", 0x83: "Green Eyegore",
    0x84: "Red Eyegore", 0x85: "Yellow Stalfos", 0x86: "Kodongo", 0x87: "Fire keese",
    0x88: "Mothula", 0x89: "Mothula's beam", 0x8A: "Spike trap", 0x8B: "Gibdo",
    0x8C: "Arrghus", 0x8D: "Arrghus puff", 0x8E: "Terrorpin", 0x8F: "Slime",
    0x90: "Wallmaster", 0x91: "Stalfos knight", 0x92: "Helmasaur King", 0x93: "Bumper",
    0x94: "Pirogusu", 0x95: "Laser eye", 0x96: "Laser eye", 0x97: "Laser eye",
    0x98: "Laser eye", 0x99: "Pengator", 0x9A: "Water splash", 0x9B: "Wizzrobe",
    0x9C: "Zoro", 0x9D: "Babasu", 0x9E: "Haunted grove ostrich", 0x9F: "Haunted grove rabbit",
    0xA0: "Haunted grove bird", 0xA1: "Freezor", 0xA2: "Kholdstare", 0xA3: "Kholdstare shell",
    0xA4: "Falling ice", 0xA5: "Blue Zazak", 0xA6: "Red Zazak", 0xA7: "Stalfos",
    0xA8: "Green Zirro", 0xA9: "Blue Zirro", 0xAA: "Pikit", 0xAB: "Crystal maiden",
    0xAC: "Apple", 0xAD: "Old man", 0xAE: "Pipe", 0xAF: "Pipe", 0xB0: "Pipe", 0xB1: "Pipe",
    0xB2: "Good bee", 0xB3: "Pedestal plaque", 0xB4: "Purple chest", 0xB5: "Bomb shop guy",
    0xB6: "Kiki", 0xB7: "Blind (maiden form)", 0xB8: "Dialogue tester",
    0xB9: "Bully and friend", 0xBA: "Whirlpool", 0xBB: "Shopkeeper", 0xBC: "Drunk in the inn",
    0xBD: "Vitreous", 0xBE: "Vitreous eye", 0xBF: "Lightning", 0xC0: "Catfish",
    0xC1: "Agahnim cutscene", 0xC2: "Boulder", 0xC3: "Gibo", 0xC4: "Thief",
    0xC5: "Medusa", 0xC6: "4-way shooter", 0xC7: "Pokey", 0xC8: "Big fairy",
    0xC9: "Tektite", 0xCA: "Chain chomp", 0xCB: "Trinexx", 0xCC: "Trinexx",
    0xCD: "Trinexx", 0xCE: "Blind", 0xCF: "Swamola", 0xD0: "Lynel", 0xD1: "Yellow hunter",
    0xD2: "Flopping fish", 0xD3: "Stal", 0xD4: "Landmine", 0xD5: "Digging game guy",
    0xD6: "Ganon", 0xD7: "Ganon", 0xD8: "Heart", 0xD9: "Green rupee", 0xDA: "Blue rupee",
    0xDB: "Red rupee", 0xDC: "Bomb refill", 0xDD: "4 bombs", 0xDE: "8 bombs",
    0xDF: "Small magic", 0xE0: "Big magic", 0xE1: "5 arrows", 0xE2: "10 arrows",
    0xE3: "Fairy", 0xE4: "Small key", 0xE5: "Big key", 0xE6: "Shield pickup",
    0xE7: "Mushroom", 0xE8: "Fake Master Sword", 0xE9: "Magic shopkeeper",
    0xEA: "Heart container", 0xEB: "Heart piece", 0xEC: "Thrown pot or bush",
    0xED: "Somaria platform", 0xEE: "Castle mantle", 0xEF: "Somaria platform",
    0xF0: "Somaria platform", 0xF1: "Somaria platform", 0xF2: "Medallion tablet",
}
# Ids that are internal helpers, not something you see. Left out of the lists.
_HIDDEN = {0x02, 0x10, 0x1D, 0x2D, 0x37, 0x3B, 0x57, 0x72, 0x89, 0xB8, 0xD7, 0xED,
           0xEF, 0xF0, 0xF1}


# Vanilla JP 1.0 escape-room contents, used when a ROM has moved the room tables.
_VANILLA_ROOMS = {
    0x01: (),
    0x02: (0x6D, 0x6D, 0x6D, 0x6D, 0x6D, 0x06, 0x04, 0x6D, 0x6D),
    0x11: (0x6D, 0x6D, 0x6F, 0x6F, 0x6D, 0x6D, 0x6D, 0x6D),
    0x12: (0x73, 0x76),
    0x21: (0x6D, 0xE4, 0x6F, 0x6F, 0x6D, 0x6D, 0x6D, 0x6F, 0x6F, 0x6D, 0x6D, 0x6D),
    0x22: (0x6D, 0x6D, 0x6D, 0x6D, 0x6D, 0x6D, 0x6D),
    0x32: (0x6F, 0x6E, 0x6F, 0x6E, 0x6E),
    0x41: (0x6D, 0x6D, 0x6D, 0x6D),
    0x42: (0x6E, 0x6E, 0x6E, 0x6E, 0x6E, 0x6E),
    0x50: (0x42, 0x4B, 0x4B),
    0x51: (0xEE, 0x41, 0x41),
    0x52: (0x42, 0x4B, 0x4B),
    0x55: (0x73, 0x4B, 0x4B),
    0x60: (0x41,),
    0x61: (0x42, 0x4B, 0x4B),
    0x62: (0x41, 0x42, 0x42),
    0x70: (),
    0x71: (0x42, 0x41, 0xE4),
    0x72: (0x41, 0xE4, 0x41),
    0x80: (0x76, 0x42, 0x6A, 0xE4),
    0x81: (0x42, 0x42),
    0x82: (0x41, 0x41, 0x41),
}
_VANILLA_POTS = {
    0x22: (0xD9, 0xD8, 0xD9, 0xDC, 0xD9),
    0x42: (0xE1, 0xDF, 0xD8, 0xD8, 0xE4),
    0x51: (0xD8, 0xD8),
    0x52: (0xD8, 0xDF, 0xE4, 0xD8),
    0x55: (0xDF, 0xDF, 0xDF, 0xDF, 0xD8, 0xD8, 0xDF, 0xDF, 0xDA, 0xDA, 0xE4),
    0x61: (0xD8,),
    0x62: (0xD8, 0xE4),
    0x72: (0xE1, 0xD9, 0xDA, 0xD8, 0xE1, 0xDF, 0xD8, 0xD9, 0xDA),
    0x81: (0xD8,),
    0x82: (0xE1, 0xD9, 0xDA, 0xE1),
}


def _strip_header(rom):
    return rom[512:] if len(rom) % 0x8000 == 512 else rom


def default_palettes(rom):
    """{sprite id: OBJ palette 0-7} from the ROM's OAMProp table."""
    t = rom[OAMPROP_OFF:OAMPROP_OFF + NUM_SPRITES]
    return {i: (t[i] >> 1) & 7 for i in range(NUM_SPRITES)}


def _prize_items(rom):
    i = rom.find(_PRIZE_ITEMS_VANILLA[:16])
    return rom[i:i + 56] if i >= 0 else _PRIZE_ITEMS_VANILLA  # shuffled: assume vanilla


def _room_sprites(rom, room):
    """Sprite ids placed in a dungeon room, or None if the table looks moved."""
    p = rom[ROOM_SPRITE_PTRS + room * 2] | rom[ROOM_SPRITE_PTRS + room * 2 + 1] << 8
    if p < 0x8000:
        return None
    ea = 0x48000 + (p - 0x8000) + 1     # bank $09; skip the sort byte
    ids = []
    for _ in range(40):
        if ea + 3 > len(rom):
            return None
        y, x, t = rom[ea], rom[ea + 1], rom[ea + 2]
        if y == 0xFF:
            return ids
        ea += 3
        if t == 0xE4 and y in (0xFE, 0xFD):
            ids.append(0xE4)            # key carried by the previous sprite
        elif x >= 0xE0:
            continue                    # overlord, not a drawn sprite
        elif t < NUM_SPRITES:
            ids.append(t)
    return None                         # no terminator: not a vanilla layout


def _room_secrets(rom, room):
    p = rom[ROOM_SECRET_PTRS + room * 2] | rom[ROOM_SECRET_PTRS + room * 2 + 1] << 8
    if p < 0x8000:
        return []
    ea = 0x8000 + (p - 0x8000)          # bank $01
    out = []
    for _ in range(64):
        if ea + 3 > len(rom) or (rom[ea] == 0xFF and rom[ea + 1] == 0xFF):
            break
        s = rom[ea + 2]
        if 1 <= s <= len(_SECRET_TO_SPRITE):
            out.append(_SECRET_TO_SPRITE[s - 1])
        ea += 3
    return out


def escape_sprites(rom):
    """What you can see during the escape. Returns (seen, weight, ok):
    seen = {sprite id: 'room' | 'drop' | 'pot'}, weight = {sprite id: expected
    count over one full escape} and ok=False if this ROM moved the room tables
    (door rando does), in which case the vanilla room lists are used instead."""
    rom = _strip_header(rom)
    flags5 = rom[FLAGS5_OFF:FLAGS5_OFF + NUM_SPRITES]
    prizes = _prize_items(rom)
    rooms = {r: _room_sprites(rom, r) for r in ESCAPE_ROOMS}
    ok = all(v is not None for v in rooms.values())
    if not ok:
        rooms = {r: list(v) for r, v in _VANILLA_ROOMS.items()}
    seen, weight = {}, {}

    def add(i, how, w):
        if how == "room" or i not in seen:
            seen[i] = how if seen.get(i) != "room" else "room"
        weight[i] = weight.get(i, 0.0) + w

    for room in ESCAPE_ROOMS:
        for i in rooms[room]:
            add(i, "room", 1.0)
            pack = flags5[i] & 0x0F if i < NUM_SPRITES else 0
            if pack and prizes:
                chance = 0.5 if _PRIZE_MASKS[pack - 1] else 1.0
                for item in prizes[(pack - 1) * 8:(pack - 1) * 8 + 8]:
                    add(item, "drop", chance / 8)
        for i in (_room_secrets(rom, room) if ok else _VANILLA_POTS.get(room, ())):
            add(i, "pot", 1.0)
    return seen, weight, ok


def palette_report(rom):
    """For OBJ palettes 1-4: who shares colors 1-7 with a follower placed there.

    Returns {"ok": bool, "pals": {p: {"escape": [(name, how)], "placed": int,
    "pickups": float, "elsewhere": [name]}}}. "placed" counts characters and
    enemies standing in the escape rooms, "pickups" the expected number of drops
    and pot items over one escape. Zelda herself is left out."""
    rom = _strip_header(rom)
    pal_of = default_palettes(rom)
    esc, weight, ok = escape_sprites(rom)
    out = {}
    for p in (1, 2, 3, 4):
        escape, elsewhere = {}, set()
        placed = pickups = 0.0
        for i in range(NUM_SPRITES):
            if pal_of[i] != p or i in _HIDDEN or i == 0x76 or i not in NAMES:
                continue
            name = NAMES[i]
            if i in esc:
                if escape.get(name) != "room":
                    escape[name] = esc[i]
                if esc[i] == "room" and i != 0xE4:
                    placed += weight[i]
                else:
                    pickups += weight[i]
            else:
                elsewhere.add(name)
        elsewhere -= set(escape)
        out[p] = {"escape": sorted(escape.items()), "placed": int(placed),
                  "pickups": round(pickups, 1), "elsewhere": sorted(elsewhere)}
    return {"ok": ok, "pals": out}


def least_shared(report):
    """Palette that changes the least during the escape. Anything standing in
    the rooms (an NPC or enemy you look at) counts before pickups, then fewer
    expected pickups, then fewer sharers game-wide."""
    def key(p):
        d = report["pals"][p]
        return (d["placed"], d["pickups"], len(d["elsewhere"]), p)
    return min((1, 2, 3, 4), key=key)


if __name__ == "__main__":
    import sys
    rom = open(sys.argv[1], "rb").read()
    rep = palette_report(rom)
    print("room tables read:", rep["ok"])
    for p, d in rep["pals"].items():
        print(f"pal {p}: placed {d['placed']} pickups {d['pickups']} escape {d['escape']}")
        print(f"       elsewhere ({len(d['elsewhere'])}): {', '.join(d['elsewhere'])}")
    print("least shared:", least_shared(rep))
