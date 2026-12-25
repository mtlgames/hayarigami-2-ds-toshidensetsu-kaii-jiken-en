-- Slowdown check: logs the emulator's lag-frame count every 100 frames. Add it after warp.lua (--script twice) and
-- compare a build with the dump on the same scene: LAG lines in log.txt.
L.on_frame(function(n)
  if n % 100 == 0 and emu.lagcount then L.log(string.format("LAG %d %d", n, emu.lagcount())) end
end)
