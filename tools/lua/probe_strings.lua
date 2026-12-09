-- Log the first read of each script/bin string (its first byte) with the reading pc and its caller:
--   TEXT <addr> pc=<pc> ra=<ra> f<frame>
-- The TEXT lines feed $SKILL/scripts/textcover.py; pc/ra group the strings by the code (box) that draws them.
-- STARTS = path of a file: "R lo hi" read ranges, then lines of hex string starts; written by
-- tools/boxes_text.py starts. Needs emu.py --debugger (warp.py --debugger).
MEM = PCSX.getMemoryAsFile()
local starts, ranges = {}, {}
for line in io.lines(STARTS) do
  local lo, hi = line:match("^R (%x+) (%x+)")
  if lo then
    ranges[#ranges + 1] = {tonumber(lo, 16), tonumber(hi, 16)}
  else
    for a in line:gmatch("%x+") do starts[tonumber(a, 16)] = true end
  end
end
FRAME = 0
L.on_frame(function() FRAME = FRAME + 1 end)
local seen, nstarts, raw, rawseen, peraddr = {}, 0, 0, {}, {}
for _ in pairs(starts) do nstarts = nstarts + 1 end
L.log(string.format("probe_strings: %d starts, %d ranges", nstarts, #ranges))
local function u32(a)
  a = a & 0x1FFFFF
  return MEM:readU8At(a) + MEM:readU8At(a + 1) * 0x100 + MEM:readU8At(a + 2) * 0x10000 + MEM:readU8At(a + 3) * 0x1000000
end
-- Heuristic backtrace: stack words from sp up that look like return addresses (a jal or jalr 8 bytes before them),
-- each as ADDR:CALL with CALL the instruction word at ADDR-8 (overlays share addresses: it tells which binary).
-- A wrapper (ZMAP 0x8009CDA0 around the draw routine) or sprintf's %s copy hides the box's code from ra; the
-- first entries here are the callers above it. Stale words in a frame's locals can show up too: read it as a hint.
local function backtrace(sp)
  local out = {}
  for off = 0, 0x600, 4 do
    local w = u32(sp + off)
    if w >= 0x80010008 and w < 0x800E0000 and w % 4 == 0 then
      local ins = u32(w - 8)
      local op = math.floor(ins / 0x4000000)   -- no shifts: LuaJIT bit ops are signed 32-bit
      if op == 3 or (op == 0 and ins % 64 == 9) then
        out[#out + 1] = string.format("%08X:%08X", w, ins)
        if #out == 6 then break end
      end
    end
  end
  return table.concat(out, ",")
end
local function hit(addr)
  if DEBUG and raw < 40 and not rawseen[addr] then
    raw = raw + 1
    rawseen[addr] = true
    L.log(string.format("probe_strings: hit %08X", addr))
  end
  addr = (addr % 0x200000) + 0x80000000   -- LuaJIT bit ops are signed 32-bit: keep keys positive
  if not starts[addr] then return end
  local r = PCSX.getRegisters()
  local pc, ra = r.pc % 0x100000000, r.GPR.n.ra % 0x100000000
  if pc >= 0xA0000000 or pc < 0x80010000 then return end   -- BIOS, kernel: loads and copies, not drawing
  local b = {}
  for i = 0, 5 do b[#b + 1] = string.format("%02X", MEM:readU8At((addr + i) & 0x1FFFFF)) end
  -- the bytes are part of the key: overlays share addresses, so the same caller may read another overlay's string
  local key = string.format("%08X %08X %s", addr, ra, table.concat(b))
  if seen[key] then return end
  seen[key] = true
  -- data that only shares an address with a string (staff roll: 0x80091FE4 changes every frame) would log each byte
  -- change: 8 lines an address is plenty for the strings (overlays x callers)
  peraddr[addr] = (peraddr[addr] or 0) + 1
  if peraddr[addr] > 8 then return end
  L.log(string.format("TEXT %08X pc=%08X ra=%08X f%d %s bt=%s call=%08X", addr, r.pc, r.GPR.n.ra, FRAME,
                      table.concat(b), backtrace(r.GPR.n.sp % 0x100000000), u32(ra - 8)))
end
STR_BPS = {}
for i, rg in ipairs(ranges) do
  STR_BPS[i] = PCSX.addBreakpoint(rg[1], "Read", rg[2] - rg[1], "strings", function(address) hit(address) end)
end
