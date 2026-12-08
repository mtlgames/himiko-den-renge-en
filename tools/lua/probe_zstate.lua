-- Log ZMAP's state word (0x800C8AE8), sub-state (0x800C8AF0) and script kind (0x800D121E) whenever they change.
-- Use with tools/debug/warp.py --probe tools/lua/probe_zstate.lua (docs/re/flow.md, ZMAP.BIN).
local M = PCSX.getMemPtr()
local function u32(a)
  a = a % 0x200000
  return M[a] + M[a + 1] * 256 + M[a + 2] * 65536 + M[a + 3] * 16777216
end
local last
L.on_frame(function(n)
  local s = string.format("st=%X sub=%X kind=%d ovl=%d", u32(0x800C8AE8), u32(0x800C8AF0), M[0x0D121E],
                          M[0x0608E0])
  if s ~= last then L.log(string.format("zstate f%d %s", n, s)); last = s end
end)
