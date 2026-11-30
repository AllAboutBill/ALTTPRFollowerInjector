"""Core checks: converter, escort hook, palette report, codec, copy.

    .venv\\Scripts\\python -m unittest discover -s tests -v

ROM / sprite tests skip when the files aren't on this machine. The in-game
check is separate (tools/verify/run_verify.py, needs BizHawk).
"""
import os
import re
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import escort_hook  # noqa: E402
import lc_lz2  # noqa: E402
import palette_usage  # noqa: E402
import sheets  # noqa: E402
import zspr_to_zelda as zz  # noqa: E402

JP = r"F:\ZeldaAssets\roms\zelda3_jp.sfc"
VT = r"F:\AlttprHelper\Seeds\0yAOb3W7MV\0yAOb3W7MV.sfc"
DR = r"F:\AlttprHelper\Seeds\0CiX4O1cy\0CiX4O1cy.sfc"
SPRITES = [r"F:\AlttprHelper\sprites\max.zspr", r"F:\StreamStudio\overlays\assets\zspr\adol.zspr",
           r"F:\AlttprHelper\sprites\pickle-party.zspr"]
SPRITE = SPRITES[0]


def have(*paths):
    return all(os.path.exists(p) for p in paths)


@unittest.skipUnless(have(JP), "JP ROM not found")
class Codec(unittest.TestCase):
    def test_lc_lz2_round_trip_every_sprite_sheet(self):
        rom = open(JP, "rb").read()
        n = 0
        for i in range(sheets.NUM_RAW_SPRITE_SHEETS, sheets.NUM_SPRITE_SHEETS):
            data, _ = sheets.read_sheet(rom, i, "sprite")
            back, _ = lc_lz2.decompress(lc_lz2.compress(data), 0)
            self.assertEqual(back, data, f"sheet {i:#x}")
            n += 1
        self.assertEqual(n, 96)


@unittest.skipUnless(have(JP, SPRITE), "JP ROM or sample sprite not found")
class ConvertJP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.out = os.path.join(cls.tmp, "jp_max.sfc")
        cls.res = zz.convert(JP, SPRITE, cls.out, mail="green", log=lambda *_: None)
        cls.src = open(JP, "rb").read()
        cls.rom = open(cls.out, "rb").read()

    def test_escort_mode_and_size(self):
        self.assertEqual(self.res["palette_mode"], "escort")
        self.assertEqual(len(self.rom), len(self.src))

    def test_original_untouched(self):
        self.assertEqual(open(JP, "rb").read(), self.src)

    def test_palette_data_stays_vanilla(self):
        self.assertEqual(self.rom[0xDD218:0xDD308], self.src[0xDD218:0xDD308])

    def test_follower_and_sprite76_on_pal2(self):
        self.assertEqual(self.rom[zz.FOLLOWER_PAL_FILE_OFF], 2)
        self.assertEqual((self.rom[zz.SPRITE76_OAMPROP_OFF] >> 1) & 7, 2)

    def test_hook_bytes(self):
        start = escort_hook.find_existing(self.rom)
        self.assertIsNotNone(start)
        self.assertEqual(self.rom[start:start + 4], b"FLWR")
        self.assertEqual(self.rom[start + 5], 2)
        self.assertEqual(self.rom[escort_hook.HOOK1_SITE], 0x22)
        self.assertEqual(self.rom[escort_hook.HOOK1_SITE + 3], 0x1B)   # SlowROM bank
        self.assertEqual(self.rom[escort_hook.HOOK1_SITE + 4:escort_hook.HOOK1_SITE + 6], b"\x6b\x6b")
        self.assertEqual(self.rom[escort_hook.HOOK2_SITE], 0x22)
        # colors in the block are the sprite's 7 colors
        want = [zz.to555(c) for c in self.res["pal4"][:7]]
        got = [self.rom[start + 6 + i * 2] | self.rom[start + 7 + i * 2] << 8 for i in range(7)]
        self.assertEqual(got, want)

    def test_only_expected_bytes_changed(self):
        sheets_ = [sheets.resolve_sheet(self.src, i, "sprite")["file"] for i in (0x64, 0x65)]
        start = escort_hook.find_existing(self.rom)
        allowed = [(s, s + 1300) for s in sheets_] + [
            (start, start + escort_hook.BLOCK_SIZE),
            (escort_hook.HOOK1_SITE, escort_hook.HOOK1_SITE + 6),
            (escort_hook.HOOK2_SITE, escort_hook.HOOK2_SITE + 4),
            (zz.FOLLOWER_PAL_FILE_OFF, zz.FOLLOWER_PAL_FILE_OFF + 1),
            (zz.SPRITE76_OAMPROP_OFF, zz.SPRITE76_OAMPROP_OFF + 1)]
        diff = [i for i in range(len(self.src)) if self.src[i] != self.rom[i]]
        stray = [hex(i) for i in diff if not any(a <= i < b for a, b in allowed)]
        self.assertEqual(stray, [])

    def test_sheet_decodes_to_the_new_art(self):
        sheet, pal_bytes = zz.load_zspr(SPRITE)
        import json
        anim = json.load(open(zz.animations_json_path()))
        cells = zz.build_cells(sheet, anim)
        idx_map, _ = zz.quantize_palette(cells, zz.mail_palette(pal_bytes, "green"))
        _, high = zz.cells_to_sheets(cells, idx_map)
        got, _ = sheets.read_sheet(self.rom, 0x64, "sprite")
        self.assertEqual(got, high)

    def test_repatch_reuses_block(self):
        out2 = os.path.join(self.tmp, "again.sfc")
        zz.convert(self.out, SPRITE, out2, mail="red", follower_pal=1, log=lambda *_: None)
        rom2 = open(out2, "rb").read()
        self.assertEqual(escort_hook.find_existing(rom2), escort_hook.find_existing(self.rom))
        self.assertEqual(rom2[escort_hook.find_existing(rom2) + 5], 1)

    def test_refuses_to_overwrite_input(self):
        with self.assertRaises(ValueError):
            zz.convert(self.out, SPRITE, self.out, log=lambda *_: None)


