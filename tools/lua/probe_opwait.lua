-- Log each change of the interpreters' script pointers from frame START on (default 0), at most LIMIT (400) lines:
--   "PTR <interp> +<offset from the script base> op=<byte at the pointer> f<frame>"
-- Interpreter state structs: 0x8002D48C (EVENT.BIN) and 0x8002E464 (ZMAP.BIN); +0 script pointer, +0x10 base.
-- Shows where an op waits (choices 87/C0 rest at their own start until the pick). No --debugger needed.
-- Usage: warp.py SCENE --build --probe tools/lua/probe_opwait.lua [--var START=10000] [--var LIMIT=400]
local mem = PCSX.getMemoryAsFile()
local function u8(a) return mem:readU8At(a & 0x1FFFFF) end
local function u32(a) return u8(a) + u8(a + 1) * 256 + u8(a + 2) * 65536 + u8(a + 3) * 16777216 end
local STATES = {0x8002D48C, 0x8002E464}
local start, limit = tonumber(START or 0), tonumber(LIMIT or 400)
local last, FRAME, n = {}, 0, 0
L.on_frame(function()
  FRAME = FRAME + 1
  if FRAME < start or n >= limit then return end
  for i, st in ipairs(STATES) do
    local p, base = u32(st), u32(st + 0x10)
    if p ~= last[i] and p >= 0x80000000 and p < 0x80200000 then
      last[i] = p
      L.log(string.format("PTR %d +%X op=%02X f%d", i, p - base, u8(p), FRAME))
      n = n + 1
    end
  end
end)
