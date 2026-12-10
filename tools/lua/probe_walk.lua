-- Line walker for text coverage (docs/re/flow.md §Text coverage). Logs `TEXT <key>` as probe_cover.lua does, and
-- forces the loaded EVE through its lines: DWELL frames after each new line shows, it sets the interpreter's script
-- pointer to the next op-85 start (TARGETS, from `tools/cover.py targets`) whose bank string's key is unseen, so
-- the next op run is that line, whatever branch the script was on. STALL frames with no new line: jump anyway.
--   --var "TARGETS='work/qa/cover/targets.txt'" [--var DWELL=8] [--var STALL=400]
-- Log: `WALK <file> <i>/<n> f<frame>` per jump, `WALKFILE <file>` when a file is recognised, `WALKEND <file>`.
local M = PCSX.getMemPtr()
local function u8(a) return M[a % 0x200000] end
local function u32(a) return u8(a) + u8(a + 1) * 256 + u8(a + 2) * 65536 + u8(a + 3) * 16777216 end
local function w32(a, v)
  for i = 0, 3 do M[(a + i) % 0x200000] = math.floor(v / 256 ^ i) % 256 end
end
local DW, ST = tonumber(DWELL or 8), tonumber(STALL or 400)

-- targets: sig -> list of {name, offs}
local files, cur = {}, nil
for line in io.lines(TARGETS) do
  local s, name = line:match("^F (%x+) (%S+)")
  if s then
    cur = {name = name, offs = {}}
    local k = tonumber(s, 16)
    files[k] = files[k] or {}
    table.insert(files[k], cur)
  elseif line ~= "" then
    table.insert(cur.offs, tonumber(line, 16))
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

local INT = {{state = 0x8002D48C, buf = 0x8002D4A4}, {state = 0x8002E464, buf = 0x8002E47C}}
local seen, FRAME = {}, 0
for _, it in ipairs(INT) do it.last, it.sig, it.file, it.idx, it.due, it.quiet = nil, nil, nil, 0, nil, 0 end

local function pick(base, s)
  for _, c in ipairs(files[s] or {}) do
    local ok = true
    for _, o in ipairs(c.offs) do
      if u8(base + o) ~= 0x85 or u8(base + o + 1) ~= 0x1F or u8(base + o + 4) ~= 0 then ok = false; break end
    end
    if ok then return c end
  end
end

local function jump(it, base)
  local f = it.file
  while it.idx < #f.offs do
    it.idx = it.idx + 1
    local o = f.offs[it.idx]
    local k = key(base + (u8(base + o + 2) + u8(base + o + 3) * 256) * 2)
    if not seen[k] then
      w32(it.state, base + o)
      L.log(string.format("WALK %s %d/%d f%d", f.name, it.idx, #f.offs, FRAME))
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
        if it.file then L.log(string.format("WALKFILE %s f%d", it.file.name, FRAME))
        elseif files[s] then L.log(string.format("WALKSIG %08X %08X f%d: sig known, targets differ", base, s, FRAME))
        elseif DEBUG then L.log(string.format("WALKSIG %08X %08X f%d", base, s, FRAME)) end
      elseif not it.file and files[s] and FRAME % 30 == 0 then
        it.file = pick(base, s)   -- the head arrives first: the rest of the file may still be loading
        if it.file then L.log(string.format("WALKFILE %s f%d", it.file.name, FRAME)) end
      end
      local h, n = key(it.buf)
      if n > 0 and h ~= it.last then
        it.last, it.quiet = h, 0
        if not seen[h] then
          seen[h] = true
          L.log(string.format("TEXT %08X f%d", h, FRAME))
        end
        it.due = FRAME + DW
      else
        it.quiet = it.quiet + 1
      end
      if it.file and not it.ended and ((it.due and FRAME == it.due) or (it.idx > 0 and it.quiet > 0 and it.quiet % ST == 0)) then
        jump(it, base)
      end
    end
  end
end)
