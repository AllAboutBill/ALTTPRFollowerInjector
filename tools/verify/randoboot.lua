pcall(function() client.SetSoundOn(false) end)
local OUT = "F:/ALTTPRFollowerInjector/tools/verify/randoboot-result.txt"
local lines = {}
local function say(s) lines[#lines+1] = tostring(s) end
local function r8(a) return memory.read_u8(a, "WRAM") end
local function idle(n) for _=1,n do emu.frameadvance() end end
local function pulse(b,h,g) for _=1,h do joypad.set({[b]=true},1) emu.frameadvance() end idle(g) end
idle(180)
local g=0
while r8(0x10) < 0x06 and g < 80 do pulse("Start",4,26) pulse("A",4,26) g=g+1 end
idle(120)
for i=1,60 do if r8(0x10)==0x07 or r8(0x10)==0x09 then break end pulse("A",3,9) end
idle(60)
say(string.format("mode %02X room %03X indoors %d palace %02X prog %02X flags %02X follower %02X sword %02X ow %02X",
  r8(0x10), memory.read_u16_le(0xA0,"WRAM"), r8(0x1B), r8(0x40C), r8(0xF3C5), r8(0xF3C6), r8(0xF3CC), r8(0xF359), r8(0x8A)))
client.screenshot("F:/ALTTPRFollowerInjector/tools/verify/randoboot.png")
local f = io.open(OUT, "w") f:write(table.concat(lines, "\n")) f:close()
client.exit()
