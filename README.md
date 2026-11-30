# ALTTPR Follower Injector

Reskin the **Zelda follower** in *The Legend of Zelda: A Link to the Past* with any
community **ZSPR** sprite, the same sprites you put on Link in the randomizer.

Drop in a sprite and a ROM, hit **Create patched ROM**, and the Zelda you escort from
the castle to the sanctuary looks like your character. Walking, standing, in her cell
and at the sanctuary.

![The app](docs/ui.png)

## Quick start

1. Download **`ALTTPRFollowerInjector.exe`** (Windows, nothing to install).
2. Grab a `.zspr` sprite from **[alttp.mymm1.com/sprites](http://alttp.mymm1.com/sprites/)**.
3. Run the app, drop the sprite and your `.sfc` ROM on it, and click **Create patched ROM**.

> Windows may show a SmartScreen "unknown publisher" prompt the first time (the EXE
> is unsigned). Choose **More info > Run anyway**. The first launch takes a second or
> two while the one-file EXE unpacks. The window uses Microsoft Edge WebView2, which
> Windows 10 and 11 already have.

## Features

- **Any ZSPR sprite.** Name and author come from the file.
- **Live preview.** Your sprite walks back and forth as Zelda, with all four
  directions and the pose she has in her cell and at the sanctuary.
- **Every follower state covered.** The walking follower (with its two-frame side
  walk), Zelda in her cell and Zelda at the sanctuary all get the new art and colors.
- **Her colors only load while she's around.** See below.
- **Honest palette picker.** For each sprite palette it shows who else uses it during
  the escape and in the rest of the game, read from the ROM you loaded, so rando ROMs
  with shuffled enemies are covered.
- **Mail color** (green, blue, red) picks which of the sprite's palettes Zelda wears.
- **Your ROM stays as it is.** It always writes a new file. Works on vanilla JP 1.0 and
  ALTTPR seeds.

## Palettes

The follower draws with one of the four shared sprite palettes. All four are used by
other sprites somewhere in the game (palette 3, the old default, is also the uncle,
the priest standing next to Zelda in the sanctuary, and the thief in Blind's hideout).
Writing your sprite's colors into the palette data would recolor all of them for the
whole game.

So the injector leaves the palette data alone and adds two small hooks to the ROM.
They load your sprite's colors into palette 2 only when Zelda is in her cell, while
she follows you, and when she's standing in the sanctuary. As soon as the game
reloads palettes somewhere else (leaving the castle or the sanctuary), everything is
back to normal.

Palette 2 is the default because nothing that stands in the escape rooms uses it.
During the escape it's only shared with pickups (blue rupees, arrow and bomb refills).
You can pick another palette in the app and it tells you who you'd share it with.

If a ROM already has its own patch in those spots, the app falls back to writing the
colors into the light world palette and says so.

Checked in BizHawk on JP 1.0 and an ALTTPR seed: screenshots in [docs/verify](docs/verify).

## How it works

This started as a "just swap the graphics" idea and turned into a small
reverse-engineering project:

- A from-scratch implementation of ALTTP's **LC_LZ2** graphics compression
  (decompress and recompress, round-tripped against every sprite sheet).
- The follower's **draw routine** was decoded from the disassembly to map the exact
  tile layout, including the side walk alternating between two body frames (miss one
  and the legs drop every other step).
- The **sprite palette loader** was mapped to see which palettes are loaded for the
  whole game, and the hooks sit at the end of it and in Zelda's spawn code.
- The cell and sanctuary Zelda turned out to be a *separate sprite* that borrows the
  follower's graphics, so it's brought along by repointing one palette byte.

## Credits

- Built on the community Link sprite manifest from
  [SpriteSomething](https://github.com/spannerisms/SpriteSomething).
- Follower and sprite behavior decoded against
  [spannerisms/jpdasm](https://github.com/spannerisms/jpdasm) (ALTTP JP 1.0 disassembly)
  and the [zelda3](https://github.com/snesrev/zelda3) C reimplementation.
- ZSPR sprites and the sprite database are community resources.

## Disclaimer

Built for **A Link to the Past Randomizer** ROMs (JP 1.0 base). **No ROM is included**.
Bring your own legally obtained copy. Not affiliated with or endorsed by Nintendo.

## License

MIT, see [LICENSE](LICENSE).
