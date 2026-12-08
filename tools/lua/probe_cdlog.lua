-- Log every file open by name (EXE loader 0x800189C8, a0 = path) and CD seek (0x80014314, a0-a2 = BCD m s f)
-- until frame UNTIL (default 2400): which file a hung "読み込み中" is waiting on.
local n = 0
local untilf = UNTIL or 2400
local function cstr(a)
  local t = {}
  for i = 0, 63 do
    local c = PCSX.getMemoryAsFile():readU8At((a + i) & 0x1FFFFF)
    if c == 0 then break end
    t[#t + 1] = string.char(c)
  end
  return table.concat(t)
end
local bps = {}
bps[1] = PCSX.addBreakpoint(0x800189C8, "Exec", 4, "load", function()
  local r = PCSX.getRegisters().GPR.n
  if n < untilf then L.log(string.format("f%d load %s", n, cstr(r.a0))) end
end)
bps[2] = PCSX.addBreakpoint(0x80014314, "Exec", 4, "seek", function()
  local r = PCSX.getRegisters().GPR.n
  if n < untilf then L.log(string.format("f%d seek %02X:%02X:%02X ra=%08X", n, r.a0 & 0xFF, r.a1 & 0xFF, r.a2 & 0xFF, r.ra)) end
end)
L.on_frame(function() n = n + 1 end)
