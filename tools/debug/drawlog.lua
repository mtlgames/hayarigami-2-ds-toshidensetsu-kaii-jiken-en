-- Logs every different string the menu drawing routine gets, once: "DRAW <hex bytes>" (tools/textcov.py maps them to ids).
-- Needs --debugger: the JIT misses exec hooks. draw_string(r0 text object, r1 record, char *text at +8): asm/vwf.s.
local seen = {}
L.on_exec(0x020223B8, function()
  local at = memory.readdword(memory.getregister("arm9.r1") + 8)
  if at < 0x02000000 or at >= 0x02400000 then return end
  local hex = {}
  for i = 0, 63 do
    local b = memory.readbyte(at + i)
    if b == 0 then break end
    hex[#hex + 1] = string.format("%02x", b)
  end
  local s = table.concat(hex)
  if s ~= "" and not seen[s] then
    seen[s] = true
    L.log("DRAW " .. s)
  end
end)
