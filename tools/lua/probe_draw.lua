-- Log each distinct call of the string drawer EXE 0x8001CA44(x, y, colour, string) (docs/re/engine.md §Renderer):
-- the string pointer (a3), x/y/colour (a0-a2), the caller (ra) and the string, once per (string, caller). Maps each
-- script/bin string to the box that draws it (boxes.tsv groups). Needs emu.py --debugger (warp.py --debugger).
local mem = PCSX.getMemoryAsFile()
local seen, n = {}, 0
local function u8(a) return mem:readU8At(a & 0x1FFFFF) end
local function str(a, len)
  local t = {}
  for i = 0, len - 1 do
    local c = u8(a + i)
    if c == 0 then break end
    t[#t + 1] = (c >= 0x20 and c < 0x7F) and string.char(c) or string.format("<%02X>", c)
  end
  return table.concat(t)
end
FRAME = 0
L.on_frame(function() FRAME = FRAME + 1 end)
DRAW_BP = PCSX.addBreakpoint(0x8001CA44, "Exec", 4, "draw", function()
  local r = PCSX.getRegisters().GPR.n
  local key = string.format("%08X %08X", r.a3, r.ra)
  if seen[key] or n >= (LIMIT or 4000) then return end
  seen[key] = true
  n = n + 1
  L.log(string.format("DRAW s=%08X ra=%08X x=%d y=%d c=%d f%d %s", r.a3, r.ra, r.a0, r.a1, r.a2, FRAME,
    str(r.a3, 64)))
end)
