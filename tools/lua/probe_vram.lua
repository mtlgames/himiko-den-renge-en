-- Dump GPU VRAM (1024x512 16-bit) and main RAM at chosen frames: --var "DUMPS='17100,17130'" writes
-- vram_<frame>.vram.bin and ram_<frame>.bin into the run dir. Render with tools/vram_png.py.
local want = {}
for item in string.gmatch(DUMPS or "", "[^,]+") do want[#want + 1] = tonumber(item) end
local done = {}
L.on_frame(function(n)
  for i, w in ipairs(want) do
    if not done[i] and n == w then
      L.dump_ppu(string.format("vram_%d", w))
      L.dump_ram(string.format("ram_%d.bin", w))
      L.log(string.format("vram dump f%d", n))
      done[i] = true
    end
  end
end)
