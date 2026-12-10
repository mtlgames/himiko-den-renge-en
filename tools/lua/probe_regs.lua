-- Log the registers and the first stack words each time the CPU executes AT (default 0x8002D474, the second
-- sprite call of the 軍団情報 wide-panel stub, tools/asm/text.asm), up to LIMIT hits (default 12). Needs --debugger.
-- DISTINCT=1 logs only the first hit per (ra, a0) pair (find which caller draws a sprite at a given x).
local at, limit, n = AT or 0x8002D474, LIMIT or 12, 0
local seen = {}
local mem = PCSX.getMemoryAsFile()
local function u32(a) return mem:readU32At(a & 0x1FFFFF) end
REGS_BP = PCSX.addBreakpoint(at, "Exec", 4, "regs", function()
  if n >= limit then return end
  local r = PCSX.getRegisters().GPR.n
  if DISTINCT then
    local key = string.format("%X/%X", r.ra, r.a0)
    if seen[key] then return end
    seen[key] = true
  end
  n = n + 1
  local st = {}
  for i = 0x10, 0x34, 4 do st[#st + 1] = string.format("%X", u32(r.sp + i)) end
  L.log(string.format("hit%d ra=%X a0=%X a1=%X a2=%X a3=%X s0=%X s1=%X s2=%X sp+10..34: %s", n, r.ra, r.a0, r.a1,
    r.a2, r.a3, r.s0, r.s1, r.s2, table.concat(st, " ")))
end)
