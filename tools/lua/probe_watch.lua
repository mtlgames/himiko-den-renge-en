-- Log the distinct pcs that read (or write, KIND=Write) WATCH (default the event text buffer 0x8002D4A4), WIDTH
-- bytes from it (default 16). Needs emu.py --debugger.
local seen, n = {}, 0
local addr, width, kind = WATCH or 0x8002D4A4, WIDTH or 16, KIND or "Read"
WATCH_BP = PCSX.addBreakpoint(addr, kind, width, "watch", function()
  local r = PCSX.getRegisters()
  local pc = r.pc
  if not seen[pc] and n < 40 then
    seen[pc] = true
    n = n + 1
    L.log(string.format("%s pc=%08X ra=%08X", kind, pc, r.GPR.n.ra))
  end
end)
