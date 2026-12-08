-- Log each new value of the pointer word at PTR (hex, default 0x800D6334 = EVENT window 3 text, set by the op-87
-- choice handler 0x8009D824) and the string it points at (ASCII shown, hex too). No --debugger needed.
-- Usage: warp.py SCENE --build --probe tools/lua/probe_ptr.lua [--var PTR=800D6334] [--var LIMIT=40]
local mem = PCSX.getMemoryAsFile()
local function u8(a) return mem:readU8At(a & 0x1FFFFF) end
local function u32(a) return u8(a) + u8(a + 1) * 256 + u8(a + 2) * 65536 + u8(a + 3) * 16777216 end
local ptr, limit, count, last, FRAME = tonumber(PTR or "800D6334", 16), LIMIT or 40, 0, -1, 0
L.on_frame(function()
  FRAME = FRAME + 1
  if count >= limit then return end
  local p = u32(ptr)
  if p == last then return end
  last, count = p, count + 1
  local t, s = {}, {}
  if p >= 0x80000000 and p < 0x80200000 then
    for i = 0, 95 do
      local c = u8(p + i)
      if c == 0 then break end
      t[#t + 1] = string.format("%02X", c)
      s[#s + 1] = (c >= 0x20 and c < 0x7F) and string.char(c) or "."
    end
  end
  L.log(string.format("f%d ptr %08X -> %s | %s", FRAME, p, table.concat(s), table.concat(t, " ")))
end)