@unittest.skipUnless(have(VT, SPRITE), "rando seed or sample sprite not found")
class ConvertRando(unittest.TestCase):
    def test_fastrom_banks_and_escort(self):
        out = os.path.join(tempfile.mkdtemp(), "vt.sfc")
        res = zz.convert(VT, SPRITE, out, log=lambda *_: None)
        rom = open(out, "rb").read()
        self.assertEqual(res["palette_mode"], "escort")
        self.assertEqual(rom[escort_hook.HOOK1_SITE + 3], 0x9B)
        start = escort_hook.find_existing(rom)
        self.assertEqual(rom[start + 30], 0x9B)  # JML $9B:EF4B bank byte inside hook 1


@unittest.skipUnless(have(JP, SPRITE), "JP ROM or sample sprite not found")
class StaticFallback(unittest.TestCase):
    def test_light_world_only(self):
        tmp = tempfile.mkdtemp()
        rom = bytearray(open(JP, "rb").read())
        rom[escort_hook.HOOK1_SITE] = 0xEA   # pretend another patch owns the loader
        src = os.path.join(tmp, "hooked.sfc")
        open(src, "wb").write(rom)
        out = os.path.join(tmp, "static.sfc")
        res = zz.convert(src, SPRITE, out, follower_pal=2, log=lambda *_: None)
        new = open(out, "rb").read()
        self.assertEqual(res["palette_mode"], "static")
        lw = zz.sprite_pal_offset(2, 0)
        dw = zz.sprite_pal_offset(2, 1)
        self.assertNotEqual(new[lw:lw + 14], rom[lw:lw + 14])
        self.assertEqual(new[dw:dw + 14], rom[dw:dw + 14])


