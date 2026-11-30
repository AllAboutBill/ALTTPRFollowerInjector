pcall(function() client.SetSoundOn(false) end)
local OUT = "F:/ALTTPRFollowerInjector/tools/verify/walkout-result.txt"
local lines = {}
local function say(s) lines[#lines+1] = tostring(s) end
local function r8(a) return memory.read_u8(a, "WRAM") end
local function idle(n) for _=1,n do emu.frameadvance() end end
local function hold(b,n) for _=1,n do joypad.set({[b]=true},1) emu.frameadvance() end end
local function pulse(b,h,g) hold(b,h) idle(g) end
local function pos() return string.format("mode %02X sub %02X x %d y %d room %03X hstate %02X", r8(0x10), r8(0x11), memory.read_u16_le(0x22,"WRAM"), memory.read_u16_le(0x20,"WRAM"), memory.read_u16_le(0xA0,"WRAM"), r8(0x5D)) end
pcall(function() emu.limitframerate(false) end)
savestate.load("F:/ZeldaAssets/emu/ingame.state")
idle(2)
say("start " .. pos())
for i=1,80 do
  if r8(0x10) == 0x07 and r8(0x5D) == 0x00 then break end
  pulse("A", 3, 9)
  if i % 5 == 0 then say("a " .. pos()) end
end
idle(30)
say("awake " .. pos())
for i=1,60 do
  local x = memory.read_u16_le(0x22,"WRAM")
  if x < 2420 then hold("Right", 2) elseif x > 2428 then hold("Left", 2) else break end
end
say("lined up " .. pos())
for i=1,40 do
  hold("Down", 10)
  say("down " .. pos())
  if r8(0x10) == 0x09 then break end
end
idle(60)
say("end " .. pos())
client.screenshot("F:/ALTTPRFollowerInjector/tools/verify/walkout.png")
local f = io.open(OUT, "w") f:write(table.concat(lines, "\n")) f:close()
client.exit()
