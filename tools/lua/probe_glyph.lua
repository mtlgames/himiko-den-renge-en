-- Leftover-Japanese scan for the marker tour: hook the glyph lookup EXE 0x8001C5C4(code, ..) (docs/re/engine.md
-- §Renderer; both string drawers 0x8001CA44/0x8001CC74 call it) and collect, per frame and per caller chain, the
-- Japanese glyphs drawn: Shift-JIS pairs (code >= 0x8140) and half-width katakana (0xA1-0xDF). At the end of each
-- frame every (chain, text) not logged before is written once:
--   JP f<frame> bt=<ADDR:CALL,..> <hex Shift-JIS bytes>
-- The marker build draws only ASCII markers, so any JP line is text the extractor missed or a box still fed from
-- the original bytes. tools/glyphscan.py decodes and groups the logs. Needs emu.py --debugger (warp.py --debugger).
local MEM = PCSX.getMemoryAsFile()
local function u32(a)
  a = a % 0x200000
  return MEM:readU8At(a) + MEM:readU8At(a + 1) * 0x100 + MEM:readU8At(a + 2) * 0x10000 + MEM:readU8At(a + 3) * 0x1000000
end
-- the first 3 stack words that look like return addresses (jal/jalr 8 bytes before): drawer, its caller, the box
local function backtrace(sp)
  local out = {}
  for off = 0, 0x400, 4 do
    local w = u32(sp + off)
    if w >= 0x80010008 and w < 0x800E0000 and w % 4 == 0 then
      local ins = u32(w - 8)
      local op = math.floor(ins / 0x4000000)   -- no shifts: LuaJIT bit ops are signed 32-bit
      if op == 3 or (op == 0 and ins % 64 == 9) then
        out[#out + 1] = string.format("%08X:%08X", w, ins)
        if #out == 3 then break end
      end
    end
  end
  return table.concat(out, ",")
end
FRAME = 0
local cur, order, seen, n = {}, {}, {}, 0
local LIMIT = LIMIT or 3000
L.on_frame(function()
  for _, bt in ipairs(order) do
    local text = table.concat(cur[bt])
    local key = bt .. " " .. text
    if not seen[key] and n < LIMIT then
      seen[key] = true
      n = n + 1
      L.log(string.format("JP f%d bt=%s %s", FRAME, bt, text))
    end
  end
  cur, order = {}, {}
  FRAME = FRAME + 1
end)
GLYPH_BP = PCSX.addBreakpoint(0x8001C5C4, "Exec", 4, "glyph", function()
  local r = PCSX.getRegisters().GPR.n
  local c = r.a0 % 0x10000
  local hex
  if c >= 0x8140 then
    hex = string.format("%04X", c)
  elseif c >= 0xA1 and c <= 0xDF then
    hex = string.format("%02X", c)
  else
    return
  end
  local bt = backtrace(r.sp % 0x100000000)
  if not cur[bt] then
    cur[bt] = {}
    order[#order + 1] = bt
  end
  local t = cur[bt]
  if #t < 64 then t[#t + 1] = hex end
end)
L.log("probe_glyph: on")
