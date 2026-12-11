-- Line walker for text coverage (docs/re/flow.md §Text coverage). Logs `TEXT <key>` as probe_cover.lua does, and
-- forces the loaded EVE through its lines: DWELL frames after each new line shows, it sets the interpreter's script
-- pointer to the next op-85 start (TARGETS, from `tools/cover.py targets`) whose bank string's key is unseen, so
-- the next op run is that line, whatever branch the script was on. STALL frames with no new line: jump anyway.
--   --var "TARGETS='work/qa/cover/targets.txt'" [--var "SEEN='work/qa/cover/seen.txt'"] [--var DWELL=8] [--var STALL=400]
-- Log: `WALK <file> <i>/<n> f<frame>` per jump, `WALKFILE <file>` when a file is recognised, `WALKEND <file>`,
-- `WALKSTUCK <file> <key>` when STUCKN (3) jumps in a row show nothing ([--var "SKIP='...'"] skips such keys).
-- [--var EARLY=n]: first jump n frames after a file is recognised, for a file that hands over before any line
-- (FIE_C_10 goes to CHR_10 ~230 frames after it loads).
local M = PCSX.getMemPtr()
local function u8(a) return M[a % 0x200000] end
local function u32(a) return u8(a) + u8(a + 1) * 256 + u8(a + 2) * 65536 + u8(a + 3) * 16777216 end
local function w32(a, v)
  for i = 0, 3 do M[(a + i) % 0x200000] = math.floor(v / 256 ^ i) % 256 end
end
local DW, ST = tonumber(DWELL or 8), tonumber(STALL or 400)

local CW = tonumber(CDWELL or 60)

