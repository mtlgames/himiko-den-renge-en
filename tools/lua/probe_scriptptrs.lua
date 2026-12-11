-- At frame AT (default 10856), log every RAM word that points into EVENT.BIN's script buffer (base = word at
-- 0x800BAE88, 0x20000 bytes) with the ASCII text at its target: finds where an op handler keeps its string
-- pointers (op C0 plates: docs/re/engine.md). No --debugger needed.
-- Usage: warp.py SCENE --build --probe tools/lua/probe_scriptptrs.lua [--var AT=10856] [--var BASEPTR=800BAE88]
local mem = PCSX.getMemoryAsFile()
local function u8(a) return mem:readU8At(a & 0x1FFFFF) end
local function u32(a) return u8(a) + u8(a + 1) * 256 + u8(a + 2) * 65536 + u8(a + 3) * 16777216 end
local at, baseptr, FRAME = AT or 10856, tonumber(BASEPTR or "800BAE88", 16), 0
L.on_frame(function()
  FRAME = FRAME + 1
  if FRAME ~= at then return end
  local base = u32(baseptr)
  L.log(string.format("scriptptrs: f%d base %08X", FRAME, base))
  local n = 0
  for a = 0x80010000, 0x801FFFFC, 4 do
    local w = u32(a)
    if w >= base and w < base + 0x20000 then
      local s = {}
      for i = 0, 39 do
        local c = u8(w + i)
        if c == 0 then break end
        s[#s + 1] = (c >= 0x20 and c < 0x7F) and string.char(c) or "."
      end
      L.log(string.format("PTR %08X = %08X (+%05X) %s", a, w, w - base, table.concat(s)))
      n = n + 1
      if n > 400 then break end
    end
  end
end)
