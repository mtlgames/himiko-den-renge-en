-- Text coverage without the debugger (docs/re/flow.md §Text coverage, tools/cover.py): every frame, hash the event
-- line buffers the text readers fill (tools/asm/text.asm: interpreter 1 at 0x8002D4A4, interpreter 2 / ZMAP at
-- 0x8002E47C), and log each new hash once:
--   TEXT <hash> f<frame>
-- hash = h*31 + byte mod 2^32 over the bytes up to the NUL, the same as tools/cover.py's key for the line's built
-- bytes, so the key follows the line wherever the bank puts it. A line sits in its buffer while it types and waits
-- for a button, so per-frame sampling sees every line the game showed.
local mem = PCSX.getMemoryAsFile()
local BUFS = {0x8002D4A4, 0x8002E47C}
local last, seen = {}, {}
local FRAME = 0

local function hash(a)
  local h, n = 0, 0
  a = a & 0x1FFFFF
  while n < 0x100 do
    local c = mem:readU8At(a + n)
    if c == 0 then break end
    h = (h * 31 + c) % 4294967296
    n = n + 1
  end
  return h, n
end

L.on_frame(function()
  FRAME = FRAME + 1
  for i, b in ipairs(BUFS) do
    local h, n = hash(b)
    if n > 0 and h ~= last[i] then
      last[i] = h
      if not seen[h] then
        seen[h] = true
        L.log(string.format("TEXT %08X f%d", h, FRAME))
      end
    end
  end
end)
