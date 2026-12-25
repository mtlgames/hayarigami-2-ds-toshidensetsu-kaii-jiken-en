-- Debug warp: from a cold boot, land on any scene or menu. Notes: docs/re/debug.md.
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='ep0_10001'" --frames 2800
--   SCENE = "<file>_<label>" (op ep0-ep3 kagome kogure yuuka domyouji new sukima) or a name in MENUS below.
--   VIEW  = "<file>:<hex offset of a 0003 message command>,..."  string viewer: shoots v<NNNN>.png for each message
--           (all one file per run). Pass SCENE as a label of that file.
--   AFTER = "keys:frames;..." pressed once the scene is up. NODES = 1: every story flag reads as set, so
--   a logic diagram is complete (run with --debugger: the JIT may keep the old code).
--   scene_states.py passes SCENE_FLAG=0 SCENE_VAL=1: the proof is virtual (address 0), see proof() below.
--   With no SCENE (save cases) the proof is "a script is running".
-- No exec hooks: the headless fork's JIT misses them. The warp patches the New Game code in RAM instead.

local FILES = { op = 0, ep0 = 1, ep1 = 2, ep2 = 3, ep3 = 4, kagome = 5, kogure = 6, yuuka = 7,
                domyouji = 8, new = 9, sukima = 10 }
local PATCH_LOAD, PATCH_BITS, PATCH_LABEL = 0x2039418, 0x2039430, 0x2039444  -- prologue menu handler
local STATE = 0x2079884          -- game state (= save slot); +0x2c4 current label id
local CTX = 0x207b220            -- script context 0: +8 label id, +0xc label offset, +0x14 pc from there
local SCRIPT = 0x207b21c         -- pointer to the loaded script file
local GET_FLAG = 0x200ae5c       -- r0 = story flag id -> 0 or 1; a logic diagram shows what its flags unlock
local BREAK = { 0xff, 6, 0xcc, 0, 1, 3, 0xff, 4, 4, 0 }  -- wait and new page, message end

-- Menus. Each: base, then "keys:frames;" steps. base "boot": title idle; "title": the title menu is up;
-- "game": inside ep0_10001 with a message box waiting.
local MENUS = {
  title            = { base = "boot",  route = "-:600" },
  title_menu       = { base = "title", route = "-:100" },
  title_newgame    = { base = "title", route = "a:6;-:400" },
  title_load       = { base = "title", route = "t192,43:10;-:60;a:10;-:400" },
  title_option     = { base = "title", route = "t63,145:10;-:60;a:10;-:400" },
  title_sound      = { base = "title", route = "t192,145:10;-:60;a:10;-:400" },
  title_sound_play = { base = "title", route = "t192,145:10;-:60;a:10;-:300;a:10;-:300" },
  menu             = { base = "game",  route = "x:6;-:120" },
  menu_save        = { base = "game",  route = "start:6;-:300" },
  menu_save_ask    = { base = "game",  route = "start:6;-:200;a:6;-:200" },
  menu_saved       = { base = "game",  route = "start:6;-:200;a:6;-:120;left:6;-:20;a:6;-:400" },
  menu_load        = { base = "game",  route = "select:6;-:300" },
  menu_delete      = { base = "game",  route = "x:6;-:90;t48,47:10;-:60;a:12;-:300" },
  menu_option      = { base = "game",  route = "x:6;-:90;t48,79:10;-:60;a:12;-:300" },
  menu_select      = { base = "game",  route = "x:6;-:90;t48,95:10;-:60;a:12;-:120;left:8;-:30;a:8;-:400" },
  menu_tree        = { base = "game",  route = "x:6;-:90;t156,47:10;-:40;a:6;-:300" },
  menu_db          = { base = "game",  route = "x:6;-:90;t156,63:10;-:40;a:6;-:300" },
  menu_db_entry    = { base = "game",  route = "x:6;-:90;t156,63:10;-:40;a:6;-:200;down:6;-:30;a:6;-:60;t184,90:8;-:60;a:6;-:300" },
  menu_name        = { base = "game",  route = "x:6;-:90;t156,79:10;-:40;a:6;-:300" },
  menu_title_ask   = { base = "game",  route = "x:6;-:90;t156,95:10;-:60;a:12;-:200" },
  shortcut         = { base = "game",  route = "y:6;-:120" },
  backlog          = { base = "game",  route = "a:6;-:150;a:6;-:150;r:8;-:300" },
}

