-- Warp: cold boot -> title -> New Game, then swap the EVE script EVENT.BIN loads for the one named by EVE.
-- Usage (normally through tools/debug/warp.py, which reads tools/debug/scenes.tsv):
--   emu.py "<cue of disc DISC+1>" --out D --route tools/routes/newgame.txt --script tools/debug/warp.lua
--     --var "EVE='N0'" --var DISC=1 [--var MODE=0] [--var "POKE='0x80085E60=1,...'"]
-- Globals (docs/re/flow.md): s16 0x800608E0 next overlay (0 EVENT, 1 ZMAP, 3 TACT, 4 KAKU, 6 OPENING, 7 STAFF),
-- s8 0x800608AC disc in the drive (0-2), u8 0x80060118 disc/EVENT folder the story needs, u8 0x80060119 EVENT.BIN
-- mode, char[] 0x80085D80 EVE name ("\A_00.EVE").
-- Discs 2-3 boot to a load-game screen (OPENING tests 0x800608AC != 0), so on those the drive id is held at 0 while
-- OPENING runs, then set back to DISC when New Game hands over to EVENT.BIN: the files then load from this disc.
local M = PCSX.getMemPtr()
local function u8(a) return M[a % 0x200000] end
local function w8(a, v) M[a % 0x200000] = v end
local function s16(a) local v = u8(a) + u8(a + 1) * 256; if v >= 0x8000 then v = v - 0x10000 end; return v end
local function cstr(a, n)
  local t = {}
  for i = 0, (n or 16) - 1 do local c = u8(a + i); if c == 0 then break end; t[#t + 1] = string.char(c) end
  return table.concat(t)
end
local function wstr(a, s)
  for i = 1, #s do w8(a + i - 1, s:byte(i)) end
  w8(a + #s, 0)
end
-- POKE: comma list of "0xADDR=V" (byte) and "vB.I=V" (EVE variable bank B index I, s16 at 0x80085E60+B*0x200+I*2;
-- bank B is token 0x11+B in the bytecode, docs/re/flow.md). "s0xOFF=HEX" items patch the loaded EVE script
-- instead (bytes HEX at file offset OFF, applied on the frame the load proof holds, before the first op runs): e.g.
-- "s0x1A=080808" turns E_00's first section call into nops (spokes below; pokes skips them).
local function pokes(spec)
  for item in string.gmatch(spec or "", "[^,]+") do
    local a, v = item:match("^%s*(0x%x+)=(%-?%d+)%s*$")
    if item:match("^%s*s") then
      -- script patch: spokes()
    elseif a then
      w8(tonumber(a), tonumber(v) % 256)
    else
      local b, i, x = item:match("^%s*v(%d+)%.(%d+)=(%-?%d+)%s*$")
      if not b then error("bad POKE item: " .. item) end
      local addr = 0x80085E60 + tonumber(b) * 0x200 + tonumber(i) * 2
      local val = tonumber(x) % 65536
      w8(addr, val % 256); w8(addr + 1, math.floor(val / 256))
    end
  end
end

local f, prev, done = 0, nil, false
-- The "s0xOFF=HEX" POKE items, written into the script at BASE: EVENT.BIN's buffer on the load proof, or ZMAP's
-- when ZMAP loads a ZMAP-run script itself (ZMAP1 on disc 1).
local function spokes(base)
  for item in string.gmatch(POKE or "", "[^,]+") do
    local off, hex = item:match("^%s*s(0x%x+)=(%x+)%s*$")
    if off then
      for i = 0, #hex / 2 - 1 do
        w8(base + tonumber(off) + i, tonumber(hex:sub(2 * i + 1, 2 * i + 2), 16))
      end
      L.log(string.format("script patch f%d +%s=%s (op pointer %08X)", f, off, hex,
        u8(0x8002D48C) + u8(0x8002D48D) * 256 + u8(0x8002D48E) * 65536 + u8(0x8002D48F) * 16777216))
    end
  end
end
WARPED = false   -- other hook scripts can test this
-- LOADGAME: no warp; the route loads a save from the card (tools/routes/loadgame.txt). Proof of the load: once
-- OPENING hands over, every EXPECT item ("vB.I=V" or "0xADDR=V", as POKE) holds in RAM, so the edited save
-- (tools/debug/save.py) was accepted and copied in, not refused as corrupt.
local function holds(spec)
  for item in string.gmatch(spec or "", "[^,]+") do
    local a, v = item:match("^%s*(0x%x+)=(%-?%d+)%s*$")
    if a then
      if u8(tonumber(a)) ~= tonumber(v) % 256 then return false end
    else
      local b, i, x = item:match("^%s*v(%d+)%.(%d+)=(%-?%d+)%s*$")
      if not b then error("bad EXPECT item: " .. item) end
      local addr = 0x80085E60 + tonumber(b) * 0x200 + tonumber(i) * 2
      if u8(addr) + u8(addr + 1) * 256 ~= tonumber(x) % 65536 then return false end
    end
  end
  return true
end
if LOADGAME or TITLEAT then done = true end
L.on_frame(function()
  f = f + 1
  local ovl = s16(0x800608E0)
  if LOADGAME and not LOADED and prev == 6 and ovl ~= 6 then HANDOVER = f end
  if LOADGAME and not LOADED and HANDOVER and holds(EXPECT) then
    LOADED = f
    WARPED = HANDOVER
    L.log(string.format("warp f%d (save loaded, overlay %d)", HANDOVER, ovl))
    L.log(string.format("loaded f%d expect %s", f, EXPECT or ""))
    if PRESS then MASH = 0 end  -- menu scenes: PRESS drives the menu from its first screen
  end
  -- TITLEAT: title scenes (no warp). Ready once OPENING (overlay 6) runs at frame TITLEAT (the logo is up by then
  -- on tools/routes/title.txt); the PRESS route then drives the title menu.
  if TITLEAT and not LOADED and f >= TITLEAT and ovl == 6 then
    LOADED = f
    WARPED = f
    L.log(string.format("warp f%d (title)", f))
    L.log(string.format("loaded f%d title", f))
  end
  if not done and ovl == 6 and DISC and DISC > 0 then w8(0x800608AC, 0) end
  if not done and prev == 6 and ovl == 0 then
    -- OPENING just chose New Game: EVENT.BIN is about to load and reads these on entry.
    if EVE then wstr(0x80085D80, "\\" .. EVE .. ".EVE") end
    if DISC then w8(0x80060118, DISC); w8(0x800608AC, DISC) end
    if MODE then w8(0x80060119, MODE) end
    if OVL then w8(0x800608E0, OVL % 256); w8(0x800608E1, 0) end
    pokes(POKE)
    done = true
    WARPED = f
    L.log(string.format("warp f%d -> disc=%d mode=%d name=%s", f, u8(0x80060118), u8(0x80060119), cstr(0x80085D80)))
  end
  -- Proof the script loaded: EVENT.BIN's script buffer (pointer at 0x800BAE88) starts with the file's bytes (HEAD,
  -- hex of the first 16, from warp.py).
  if done and HEAD and not LOADED then
    local p = u8(0x800BAE88) + u8(0x800BAE89) * 256 + u8(0x800BAE8A) * 65536
    if u8(0x800BAE8B) == 0x80 then
      local t = {}
      for i = 0, #HEAD / 2 - 1 do t[#t + 1] = string.format("%02X", u8(0x80000000 + p + i)) end
      if table.concat(t) == HEAD then
        LOADED = f
        L.log(string.format("loaded f%d %s", f, EVE or ""))
        spokes(0x80000000 + p)
      end
    end
  end
  if done and OVLHEAD and not LOADED then
    -- overlay warps: proof is the overlay's code at its entry point (OVLHEAD / OVLHEAD_AT from warp.py)
    local t = {}
    for i = 0, #OVLHEAD / 2 - 1 do t[#t + 1] = string.format("%02X", u8(OVLHEAD_AT + i)) end
    if table.concat(t) == OVLHEAD then LOADED = f; L.log(string.format("loaded f%d ovl %d", f, OVL or -1)) end
  end
  -- Scripts ZMAP.BIN runs itself (B_, C_, FIE_C_, TANSAKU): once the world map is idle (state word 0x800C8AE8 == 3
  -- for 30 frames; disc 3 first shows a card, state 0x17, that the mash dismisses), copy the file (ZFILE, host
  -- path) into ZMAP's script buffer and set the state its own loader sets after reading the file (ZMAP 0x8009D10C
  -- battle event, 0x8009F040 field talk; docs/re/flow.md).
  if ZFILE and LOADED and not ZDONE then
    local st = u8(0x800C8AE8) + u8(0x800C8AE9) * 256
    if st == 3 then IDLE = IDLE or f else IDLE = nil end
    -- ZMAP may load the file itself (disc 1 runs EVENT0/ZMAP1, the prologue on the map, at once and never goes
    -- idle): then the buffer already starts with the file's bytes and there is nothing to inject.
    if not ZHEAD then
      local fh = assert(io.open(ZFILE, "rb")); ZHEAD = fh:read(64); fh:close()
    end
    local b = u8(0x800D190C) + u8(0x800D190D) * 256 + u8(0x800D190E) * 65536 + 0x80000000
    if u8(0x800D190F) == 0x80 then
      local same = true
      for i = 1, #ZHEAD do if u8(b + i - 1) ~= ZHEAD:byte(i) then same = false; break end end
      if same then
        ZDONE = f
        L.log(string.format("zmap script f%d loaded by ZMAP itself -> %08X", f, b))
        spokes(b)
      end
    end
  end
  if ZFILE and LOADED and not ZDONE and IDLE and f >= IDLE + 30 then
    local fh = assert(io.open(ZFILE, "rb")); local data = fh:read("*a"); fh:close()
    local buf = u8(0x800D190C) + u8(0x800D190D) * 256 + u8(0x800D190E) * 65536 + 0x80000000
    for i = 1, #data do w8(buf + i - 1, data:byte(i)) end
    spokes(buf)
    pokes(POKE)  -- again: ZMAP's own init may have reset variables since the warp
    local function w32(a, v) for i = 0, 3 do w8(a + i, math.floor(v / 256 ^ i) % 256) end end
    if ZKIND == 2 then           -- FIE_C_nn (field talk), ZIDX = nn
      w8(0x800D121F, ZIDX or 1); w8(0x800C8AF4, 0); w8(0x800C8AF5, 0)
      w32(0x800C8AE8, 8); w8(0x800D121E, 2); w32(0x800C8AF0, 3)
    else                         -- B_nn / C_nn (battle event)
      w8(0x800BE21F, 1); w32(0x800C8AE8, 8); w8(0x80086460, 1); w8(0x80086461, 0)
      w8(0x800D121E, 1); w32(0x800C8AF0, 1); w32(0x800C8AEC, 0xD)
    end
    ZDONE = f
    L.log(string.format("zmap script f%d %d bytes -> %08X kind %d", f, #data, buf, ZKIND or 1))
  end
  -- PRESS: a route ("FRAMES KEYS;FRAMES KEYS;...") played once the scene is ready: ZMAP idle 30 frames (state 3)
  -- for map scenes, else PRESS_AT frames (default 300) after the load proof. The mash stops then, and a shot
  -- p<NN>.png is taken at the end of each step, so menu scenes show every screen they open.
  if PRESS and LOADED and not PSTART then
    local ready
    if PRESS_WHEN then
      -- PRESS_WHEN: items as EXPECT ("0xADDR=V" bytes, "vB.I=V"), held 30 frames, e.g. ZMAP's prompt index
      -- 0x800D0AE8 (docs/re/flow.md) when a tutorial step waits for input.
      if holds(PRESS_WHEN) then PWHEN = PWHEN or f else PWHEN = nil end
      ready = PWHEN and f >= PWHEN + 30
    elseif OVL == 1 and not ZFILE then
      local st = u8(0x800C8AE8) + u8(0x800C8AE9) * 256
      if st == 3 then PIDLE = PIDLE or f else PIDLE = nil end
      ready = PIDLE and f >= PIDLE + 30
    else
      ready = (ZFILE and ZDONE and f >= ZDONE + (PRESS_AT or 300)) or (not ZFILE and f >= LOADED + (PRESS_AT or 300))
    end
    if ready then
      PSTART = f
      MASH = 0
      PSTEPS = {}
      for step in string.gmatch(PRESS, "[^;]+") do
        local plus, cond = step:match("^%s*@(%+?)(%S+)%s*$")
        local hold = step:match("^%s*!(%S+)%s*$")
        local once = step:match("^%s*%*(%S+)%s*$")
        local n, keys = step:match("^%s*(%d+)%s+(%S+)%s*$")
        if not (cond or n or hold or once) then error("bad PRESS step: " .. step) end
        PSTEPS[#PSTEPS + 1] = (hold and { hold = hold }) or (once and { hold = once, once = true })
          or (cond and { cond = cond, mash = plus == "+" }) or { n = tonumber(n), keys = keys }
      end
      PI, PNEXT = 0, f
      L.log(string.format("press f%d %d steps", f, #PSTEPS))
    end
  end
  -- PRESS steps run one after another: "N KEYS" holds KEYS N frames (shot pNN.png at its end); "@COND" (items as
  -- EXPECT, joined by commas) waits until COND has held 30 frames, so a route can wait for the next prompt of a
  -- tutorial instead of guessing its frame (shot pNN.png when it fires; log "press wait"); "@+COND" also presses
  -- circle every 40 frames until COND holds. "!ITEMS" (items as POKE, bytes only) pokes ITEMS on every frame from
  -- then to the end of the run and goes straight on: e.g. a battle general's item/spell bytes, which ZMAP fills
  -- in when the battle starts and TACT copies into its unit on load (docs/re/flow.md, real battles).
  -- "*ITEMS" pokes ITEMS once, on the frame the step is reached (e.g. enemy unit HP in a running battle).
  if HOLDP then pokes(HOLDP) end
  if PSTEPS and PNEXT and f >= PNEXT then
    if PI > 0 and PSTEPS[PI].n then L.shot(string.format("p%02d.png", PI)) end
    local s = PSTEPS[PI + 1]
    while s and s.hold do
      if not s.once then HOLDP = HOLDP and (HOLDP .. "," .. s.hold) or s.hold end
      pokes(s.hold)
      L.log(string.format("press %s f%d %s", s.once and "poke" or "hold", f, s.hold))
      PI = PI + 1; s = PSTEPS[PI + 1]
    end
    if not s then
      L.log(string.format("press done f%d", f)); PNEXT = nil
    elseif s.cond then
      if holds(s.cond) then PCOND = PCOND or f else PCOND = nil end
      -- "@+COND": press circle every 40 frames while COND does not hold (talk between two prompts)
      if s.mash and not PCOND and L.route_done() and (f - PNEXT) % 40 == 0 then L.press("circle", 6) end
      if PCOND and f >= PCOND + 30 then
        PI = PI + 1; PCOND = nil
        L.shot(string.format("p%02d.png", PI))
        L.log(string.format("press wait f%d step %d %s (zmap prompt %d)", f, PI, s.cond, u8(0x800D0AE8)))
      end
    else
      PI = PI + 1
      L.press(s.keys, s.n)
      PNEXT = f + s.n
    end
  end
  prev = ovl
end)
