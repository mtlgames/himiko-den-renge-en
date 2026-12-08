-- Log EVENT.BIN's text grid (0x800D5810: 3 rows x 40 bytes, docs/re/engine.md) whenever it changes, as hex and
-- printable ASCII. Shows what the typewriter 0x800A73C8 stored for the row drawer. No --debugger needed.
-- LIMIT changes logged (default 60).
local mem = PCSX.getMemoryAsFile()
local limit, count, last = LIMIT or 60, 0, ""
local function u8(a) return mem:readU8At(a & 0x1FFFFF) end
local FRAME = 0
L.on_frame(function()
  FRAME = FRAME + 1
  if FRAME % 1000 == 0 then  -- is the text.asm reader in RAM? (patched: 3C 0A 80 03 ..)
    L.log(string.format("f%d reader %02X%02X%02X%02X", FRAME, u8(0x8002D3D3), u8(0x8002D3D2), u8(0x8002D3D1),
      u8(0x8002D3D0)))
  end
  if count >= limit then return end
  local rows = {}
  for r = 0, 2 do
    local t, s = {}, {}
    for i = 0, 39 do
      local c = u8(0x800D5810 + r * 0x28 + i)
      if c == 0 then break end
      t[#t + 1] = string.format("%02X", c)
      s[#s + 1] = (c >= 0x20 and c < 0x7F) and string.char(c) or "."
    end
    rows[#rows + 1] = table.concat(s) .. " | " .. table.concat(t, " ")
  end
  local key = table.concat(rows, " / ")
  if key ~= last then
    last = key
    count = count + 1
    L.log(string.format("f%d grid %s", FRAME, key))
  end
end)
