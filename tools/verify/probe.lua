pcall(function() client.SetSoundOn(false) end)
local OUT = "F:/ALTTPRFollowerInjector/tools/verify/probe-result.txt"
local lines = {}
local function say(s) lines[#lines+1] = tostring(s) end
savestate.load("F:/ZeldaAssets/emu/ingame.state")
emu.frameadvance()
local function r8(a) return memory.read_u8(a, "WRAM") end
say(string.format("mode %02X room %03X indoors %d palace %02X prog %02X flags %02X follower %02X sword %02X aa8 %04X",
  r8(0x10), memory.read_u16_le(0xA0,"WRAM"), r8(0x1B), r8(0x40C), r8(0xF3C5), r8(0xF3C6), r8(0xF3CC), r8(0xF359), memory.read_u16_le(0xAA8,"WRAM")))
local doms = memory.getmemorydomainlist()
local s = "" for _,d in ipairs(doms) do s = s .. d .. "," end
say("domains: " .. s)
local f = io.open(OUT, "w") f:write(table.concat(lines, "\n")) f:close()
client.exit()
