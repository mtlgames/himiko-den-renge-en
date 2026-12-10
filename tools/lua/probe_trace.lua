-- Log the first LIMIT (default 4) hits of each address in PCS (comma-separated hex string, default: the STAFF
-- overlay's start-up calls) from frame FROM (default 0), with ra/a0/a1/v0: where a hang stops. Needs --debugger.
-- Example: --probe tools/lua/probe_trace.lua --var PCS=800189C8,8003FDE4 --var FROM=9300
local limit, from, n = LIMIT or 4, FROM or 0, 0
local pcs = PCS or "800189C8,8002EB08,80014B58,8003FDE4,800153F4,80091340,8009134C,80091354,800913B4,80091520"
local mem = PCSX.getMemoryAsFile()
local function cstr(a)
  local t = {}
  for i = 0, 31 do
    local c = mem:readU8At((a + i) & 0x1FFFFF)
    if c == 0 or c > 126 then break end
    t[#t + 1] = string.char(c)
  end
  return table.concat(t)
end
TRACE_BPS = {}
for hex in string.gmatch(tostring(pcs), "[^,]+") do
  local at = tonumber(hex, 16)
  local hits = 0
  TRACE_BPS[#TRACE_BPS + 1] = PCSX.addBreakpoint(at, "Exec", 4, "trace", function()
    if n < tonumber(from) or hits >= tonumber(limit) then return end
    hits = hits + 1
    local r = PCSX.getRegisters().GPR.n
    L.log(string.format("f%d pc=%08X ra=%08X a0=%08X a1=%08X v0=%08X %s", n, at, r.ra, r.a0, r.a1, r.v0, cstr(r.a0)))
  end)
end
L.on_frame(function() n = n + 1 end)
