"""Run escort.lua in BizHawk against a patched ROM and print the result.

    python tools/verify/run_verify.py <patched.sfc> <tag>

Screenshots and <tag>-result.txt land in docs/verify/. Needs BizHawk at
F:\\ZeldaAssets\\tools\\bizhawk (see F:\\ZeldaAssets\\README.md).
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))
import escort_hook  # noqa: E402

EMUHAWK = r"F:\ZeldaAssets\tools\bizhawk\EmuHawk.exe"
OUTDIR = os.path.join(ROOT, "docs", "verify").replace("\\", "/") + "/"


def main():
    rom_path, tag = sys.argv[1], sys.argv[2]
    rom = open(rom_path, "rb").read()
    start = escort_hook.find_existing(rom)
    if start is None:
        sys.exit("no escort hook in that ROM")
    pal = rom[start + 5]
    colors = [rom[start + 6 + i * 2] | rom[start + 7 + i * 2] << 8 for i in range(7)]
    voff = 0xDD218 + (pal - 1) * 30
    vanilla = [rom[voff + i * 2] | rom[voff + i * 2 + 1] << 8 for i in range(7)]
    cfg = os.path.join(HERE, "escort-config.lua")
    with open(cfg, "w") as f:
        f.write(f'TAG = "{tag}"\nPAL = {pal}\nOUTDIR = "{OUTDIR}"\n')
        f.write("COLORS = {" + ", ".join(f"0x{c:04X}" for c in colors) + "}\n")
        f.write("VANILLA = {" + ", ".join(f"0x{c:04X}" for c in vanilla) + "}\n")
    os.makedirs(OUTDIR, exist_ok=True)
    subprocess.run([EMUHAWK, "--lua=" + os.path.join(HERE, "escort.lua"),
                    os.path.abspath(rom_path)], cwd=os.path.dirname(EMUHAWK),
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
    print(open(OUTDIR + tag + "-result.txt").read())


if __name__ == "__main__":
    main()
