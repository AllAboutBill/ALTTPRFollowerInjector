"""Screenshot the UI in its states with real data, outside pywebview.

    .venv\\Scripts\\python tools\\ui_shot.py fixture <sprite.zspr> <rom.sfc>   (needs pywebview)
    python tools\\ui_shot.py shoot [outdir]                                 (needs playwright)

`fixture` runs the app's own Api.load_sprite / load_rom and saves the JSON the
page would receive. `shoot` loads src/ui/index.html in Chromium with a stand-in
window.pywebview.api that returns that JSON, and captures each state.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURE = os.path.join(ROOT, "out", "ui_fixture.json")


def fixture(sprite, rom):
    sys.path.insert(0, os.path.join(ROOT, "src"))
    import app
    a = app.Api()
    data = {"sprite": a.load_sprite(sprite), "rom": a.load_rom(rom)}
    data["out"] = app.default_out(rom, sprite)
    data["bad"] = a.load_rom(sprite)
    os.makedirs(os.path.dirname(FIXTURE), exist_ok=True)
    json.dump(data, open(FIXTURE, "w"))
    print("fixture ->", FIXTURE)


MOCK = """
window.__fx = %s;
window.pywebview = { api: {
  default_out: async () => window.__fx.out,
  check_fit: async () => ({ok: true, error: window.__fitErr || null}),
  create: async (o) => window.__nextCreate || ({ok: true, out: window.__fx.out,
      file: window.__fx.out.split(/[\\\\/]/).pop(), mode: 'escort',
      log: ['Link ' + o.mail + ' mail -> 7 colors used', 'wrote ' + window.__fx.out]}),
  browse: async () => null, browse_out: async () => null, reveal: async () => null,
  open_sprites_site: async () => null,
}};
"""


def shoot(outdir):
    from playwright.sync_api import sync_playwright
    fx = json.load(open(FIXTURE))
    url = "file:///" + os.path.join(ROOT, "src", "ui", "index.html").replace("\\", "/")
    os.makedirs(outdir, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 964, "height": 701}, device_scale_factor=1.5)
        pg.add_init_script(MOCK % json.dumps(fx))
        pg.goto(url)
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(outdir, "ui-empty.png"))
        pg.evaluate("app.dropped({rom: window.__fx.rom})")
        pg.wait_for_timeout(500)
        pg.screenshot(path=os.path.join(outdir, "ui-rom-only.png"))
        pg.evaluate("app.dropped({sprite: window.__fx.sprite})")
        pg.wait_for_timeout(900)
        pg.screenshot(path=os.path.join(outdir, "ui-ready.png"))
        pg.click(".mail[data-mail=blue]")
        pg.click(".pal >> nth=2")
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(outdir, "ui-pal3-blue.png"))
        pg.click(".mail[data-mail=green]")
        pg.click(".pal >> nth=1")
        pg.click("#create")
        pg.wait_for_timeout(500)
        pg.click(".details summary")
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(outdir, "ui-done.png"))
        pg.evaluate("window.__nextCreate = {ok:false, error:\"This sprite's art doesn't fit in Zelda's slot (700 bytes, room for 621). Try a sprite with simpler art.\", log:['Traceback ...']}")
        pg.click("#create")
        pg.wait_for_timeout(500)
        pg.screenshot(path=os.path.join(outdir, "ui-error.png"))
        pg.evaluate("window.__fitErr = \"This sprite's art doesn't fit in Zelda's slot (700 bytes, room for 621). Try a sprite with simpler art.\"")
        pg.click(".mail[data-mail=red]")
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(outdir, "ui-fit-error.png"))
        pg.evaluate("window.__fitErr = null")
        pg.click(".mail[data-mail=green]")
        pg.wait_for_timeout(300)
        pg.evaluate("app.dropped({rom: window.__fx.bad})")
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(outdir, "ui-bad-rom.png"))
        # narrow window
        pg.set_viewport_size({"width": 844, "height": 621})
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(outdir, "ui-min-size.png"))
        b.close()
    print("shots ->", outdir)


if __name__ == "__main__":
    if sys.argv[1] == "fixture":
        fixture(sys.argv[2], sys.argv[3])
    else:
        shoot(sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "out", "ui"))
