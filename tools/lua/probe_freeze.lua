-- Where a run stops: under --debugger pcsx_lib fails only on pauses PCSX flags as exceptions, so a silent pause
-- times out (124). This logs every pause with the registers, stack and code round pc, then ends the run (exit 3),
-- and logs pc/ra once a frame from frame FROM (default 10380) for 200 frames. Needs --debugger; set no breakpoints
-- beside it (a breakpoint hit is a pause too).
local from, frame = FROM or 10380, 0
local mem = PCSX.getMemoryAsFile()
local function u32(a) return mem:readU32At(a & 0x1FFFFF) end
local NAMES = { "ra", "sp", "gp", "fp", "s0", "s1", "s2", "s3", "s4", "s5", "s6", "s7", "a0", "a1", "a2", "a3",
                "v0", "v1", "t0", "t1", "t2", "t3", "t4", "t5", "t6", "t7", "t8", "t9", "k0", "k1", "at" }
local function cp0(r, k) local ok, v = pcall(function() return r.CP0.n[k] end); return (ok and v or -1) % 2^32 end
FREEZE_PAUSE = PCSX.Events.createEventListener("ExecutionFlow::Pause", L.safe(function(ev)
  local r = PCSX.getRegisters()
  local g = r.GPR.n
  local fields = {}
  if type(ev) == "table" then for k, v in pairs(ev) do fields[#fields + 1] = tostring(k) .. "=" .. tostring(v) end end
  L.log(string.format("f%d PAUSE {%s} pc=%08X cause=%08X epc=%08X badv=%08X sr=%08X", frame,
    table.concat(fields, ","), r.pc % 2^32, cp0(r, "Cause"), cp0(r, "EPC"), cp0(r, "BadVAddr"), cp0(r, "SR")))
  local t = {}
  for _, k in ipairs(NAMES) do
    local ok, v = pcall(function() return g[k] % 2^32 end)
    if ok then t[#t + 1] = string.format("%s=%08X", k, v) end
  end
  L.log("  " .. table.concat(t, " "))
  local st, code = {}, {}
  local sp, ra = g.sp % 2^32, g.ra % 2^32
  for i = 0, 0x3C, 4 do st[#st + 1] = string.format("%08X", u32(sp + i)) end
  for a = ra - 0x20, ra + 0x8, 4 do code[#code + 1] = string.format("%08X:%08X", a, u32(a)) end
  L.log("  stack: " .. table.concat(st, " "))
  L.log("  code at ra: " .. table.concat(code, " "))
  pcall(L.dump_ram, "freeze_ram.bin")
  L.finish(3)
end))
L.on_frame(function()
  frame = frame + 1
  if frame >= from and frame < from + 200 then
    local r = PCSX.getRegisters()
    L.log(string.format("f%d pc=%08X ra=%08X", frame, r.pc % 2^32, r.GPR.n.ra % 2^32))
  end
end)
