-- Setup check: proves a --script probe runs and its L.log lands in log.txt.
local n = 0
L.on_frame(function()
  n = n + 1
  if n == 60 then L.log("probe hello at frame 60") end
end)
