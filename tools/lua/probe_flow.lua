-- Probe: log the game-flow globals whenever they change (overlay index, disc/event mode bytes, EVE name).
-- Usage: emu.py <cue> --out DIR --route R --script tools/lua/probe_flow.lua [--var DUMP=1]
-- Addresses: docs/re/flow.md.
local M = PCSX.getMemPtr()
local function u8(a) return M[a % 0x200000] end
local function s16(a) local v = u8(a) + u8(a + 1) * 256; if v >= 0x8000 then v = v - 0x10000 end; return v end
local function cstr(a, n)
  local t = {}
  for i = 0, (n or 16) - 1 do local c = u8(a + i); if c == 0 then break end; t[#t + 1] = string.char(c) end
  return table.concat(t)
end
local last = ""
local f = 0
L.on_frame(function()
  f = f + 1
  local s = string.format("ovl=%d disc=%d mode=%d name=%s", s16(0x800608E0), u8(0x80060118), u8(0x80060119),
    cstr(0x80085D80))
  if W32 then s = s .. string.format(" [%08X]=%d", W32, u8(W32) + u8(W32 + 1) * 256 + u8(W32 + 2) * 65536) end
  if s ~= last then
    L.log(string.format("f%d %s", f, s))
    if DUMP then L.dump_ram(string.format("ram_%06d.bin", f)) end
    last = s
  end
end)
