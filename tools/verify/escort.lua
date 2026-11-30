-- In-game check of the escort-only follower palette.
--
-- Run:  EmuHawk.exe --lua=F:\ALTTPRFollowerInjector\tools\verify\escort.lua <patched rom>
-- Reads its settings from escort-config.lua (written by run_verify.py):
--   TAG (shot prefix), PAL (1-4), COLORS (7 BGR555 words), VANILLA (7 words),
--   OUTDIR.
--
-- Boots a new file, then for each stage sets the save flags the game checks and
-- warps by entrance id (write $7E010E, MODE $06, held for 8 frames; recipe from
-- F:\ZeldaAssets\emu). Each stage logs palette row (8+PAL) colors 1-7 from both
-- buffers ($7EC300 aux, $7EC500 main) and takes a screenshot.
pcall(function() client.SetSoundOn(false) end)
pcall(function() sound.SetSoundOn(false) end)
dofile("F:/ALTTPRFollowerInjector/tools/verify/escort-config.lua")

local lines = {}
local function say(s) lines[#lines + 1] = tostring(s) end
local function flush()
  local f = io.open(OUTDIR .. TAG .. "-result.txt", "w")
  f:write(table.concat(lines, "\n"), "\n"); f:close()
end
local function r8(a) return memory.read_u8(a, "WRAM") end
local function w8(a, v) memory.write_u8(a, v, "WRAM") end
local function idle(n) for _ = 1, n do emu.frameadvance() end end
local function pulse(b, h, g)
  for _ = 1, h do joypad.set({ [b] = true }, 1); emu.frameadvance() end
  idle(g)
end
local function hold(b, n, apulse)
  for i = 1, n do
    local t = { [b] = true }
    if apulse and i % 12 < 3 then t.A = true end
    joypad.set(t, 1); emu.frameadvance()
  end
end

local ROWOFF = (8 + PAL) * 32 + 2
local function row(base)
  local t = {}
  for i = 0, 6 do t[#t + 1] = memory.read_u16_le(base + ROWOFF + i * 2, "WRAM") end
  return t
end
local function same(a, b) for i = 1, 7 do if a[i] ~= b[i] then return false end end return true end
local function hex(t) local s = {} for i = 1, #t do s[#s + 1] = string.format("%04X", t[i]) end return table.concat(s, " ") end
local function verdict(t)
  if same(t, COLORS) then return "SPRITE" elseif same(t, VANILLA) then return "VANILLA" else return "OTHER" end
end

local function zelda_slot()
  for k = 0, 15 do
    if r8(0x0DD0 + k) ~= 0 and r8(0x0E20 + k) == 0x76 then return k end
  end
  return nil
end

local function state(label)
  local aux, main = row(0xC300), row(0xC500)
  say(string.format("[%s] room %03X mode %02X indoors %d follower %02X flags %02X prog %02X sword %02X zelda_sprite %s",
    label, memory.read_u16_le(0xA0, "WRAM"), r8(0x10), r8(0x1B), r8(0xF3CC), r8(0xF3C6), r8(0xF3C5),
    r8(0xF359), tostring(zelda_slot())))
  say(string.format("    pal %d aux  %s -> %s", PAL, hex(aux), verdict(aux)))
  say(string.format("    pal %d main %s -> %s", PAL, hex(main), verdict(main)))
  return verdict(main)
end

local function shot(name) client.screenshot(OUTDIR .. TAG .. "-" .. name .. ".png") end

local function warp(e)
  -- the loader uploads VRAM assuming force blank (the door fade sets it)
  w8(0x0013, 0x80); idle(2)
  for _ = 1, 8 do
    w8(0x0013, 0x80)
    memory.write_u16_le(0x010E, e, "WRAM")
    w8(0x0010, 0x06); w8(0x0011, 0x00)
    emu.frameadvance()
  end
  for _ = 1, 600 do
    idle(1)
    if r8(0x10) == 0x07 and r8(0x11) == 0x00 then break end
  end
  idle(40)
end

-- ---- boot to a live game ------------------------------------------------
pcall(function() emu.limitframerate(false) end)
idle(180)
local g = 0
while r8(0x10) < 0x06 and g < 80 do pulse("Start", 4, 26); pulse("A", 4, 26); g = g + 1 end
g = 0
local settled = false
while g < 400 and not settled do
  if r8(0x10) == 0x07 then
    settled = true
    for _ = 1, 60 do idle(1); if r8(0x10) ~= 0x07 then settled = false; break end end
  else
    pulse("A", 3, 9)
  end
  g = g + 1
end
say("booted: " .. tostring(settled))
state("link's house")

-- walk out of the house so every warp starts from the overworld (warping
-- dungeon to dungeon keeps the old tileset; see F:\ZeldaAssets\README.md)
for _ = 1, 120 do                      -- wake up (fresh press needed)
  if r8(0x5D) == 0x00 and r8(0x10) == 0x07 then break end
  pulse("A", 3, 9)
end
idle(30)
for _ = 1, 80 do                       -- line up with the door
  local x = memory.read_u16_le(0x22, "WRAM")
  if x < 2420 then hold("Right", 2) elseif x > 2428 then hold("Left", 2) else break end
end
for _ = 1, 60 do
  hold("Down", 10)
  if r8(0x10) == 0x09 then break end
end
for _ = 1, 400 do idle(1); if r8(0x10) == 0x09 and r8(0x11) == 0x00 then break end end
idle(60)
state("outside")
shot("0-outside")
local OUTSIDE = "F:/ALTTPRFollowerInjector/tools/verify/" .. TAG .. "-outside.state"
savestate.save(OUTSIDE)
local function outside() savestate.load(OUTSIDE); idle(2) end

-- escape in progress: uncle's gear, Zelda not rescued, no Master Sword
w8(0xF359, 0x01); w8(0xF35A, 0x01); w8(0xF3C5, 0x01)
w8(0xF3C6, r8(0xF3C6) & 0xFB); w8(0xF3CC, 0x00)

-- 1. the cell (entrance 0x73 lands in room 0x80): hook 2
outside()
w8(0xF359, 0x01); w8(0xF35A, 0x01); w8(0xF3C5, 0x01)
w8(0xF3C6, r8(0xF3C6) & 0xFB); w8(0xF3CC, 0x00)
warp(0x73)
idle(30)
hold("Left", 28)
idle(20)
say("1 cell: " .. state("cell"))
shot("1-cell")

-- 2. following: follower 1, enter the castle; hook 1 on the palette load
outside()
w8(0xF359, 0x01); w8(0xF35A, 0x01); w8(0xF3C5, 0x01)
w8(0xF3C6, r8(0xF3C6) & 0xFB); w8(0xF3CC, 0x01)
warp(0x04)
state("castle, following (standing)")
shot("2-following-stand")
hold("Left", 34)
say("2 following: " .. state("castle, following (walking left)"))
shot("2-following-walk-left")
hold("Down", 26)
shot("2-following-walk-down")
hold("Up", 30)
shot("2-following-walk-up")

-- 3. sanctuary with Zelda following, then walk to the altar for the drop-off
outside()
w8(0xF359, 0x01); w8(0xF35A, 0x01); w8(0xF3C5, 0x01)
w8(0xF3C6, r8(0xF3C6) & 0xFB); w8(0xF3CC, 0x01)
warp(0x02)
state("sanctuary, arriving with Zelda")
shot("3-sanctuary-arrive")
for _ = 1, 10 do
  hold("Up", 30, true)
  if r8(0xF3CC) == 0 then break end
end
for _ = 1, 200 do
  pulse("A", 3, 12)
  if r8(0xF3CC) == 0 and r8(0x10) == 0x07 and r8(0x11) == 0x00 then
    idle(30)
    if r8(0x10) == 0x07 and r8(0x11) == 0x00 then break end
  end
end
idle(60)
local dropped = r8(0xF3CC) == 0 and (r8(0xF3C6) & 0x04) ~= 0
say("drop-off happened in game: " .. tostring(dropped))
say("3 sanctuary: " .. state("sanctuary after drop-off"))
shot("3-sanctuary-dropoff")
-- 3b. coming back to the sanctuary later (rescued, still no Master Sword)
outside()
w8(0xF359, 0x01); w8(0xF35A, 0x01); w8(0xF3C5, 0x02)
w8(0xF3C6, r8(0xF3C6) | 0x04); w8(0xF3CC, 0x00)
warp(0x02)
hold("Up", 110)
idle(20)
say("3b sanctuary revisit: " .. state("sanctuary revisit"))
shot("3b-sanctuary-revisit")

-- 4. afterwards: the castle again, palette should be vanilla. Spawn a blue
-- rupee (sprite 0xDA, default palette 2) next to Link to show it.
outside()
w8(0xF359, 0x01); w8(0xF35A, 0x01); w8(0xF3C5, 0x02)
w8(0xF3C6, r8(0xF3C6) | 0x04); w8(0xF3CC, 0x00)
warp(0x04)
local lx, ly = memory.read_u16_le(0x22, "WRAM"), memory.read_u16_le(0x20, "WRAM")
local function spawn(k, id, dx)
  local rom = function(o) return memory.read_u8(o, "CARTROM") end
  w8(0x0E20 + k, id); w8(0x0DD0 + k, 0x09)
  w8(0x0E40 + k, rom(0x6B080 + id)); w8(0x0E50 + k, rom(0x6B173 + id))
  w8(0x0F60 + k, rom(0x6B44C + id)); w8(0x0B6B + k, rom(0x6B53F + id))
  w8(0x0E60 + k, rom(0x6B359 + id)); w8(0x0F50 + k, rom(0x6B359 + id) & 0x0F)
  w8(0x0BE0 + k, rom(0x6B632 + id)); w8(0x0CAA + k, rom(0x6B725 + id))
  local x, y = lx + dx, ly - 24
  w8(0x0D10 + k, x & 0xFF); w8(0x0D30 + k, (x >> 8) & 0xFF)
  w8(0x0D00 + k, y & 0xFF); w8(0x0D20 + k, (y >> 8) & 0xFF)
  w8(0x0F70 + k, 0); w8(0x0F20 + k, r8(0xEE)); w8(0x0F00 + k, 0)
  w8(0x0D80 + k, 0); w8(0x0BA0 + k, 1); w8(0x0F10 + k, 0)
end
spawn(14, 0xDA, -20)   -- blue rupee (pal 2)
spawn(13, 0xE1, 20)    -- 5 arrows (pal 2)
idle(20)
say("4 after: " .. state("castle after the rescue"))
shot("4-after-rupee")

flush()
client.exit()
