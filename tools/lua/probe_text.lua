-- Log each event text line as the reader 0x8002D3D0 (interpreter 1) gets it: the argument bytes at the script
-- pointer and, for a bank reference `1F lo hi 00` (tools/asm/text.asm), the bank string it points at.
-- Needs emu.py --debugger. LIMIT lines (default 20).
local mem = PCSX.getMemoryAsFile()
local count, limit = 0, LIMIT or 20
local function u8(a) return mem:readU8At(a & 0x1FFFFF) end
local function u32(a) return u8(a) + u8(a + 1) * 256 + u8(a + 2) * 65536 + u8(a + 3) * 16777216 end
local function dump(a, n)
  local t, s = {}, {}
  for i = 0, n - 1 do
    local c = u8(a + i)
    if c == 0 then break end
    t[#t + 1] = string.format("%02X", c)
    s[#s + 1] = (c >= 0x20 and c < 0x7F) and string.char(c) or "."
  end
  return table.concat(s) .. " | " .. table.concat(t, " ")
end
TEXT_BP = PCSX.addBreakpoint(0x8002D3D0, "Exec", 4, "text", function()
  if count >= limit then return end
  count = count + 1
  local p, base = u32(0x8002D48C), u32(0x8002D49C)
  local arg = string.format("%02X %02X %02X %02X", u8(p), u8(p + 1), u8(p + 2), u8(p + 3))
  local s = ""
  if u8(p) == 0x1F then s = dump(base + (u8(p + 1) + u8(p + 2) * 256) * 2, 80) else s = dump(p, 40) end
  L.log(string.format("f%d text p=%08X base=%08X arg=%s -> %s", FRAME, p, base, arg, s))
end)
FRAME = 0
L.on_frame(function() FRAME = FRAME + 1 end)
