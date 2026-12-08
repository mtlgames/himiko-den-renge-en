-- Dump main RAM at chosen frames: --var "DUMPS='12000,12100'" writes ram_<frame>.bin into the run dir.
-- Frames may be relative to the press start of tools/debug/warp.lua: "p30,p90" (PSTART + n).
local want = {}
for item in string.gmatch(DUMPS or "", "[^,]+") do want[#want + 1] = item end
local done = {}
L.on_frame(function(n)
  for i, w in ipairs(want) do
    if not done[i] then
      local rel = w:match("^p(%d+)$")
      local at = rel and (PSTART and PSTART + tonumber(rel)) or (not rel and tonumber(w))
      if at and n == at then
        L.dump_ram(string.format("ram_%s.bin", w))
        L.log(string.format("dump f%d %s", n, w))
        done[i] = true
      end
    end
  end
end)