@unittest.skipUnless(have(JP), "JP ROM not found")
class Palettes(unittest.TestCase):
    def test_report_jp(self):
        rep = palette_usage.palette_report(open(JP, "rb").read())
        self.assertTrue(rep["ok"])
        self.assertEqual(palette_usage.least_shared(rep), 2)
        esc3 = dict(rep["pals"][3]["escape"])
        self.assertEqual(esc3.get("Uncle / priest"), "room")
        self.assertIn("Thief (Blind's hideout)", rep["pals"][3]["elsewhere"])
        self.assertEqual(rep["pals"][2]["placed"], 0)
        for p in (1, 2, 3, 4):   # every palette is shared by someone
            d = rep["pals"][p]
            self.assertTrue(d["escape"] or d["elsewhere"])

    @unittest.skipUnless(have(DR), "door rando seed not found")
    def test_moved_room_tables_fall_back(self):
        rep = palette_usage.palette_report(open(DR, "rb").read())
        self.assertFalse(rep["ok"])
        self.assertEqual(dict(rep["pals"][3]["escape"]).get("Uncle / priest"), "room")


@unittest.skipUnless(have(*SPRITES), "sample sprites not found")
class Sprites(unittest.TestCase):
    def test_zspr_info(self):
        self.assertEqual(zz.zspr_info(SPRITES[1]), {"name": "Adol", "author": "Yuushia"})
        self.assertEqual(zz.zspr_info(SPRITES[2])["name"], "Pickle Party")

    def test_preview_frames(self):
        p = zz.sprite_preview(SPRITE, "blue")
        self.assertEqual(set(p["frames"]), {"up", "down", "left", "right", "left_b", "right_b", "stand"})
        self.assertEqual(len(p["colors"]), 7)


class Copy(unittest.TestCase):
    def test_no_free_or_unused_palette_claims(self):
        files = [os.path.join(ROOT, "README.md")]
        for d in ("src", os.path.join("src", "ui")):
            for f in os.listdir(os.path.join(ROOT, d)):
                if f.endswith((".py", ".html", ".js", ".css")):
                    files.append(os.path.join(ROOT, d, f))
        bad = []
        for f in files:
            for n, line in enumerate(open(f, encoding="utf-8"), 1):
                if re.search(r"\b(free|unused)\b", line, re.I) and not re.search(r"free space|free_block|FREE_REGIONS|free regions", line, re.I):
                    bad.append(f"{os.path.basename(f)}:{n}: {line.strip()}")
        self.assertEqual(bad, [])

    def test_ui_has_no_em_dashes(self):
        for f in ("index.html", "app.js"):
            self.assertNotIn("\u2014", open(os.path.join(ROOT, "src", "ui", f), encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(have(JP, SPRITE), "JP ROM or sample sprite not found")
class AppBridge(unittest.TestCase):
    def test_drop_routes_files_and_check_fit(self):
        try:
            import app
        except ImportError:
            self.skipTest("pywebview not installed")
        import json as _json

        class FakeWindow:
            js = []
            def evaluate_js(self, code):
                self.js.append(code)

        api = app.Api()
        api.window = FakeWindow()
        api.on_drop({"dataTransfer": {"files": [
            {"name": "max.zspr", "pywebviewFullPath": SPRITE},
            {"name": "zelda3_jp.sfc", "pywebviewFullPath": JP}]}})
        payload = _json.loads(api.window.js[-1].split("dropped(", 1)[1].rsplit(")", 1)[0])
        self.assertTrue(payload["sprite"]["ok"])
        self.assertTrue(payload["rom"]["ok"])
        self.assertEqual(payload["rom"]["kind"], "JP 1.0")
        self.assertEqual(payload["rom"]["best"], 2)
        self.assertTrue(payload["rom"]["hook"])
        api.on_drop({"dataTransfer": {"files": [{"name": "notes.txt", "pywebviewFullPath": __file__}]}})
        self.assertIn("isn't a .zspr or .sfc", api.window.js[-1])
        self.assertIsNone(api.check_fit(JP, SPRITE, "green")["error"])
        self.assertEqual(app.default_out(JP, SPRITE), os.path.normpath(r"F:\ZeldaAssets\roms\zelda3_jp_max.sfc"))
