-- Log the CPU's pc/ra every 100 frames from frame AT (default 1500): where a hung boot spins.
local n = 0
local at = AT or 1500
L.on_frame(function()
  n = n + 1
  if n >= at and n % 100 == 0 and n < at + 600 then
    local r = PCSX.getRegisters()
    L.log(string.format("f%d pc=%08X ra=%08X a0=%08X v0=%08X", n, r.pc, r.GPR.n.ra, r.GPR.n.a0, r.GPR.n.v0))
  end
end)