local function file_label(name)
  local f, l = (name or ""):match("^(%a+%d?)_(%d+)$")
  if f and FILES[f] then return FILES[f], tonumber(l) end
end

local menu = SCENE and MENUS[SCENE]
local wfile, wlabel = file_label(menu and menu.base == "game" and "ep0_10001" or SCENE)
local scene = (SCENE ~= "" and SCENE) or nil
if scene and not menu and not wfile then error("warp.lua: no scene " .. scene) end

local queued = 0
local function press(keys, n) L.press(keys, n); queued = queued + n end
local function queue(spec)
  for keys, n in spec:gmatch("([^:;]+):(%d+)") do press(keys, tonumber(n)) end
end
if scene then
  local base = menu and menu.base or "game"
  if base ~= "boot" then queue("-:900;a:6;-:400") end  -- the title ignores input before about frame 1300
  if base == "game" then queue("a:6;-:400;a:6;-:600") end  -- New Game, then the prologue (patched to our file)
  if menu then queue(menu.route) end
  if AFTER then queue(AFTER) end
end

local views = {}
for f, o in (VIEW or ""):gmatch("(%a+%d?):(%x+)") do
  assert(FILES[f] == wfile, "warp.lua: VIEW file differs from SCENE's")
  views[#views + 1] = tonumber(o, 16)
end
local VIEW_START, VIEW_STEP = 2600, 240
if #views > 0 then
  press("-", VIEW_START - queued)
  -- two presses per message: the first ends the box's current wait, the second the written page break
  for _ = 1, #views do press("a", 8); press("-", 30); press("a", 8); press("-", VIEW_STEP - 46) end
end

local reached, arrived, noded = false, 0, false
local function proof()
  if menu then return reached and L.route_done() end
  return reached
end

local last
L.on_frame(function(n)
  if wfile and n == 100 then
    memory.writedword(PATCH_LOAD, 0xE3A00000 + wfile)       -- mov r0, #file
    memory.writedword(PATCH_BITS, 0xE3A00000 + wfile + 1)   -- mov r0, #file+1 (state bits 9..12)
    memory.writedword(PATCH_LABEL, 0xE59402C4)              -- ldr r0, [r4, #0x2c4]
  end
  if wfile and not reached then
    if n >= 100 then memory.writedword(STATE + 0x2c4, wlabel) end
    if memory.readdword(CTX + 8) == wlabel then
      reached, arrived = true, n
      -- each file's first chapter clears the logic diagram and loads its own (07DC, 07D8 file+1); a warp past it
      -- must do the same or the diagram screens load a file that does not exist and hang
      if wfile >= 1 and wfile <= 7 and wlabel % 10000 ~= 1 then
        local at = memory.readdword(CTX + 0xc) - 12
        local base = memory.readdword(SCRIPT)
        for j, b in ipairs({ 0xff, 4, 0xdc, 7, 0xff, 6, 0xd8, 7, wfile + 1, 0, 0, 0 }) do
          memory.writebyte(base + at + j - 1, b)
        end
        memory.writedword(CTX + 0xc, at)
        memory.writedword(CTX + 0x14, 0)
      end
      L.log("WARP " .. scene .. " frame " .. n)
    end
  elseif not wfile then
    reached = menu ~= nil or (not scene and memory.readdword(CTX + 8) ~= 0)
  end
  if NODES and reached and not noded and n >= arrived + 10 then
    noded = true
    memory.writedword(GET_FLAG, 0xE3A00001)      -- mov r0, #1
    memory.writedword(GET_FLAG + 4, 0xE12FFF1E)  -- bx lr
  end
  -- string viewer: write a page break just before the message in the loaded script and aim the context at it
  local k = n - VIEW_START
  local i = math.floor(k / VIEW_STEP) + 1
  if k >= 0 and views[i] and k % VIEW_STEP == 0 then
    local at = views[i] - #BREAK
    local base = memory.readdword(SCRIPT)
    for j, b in ipairs(BREAK) do memory.writebyte(base + at + j - 1, b) end
    memory.writedword(CTX + 0xc, at)
    memory.writedword(CTX + 0x14, 0)
  elseif k > 0 and views[i] and k % VIEW_STEP == VIEW_STEP - 5 then
    L.shot(string.format("v%04d.png", i))
    L.log(string.format("VIEW %d %x", i, views[i]))
  end
  if SCENE_FLAG then
    local ok = proof()
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (scene or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
