-- Log a RAM word every EVERY frames (default 500): is a patch in RAM? ADDR (default 0x800B07FC, the 軍団情報 base x
-- in ZMAP, docs/re/engine.md §Wider panels). No --debugger needed.
local mem = PCSX.getMemoryAsFile()
local addr, every = ADDR or 0x800B07FC, EVERY or 500
local FRAME = 0
L.on_frame(function()
  FRAME = FRAME + 1
  if FRAME % every ~= 0 then return end
  local b = {}
  for i = 3, 0, -1 do b[#b + 1] = string.format("%02X", mem:readU8At((addr + i) & 0x1FFFFF)) end
  L.log(string.format("f%d %08X %s", FRAME, addr, table.concat(b)))
end)