-- targets: sig -> list of {name, offs}; offs entries {off} (op-85 line) or {off, end, key} (choice op 87/C0,
-- `C <start> <end> <key>`: jumped to like a line; its key is logged when the script pointer leaves the op's start,
-- i.e. the op ran: op 87 waits at its own start until the pick; op C0 runs through in the same frame and the plates
-- show while a later op (06) waits. CDWELL frames later the walk goes on. C0 plates draw only in a field scene
-- (CHR_nn under EVENT.BIN), not over OMAKE_nn's CG: walk choices from CHR_ scenes.)
local files, cur = {}, nil
for line in io.lines(TARGETS) do
  local s, name = line:match("^F (%x+) (%S+)")
  if s then
    cur = {name = name, offs = {}}
    local k = tonumber(s, 16)
    files[k] = files[k] or {}
    table.insert(files[k], cur)
  elseif line ~= "" then
    local o, e, k = line:match("^C (%x+) (%x+) (%x+)")
    if o then
      table.insert(cur.offs, {tonumber(o, 16), tonumber(e, 16), tonumber(k, 16)})
    else
      table.insert(cur.offs, {tonumber(line, 16)})
    end
  end
end

local function key(a)
  local h, n = 0, 0
  while n < 0x100 do
    local c = u8(a + n)
    if c == 0 then break end
    h = (h * 31 + c) % 4294967296
    n = n + 1
  end
  return h, n
end
local function sig(base)
  local h = 0
  for i = 0, 63 do h = (h * 31 + u8(base + i)) % 4294967296 end
  return h
end

local INT = {{state = 0x8002D48C, buf = 0x8002D4A4}, {state = 0x8002E464, buf = 0x8002E47C, zmap = true}}
local ZSTATE = 0x800C8AE8
local seen, FRAME = {}, 0
-- SEEN (optional, `tools/cover.py seen`): keys shown by earlier runs, one hex key a line; the walker skips them.
-- They are not logged again here (the earlier run's log.txt already counts them).
local preseen = {}
if SEEN then
  for line in io.lines(SEEN) do
    local k = tonumber(line, 16)
    if k then preseen[k] = true end
  end
end
-- SKIP (optional, `tools/cover.py walk` writes it): keys of lines whose jump hung the interpreter in an earlier run
-- (WALKSTUCK); never jump to them again.
local skip = {}
if SKIP then
  for line in io.lines(SKIP) do
    local k = tonumber(line, 16)
    if k then skip[k] = true end
  end
end
local STUCK = tonumber(STUCKN or 3)
local function done(k) return seen[k] or preseen[k] or skip[k] end
for _, it in ipairs(INT) do it.last, it.sig, it.file, it.idx, it.due, it.quiet = nil, nil, nil, 0, nil, 0 end

local function pick(base, s)
  for _, c in ipairs(files[s] or {}) do
    local ok = true
    for _, t in ipairs(c.offs) do
      local o = t[1]
      if t[2] then
        if u8(base + o) ~= 0x87 and u8(base + o) ~= 0xC0 then ok = false; break end
      elseif u8(base + o) ~= 0x85 or u8(base + o + 1) ~= 0x1F or u8(base + o + 4) ~= 0 then ok = false; break end
    end
    if ok then return c end
  end
end

local function jump(it, base)
  local f = it.file
  while it.idx < #f.offs do
    it.idx = it.idx + 1
    local t = f.offs[it.idx]
    local o = t[1]
    local k = t[3] or key(base + (u8(base + o + 2) + u8(base + o + 3) * 256) * 2)
    if not done(k) then
      it.tkey = k
      it.cstart, it.ckey = t[2] and base + o, t[3]
      w32(it.state, base + o)
      if it.zmap and u8(ZSTATE) == 3 then
        -- a ZMAP-run script that ended (FIE_C_nn at a turn with no talk) left the map idle: re-arm the field-talk
        -- run state as its loader does (docs/re/flow.md §ZMAP.BIN), so the interpreter runs from the new pointer
        M[ZSTATE % 0x200000], M[0x800C8AF0 % 0x200000], M[0x800C8AF4 % 0x200000] = 8, 3, 0
      end
      L.log(string.format("WALK %s %d/%d f%d%s", f.name, it.idx, #f.offs, FRAME, t[2] and " choice" or ""))
      return
    end
  end
  if not it.ended then it.ended = true; L.log(string.format("WALKEND %s f%d", f.name, FRAME)) end
end

L.on_frame(function()
  FRAME = FRAME + 1
  for _, it in ipairs(INT) do
    local base = u32(it.state + 0x10)
    if base >= 0x80000000 and base < 0x80200000 then
      local s = sig(base)
      if s ~= it.sig then
        it.sig, it.file, it.idx, it.due, it.ended = s, pick(base, s), 0, nil, false
        if it.file and EARLY then it.due = FRAME + tonumber(EARLY) end
        if it.file then L.log(string.format("WALKFILE %s f%d", it.file.name, FRAME))
        elseif files[s] then L.log(string.format("WALKSIG %08X %08X f%d: sig known, targets differ", base, s, FRAME))
        elseif DEBUG then L.log(string.format("WALKSIG %08X %08X f%d", base, s, FRAME)) end
      elseif not it.file and FRAME % 30 == 0 then
        -- the head arrives first: the rest of the file may still be loading. A head the warp patched (a scene's
        -- s0x.. poke) matches no sig: then try every file's targets.
        it.file = pick(base, s)
        if not it.file and not files[s] then
          for k in pairs(files) do
            it.file = pick(base, k)
            if it.file then break end
          end
        end
        if it.file then L.log(string.format("WALKFILE %s f%d", it.file.name, FRAME)) end
      end
      local h, n = key(it.buf)
      if n > 0 and h ~= it.last then
        it.last, it.quiet, it.stalls = h, 0, 0
        if not seen[h] then
          seen[h] = true
          L.log(string.format("TEXT %08X f%d", h, FRAME))
        end
        it.due = FRAME + DW
      else
        it.quiet = it.quiet + 1
      end
      if DEBUG and it.cstart and u32(it.state) ~= it.lastp then
        it.lastp = u32(it.state)
        L.log(string.format("WALKPTR +%X (choice +%X) f%d", it.lastp - base, it.cstart - base, FRAME))
      end
      if it.cstart and u32(it.state) ~= it.cstart then
        it.cstart = nil
        if not seen[it.ckey] then
          seen[it.ckey] = true
          L.log(string.format("TEXT %08X f%d choice", it.ckey, FRAME))
        end
        it.quiet, it.stalls, it.due = 0, 0, FRAME + CW
      end
      if it.file and not it.ended and ((it.due and FRAME == it.due) or (it.quiet > 0 and it.quiet % ST == 0)) then
        if it.quiet > 0 and it.tkey then
          -- STALL frames after a jump with no line: count it. After STUCK in a row the interpreter is hung (every
          -- later jump stalls too): name the first one's line and stop, so the next run skips it.
          it.stalls = (it.stalls or 0) + 1
          if it.stalls == 1 then it.culprit = it.tkey end
          if it.stalls >= STUCK then
            it.ended = true
            L.log(string.format("WALKSTUCK %s %08X f%d", it.file.name, it.culprit, FRAME))
            FRAMES = math.min(FRAMES or math.huge, L.frame + 2)   -- end the run now (pcsx_lib: final shot + exit)
          end
        end
        if not it.ended then jump(it, base) end
      end
    end
  end
end)
