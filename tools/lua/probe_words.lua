-- Probe: log 32-bit words whenever any of them changes.
-- Usage: --script tools/lua/probe_words.lua --var "WORDS={0x800C8AE8,0x800C8AF0}" [--var FROM=9000]
local M = PCSX.getMemPtr()
local function u32(a) a = a % 0x200000; return M[a] + M[a + 1] * 256 + M[a + 2] * 65536 + M[a + 3] * 16777216 end
local f, last = 0, ""
L.on_frame(function()
  f = f + 1
  if f < (FROM or 0) then return end
  local t = {}
  for _, a in ipairs(WORDS) do t[#t + 1] = string.format("%08X=%X", a, u32(a)) end
  local s = table.concat(t, " ")
  if s ~= last then L.log(string.format("f%d %s", f, s)); last = s end
end)
