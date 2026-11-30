"""ALTTPR Follower Injector: desktop window (pywebview).

The HTML/CSS front end lives in ui/; this file is the bridge. JS calls the Api
methods through window.pywebview.api.*, each returns plain JSON. Files dropped
anywhere on the window arrive through pywebview's DOM drop event, which carries
the real paths, and are handed to the page with app.dropped(...).

Run from source:  python src/app.py
"""
import json
import os
import subprocess
import sys
import threading
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import webview  # noqa: E402
from webview.dom import DOMEventHandler  # noqa: E402

import escort_hook  # noqa: E402
import palette_usage  # noqa: E402
import zspr_to_zelda as zz  # noqa: E402

APP_TITLE = "ALTTPR Follower Injector"
SPRITES_URL = "http://alttp.mymm1.com/sprites/"
MAILS = ("green", "blue", "red")


def ui_path():
    base = sys._MEIPASS if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "ui", "index.html")


def start_dir():
    desk = os.path.join(os.path.expanduser("~"), "Desktop")
    return desk if os.path.isdir(desk) else os.path.expanduser("~")


def default_out(rom_path, zspr_path):
    if not rom_path:
        return ""
    d, base = os.path.split(rom_path)
    stem, ext = os.path.splitext(base)
    tag = os.path.splitext(os.path.basename(zspr_path))[0] if zspr_path else "zelda"
    return os.path.normpath(os.path.join(d, f"{stem}_{tag}{ext or '.sfc'}"))


def rom_kind(rom):
    title = bytes(rom[0x7FC0:0x7FD5]).decode("ascii", "replace")
    if title.startswith("VT "):
        return "ALTTPR seed"
    if title.startswith("DR"):
        return "Door rando seed"
    if "ZELDA" in title.upper():
        return "JP 1.0"
    return "Modified ALTTP ROM"


class Api:
    def __init__(self):
        self.window = None
        self.lastdir = start_dir()

    # ---- loading -------------------------------------------------------------
    def load_sprite(self, path):
        try:
            info = zz.zspr_info(path)
            mails = {m: zz.sprite_preview(path, m) for m in MAILS}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "error": _friendly(e, "That sprite didn't load.")}
        self.lastdir = os.path.dirname(path)
        return {"ok": True, "path": path, "file": os.path.basename(path),
                "name": info["name"], "author": info["author"], "mails": mails}

    def load_rom(self, path):
        try:
            _, rom = zz.read_rom(path)
            report = palette_usage.palette_report(rom)
            ok, why = escort_hook.can_hook(rom)
            frames = zz.vanilla_preview(rom)
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "error": _friendly(e, "That ROM didn't load.")}
        self.lastdir = os.path.dirname(path)
        pals = {}
        for p, d in report["pals"].items():
            pals[str(p)] = {"escape": [{"name": n, "how": h} for n, h in d["escape"]],
                            "placed": d["placed"], "pickups": d["pickups"],
                            "elsewhere": d["elsewhere"]}
        return {"ok": True, "path": path, "file": os.path.basename(path),
                "kind": rom_kind(rom), "size_mb": round(len(rom) / 1048576, 1),
                "hook": ok, "hook_reason": why, "rooms_read": report["ok"],
                "pals": pals, "best": palette_usage.least_shared(report),
                "vanilla": frames}

    def default_out(self, rom, sprite):
        return default_out(rom, sprite)

    def check_fit(self, rom_path, sprite_path, mail):
        try:
            _, rom = zz.read_rom(rom_path)
            return {"ok": True, "error": zz.check_fit(rom, sprite_path, mail)}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "error": _friendly(e, "Couldn't check that sprite against this ROM.")}

    # ---- dialogs -------------------------------------------------------------
    def browse(self, kind):
        types = {"sprite": ("ZSPR sprite (*.zspr)", "All files (*.*)"),
                 "rom": ("SNES ROM (*.sfc;*.smc)", "All files (*.*)")}[kind]
        res = self.window.create_file_dialog(webview.FileDialog.OPEN, directory=self.lastdir,
                                             file_types=types)
        if not res:
            return None
        path = os.path.normpath(res[0])
        return self.load_sprite(path) if kind == "sprite" else self.load_rom(path)

    def browse_out(self, current):
        d, name = os.path.split(current) if current else (self.lastdir, "patched.sfc")
        res = self.window.create_file_dialog(webview.FileDialog.SAVE, directory=d or self.lastdir,
                                             save_filename=name,
                                             file_types=("SNES ROM (*.sfc)", "All files (*.*)"))
        if not res:
            return None
        path = res if isinstance(res, str) else res[0]
        if not os.path.splitext(path)[1]:
            path += ".sfc"
        return os.path.normpath(path)

    # ---- the job -------------------------------------------------------------
    def create(self, opts):
        log = []
        try:
            out = os.path.normpath(opts["out"])
            if os.path.abspath(out) == os.path.abspath(opts["rom"]):
                raise ValueError("The output would overwrite your original ROM. Pick another name.")
            res = zz.convert(opts["rom"], opts["sprite"], out, mail=opts["mail"],
                             follower_pal=int(opts["pal"]), log=log.append,
                             palette_mode="escort")
            return {"ok": True, "out": res["out_rom"], "file": os.path.basename(res["out_rom"]),
                    "mode": res["palette_mode"], "log": log}
        except Exception as e:  # noqa: BLE001
            log.append(traceback.format_exc())
            return {"ok": False, "error": _friendly(e, "Something went wrong writing the ROM."),
                    "log": log}

    def reveal(self, path):
        if os.path.exists(path):
            subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])

    def open_sprites_site(self):
        import webbrowser
        webbrowser.open(SPRITES_URL)

    # ---- drag and drop -------------------------------------------------------
    def on_drop(self, event):
        files = event.get("dataTransfer", {}).get("files", [])
        out = {}
        for f in files:
            path = f.get("pywebviewFullPath")
            if not path:
                continue
            path = os.path.normpath(path)
            ext = os.path.splitext(path)[1].lower()
            if ext == ".zspr":
                out["sprite"] = self.load_sprite(path)
            elif ext in (".sfc", ".smc"):
                out["rom"] = self.load_rom(path)
            else:
                out["error"] = f"{os.path.basename(path)} isn't a .zspr or .sfc file."
        if not files or not out:
            out["error"] = out.get("error") or "Drop a .zspr sprite or a .sfc ROM."
        self.window.evaluate_js(f"window.app && window.app.dropped({json.dumps(out)})")


def _friendly(e, fallback):
    msg = str(e).strip()
    if isinstance(e, (ValueError, escort_hook.HookError)) and msg:
        return msg
    if isinstance(e, FileNotFoundError):
        return "That file isn't there anymore."
    if isinstance(e, PermissionError):
        return "Windows won't let the app write there. Pick another folder."
    return fallback


def _bind(window, api):
    doc = window.dom.document
    doc.events.dragover += DOMEventHandler(lambda e: None, prevent_default=True, stop_propagation=True)
    doc.events.drop += DOMEventHandler(api.on_drop, prevent_default=True, stop_propagation=True)


def main():
    api = Api()
    window = webview.create_window(APP_TITLE, ui_path(), js_api=api, width=980, height=740,
                                   min_size=(860, 660), background_color="#f3f5f3")
    api.window = window
    window.events.loaded += lambda: threading.Thread(target=_bind, args=(window, api)).start()
    webview.start(debug="--debug" in sys.argv)


if __name__ == "__main__":
    main()
