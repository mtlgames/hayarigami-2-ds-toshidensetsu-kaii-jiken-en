-- Debug warp: from a cold boot, land on any scene or menu. Notes: docs/re/debug.md.
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='ep0_10001'" --frames 2800
--   SCENE = "<file>_<label>" (op ep0-ep3 kagome kogure yuuka domyouji new sukima) or a name in MENUS below.
--   VIEW  = "<file>:<hex offset of a 0003 message command>-<hex offset of its 0004>,..."  ("?" after a message with
--           choices)  string viewer: shoots
--           v<NNNN>.png for each message (all one file per run). Pass SCENE as a label of that file and a high --frames:
--           the run ends after the last view, or after one that is not done in VIEW_LIMIT frames ("LATE" in log.txt).
--   AFTER = "keys:frames;..." pressed once the scene is up; "!name:0" in it shoots name.png there (DUMP = 1: and saves
--   the RAM as name.bin, for ramsearch.py). NODES = 1: every story flag reads as set, so a logic diagram is complete (run
--   with --debugger: the JIT may keep the old code). BOARD = 2..8: which logic diagram a file's board scene opens.
--   NAMES = "Surname,Given" (at most 8 letters each): the player's name. VIEW_SPEED = 0: the viewer's text is not typed
--   out but drawn at once (30 frames a page, not 110; the pictures are the same but for the ripple behind a keyword).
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
local BREAK = {  -- wait and new page, message end; text speed and text colour back to normal (title cards change both)
  0xff, 6, 0xcc, 0, 1, 3, 0, 0, 0xff, 4, 4, 0, 0xff, 6, 0xcf, 0, VIEW_SPEED or 2, 0, 0, 0,
  0xff, 12, 0xd8, 0, 0x80, 0x80, 0x80, 0x80, 0, 0, 0, 0 }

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
local marks, lastMark = {}, nil  -- "!name:0" in AFTER: a shot name.png at that point; the run ends after the last one
local function queue(spec)
  for keys, n in spec:gmatch("([^:;]+):(%d+)") do
    if keys:sub(1, 1) == "!" then
      marks[queued], lastMark = keys:sub(2), queued
    else
      press(keys, tonumber(n))
    end
  end
end
if scene then
  local base = menu and menu.base or "game"
  if base ~= "boot" then queue("-:900;a:6;-:400") end  -- the title ignores input before about frame 1300
  if base == "game" then queue("a:6;-:400;a:6;-:600") end  -- New Game, then the prologue (patched to our file)
  if menu then queue(menu.route) end
  if AFTER then queue(AFTER) end
end

-- String viewer. The first word of the context tells what it does: 2 = timed wait, 4 = typing, 0x100 = the box waits
-- for A. So A is pressed at each wait before the page's end, and the shot is taken when the page is done.
local VIEW_START, VIEW_LIMIT, LEAD = 2600, 1500, 12
local views, view, viewStart, tap, done = {}, 1, VIEW_START, 0, nil
for f, o, stop, choice in (VIEW or ""):gmatch("(%a+%d?):(%x+)%-(%x+)(%??)") do
  assert(FILES[f] == wfile, "warp.lua: VIEW file differs from SCENE's")
  views[#views + 1] = { at = tonumber(o, 16), stop = tonumber(stop, 16), choice = choice == "?" }
end
if #views > 0 then
  L.on_before(function() if tap > 0 then joypad.set({ A = true }) end end)
end

-- Aim the context at a page break written just before the message in the loaded script. The message end gets a wait of
-- its own: some messages have none, and the script would run on into effects that hide the boxes after it.
local saved = {}
local function patch(at, bytes)
  for j, b in ipairs(bytes) do
    saved[#saved + 1] = { at + j - 1, memory.readbyte(at + j - 1) }
    memory.writebyte(at + j - 1, b)
  end
end
local function aim(v)
  local base = memory.readdword(SCRIPT)
  for i = #saved, 1, -1 do memory.writebyte(saved[i][1], saved[i][2]) end
  saved = {}
  patch(base + v.at - #BREAK, BREAK)
  local wait = { 0xff, 6, 0xcc, 0, 1, 3, 0, 0, 0xff, 4, 4, 0 }
  if v.choice then  -- the menu stays up until the script asks for the answer (0072 ... 0073)
    wait = { 0xff, 4, 4, 0, 0xff, 10, 0x72, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0xff, 4, 0x73, 0,
             0xff, 6, 0xcc, 0, 1, 3, 0, 0, 0xff, 4, 4, 0 }
  end
  patch(base + v.stop, wait)
  memory.writedword(CTX + 0xc, v.at - #BREAK)
  memory.writedword(CTX + 0x14, 0)
end

local function step_view(n)
  local v = views[view]
  if not v or n < viewStart then return end
  tap = tap - 1
  local state = memory.readdword(CTX)
  if n == viewStart then
    if AND(state, 0xff) == 8 then  -- the view before is a choice: take it, or its menu stays
      if tap < -5 then tap = 4 end
      viewStart = n + 1
      return
    end
    aim(v)
    if AND(state, 0xff) == 7 then tap = 4  -- ends the wait of the message before
    else memory.writedword(CTX, 1) end  -- 1: run commands
    return
  end
  local pc = memory.readdword(CTX + 0xc) + memory.readdword(CTX + 0x14) + 3  -- the padding is skipped later
  local waiting = AND(state, 0x100) ~= 0
  local late = n - viewStart > VIEW_LIMIT
  if done then
    if n < done then return end
    L.shot(string.format("v%04d.png", view))
    L.log(string.format("%s %d %x state %x pc %x", v.late and "LATE" or "VIEW", view, v.at, state, pc))
    view, viewStart, done = view + 1, n + 2, nil
    if v.late or view > #views then L.stop() end  -- a stuck box spoils the views after it
  elseif late or pc >= v.stop and AND(state, 6) == 0 or pc >= v.stop and waiting then
    v.late, done = late, n + (AND(state, 8) ~= 0 and 80 or 10)  -- choices slide in
  elseif waiting and tap < -5 then
    tap = 4
  end
end

-- Picture viewer: PICS = "ci4000@16@88,bg1190@0@0,..." (name, x, y) is turned into a script of the game's own commands
-- (load, place, light up, wait, clear), written over the loaded scene, and each picture is shot as <name>.png while its
-- wait runs.
local pics, picAt, picSince = {}, 1, nil
for kind, id, x, y in (PICS or ""):gmatch("(%a%a)(%d%d%d%d)@(-?%d+)@(-?%d+)") do
  pics[#pics + 1] = { kind = kind, id = tonumber(id), x = tonumber(x) % 65536, y = tonumber(y) % 65536 }
end
local function start_pics()
  local code = {}
  local function op(...)  -- opcode, then its argument bytes
    local a = { ... }
    code[#code + 1], code[#code + 2], code[#code + 3], code[#code + 4] = 0xff, #a + 3, a[1] % 256, math.floor(a[1] / 256)
    for i = 2, #a do code[#code + 1] = a[i] end
    while #code % 4 > 0 do code[#code + 1] = 0 end
  end
  for i = #BREAK - 11, #BREAK do code[#code + 1] = BREAK[i] end
  op(0x0004)
  for _, p in ipairs(pics) do
    local lo, hi = p.id % 256, math.floor(p.id / 256)
    if p.kind == "ci" then
      op(0x0899, lo, hi, 5, 0); op(0x089a)
      op(0x089b, p.x % 256, math.floor(p.x / 256), p.y % 256, math.floor(p.y / 256), 0xe0, 0x2e, 0, 0, 5, 0)
      op(0x089c, 0x80, 0x80, 0x80, 0x80, 0, 0, 5, 0)
    else
      op(0x0191, lo, hi, 0, 0); op(0x0192, 0, 0)
      op(0x0193, 0x80, 0x80, 0x80, 0x80, 0, 0, 0, 0)
    end
    op(0x02bd, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0)
    p.at = #code
    op(0x00c9, 40, 0)
    p.stop = #code
    if p.kind == "ci" then
      op(0x089c, 0x80, 0x80, 0x80, 0, 0, 0, 5, 0); op(0x08a6, 5, 0, 0, 0)
    end
  end
  op(0x00c9, 0xff, 0x7f)
  local at = memory.readdword(CTX + 0xc)
  local base = memory.readdword(SCRIPT) + at
  for i, b in ipairs(code) do memory.writebyte(base + i - 1, b) end
  memory.writedword(CTX + 0x14, 0)
end
local function step_pics(n)
  if n == VIEW_START then
    start_pics()
    memory.writedword(CTX, 1)
  end
  local p = pics[picAt]
  if n <= VIEW_START or not p then return end
  local pc = memory.readdword(CTX + 0x14)
  picSince = pc >= p.at and pc <= p.stop and (picSince or n) or nil
  if picSince and n - picSince >= 25 then
    L.shot(string.format("%s%04d.png", p.kind, p.id))
    L.log("PIC " .. p.kind .. p.id)
    picAt, picSince = picAt + 1, nil
    if picAt > #pics then L.stop() end
  end
end

-- Step file (menuqa.py): STEPS = its path, one step a line once AFTER is over: "<pokes>|<keys:frames;...>|<shot>", a poke
-- being <file><hex offset>=<hex bytes> written into the loaded Logic.dat (L), keyword.dat (K) or arm9 (A).
local LOADED = { L = 0x20f8134, K = 0x207acb8 }  -- pointers to the loaded files
local steps, stepAt, stepKeys = {}, 1, nil
if STEPS then
  for line in io.lines(STEPS) do
    local pokes, keys, name = line:match("^(.-)|(.-)|(.-)%s*$")
    steps[#steps + 1] = { pokes = pokes, keys = keys, name = name }
  end
end
local function step_menu(n)
  if n < queued then return end  -- pressing the keys of the step before
  local s = steps[stepAt]
  if stepKeys then
    if s.name ~= "" then L.shot(s.name .. ".png") end
    stepAt, stepKeys = stepAt + 1, nil
    s = steps[stepAt]
    if not s then L.stop() return end
  end
  for file, at, hex in s.pokes:gmatch("(%a)(%x+)=(%x+)") do
    local base = (LOADED[file] and memory.readdword(LOADED[file]) or 0x02000000) + tonumber(at, 16)
    for i = 1, #hex, 2 do memory.writebyte(base + (i - 1) / 2, tonumber(hex:sub(i, i + 1), 16)) end
  end
  stepKeys, queued = true, n + 1
  queue(s.keys)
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
      -- (BOARD=n: another file's diagram, so that the scene that opens one best shows them all)
      if wfile >= 1 and wfile <= 7 and wlabel % 10000 ~= 1 then
        local at = memory.readdword(CTX + 0xc) - 12
        local base = memory.readdword(SCRIPT)
        for j, b in ipairs({ 0xff, 4, 0xdc, 7, 0xff, 6, 0xd8, 7, tonumber(BOARD) or wfile + 1, 0, 0, 0 }) do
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
  if NAMES and reached then
    for i, name in ipairs({ NAMES:match("^(%w+),(%w+)$") }) do
      for j = 1, 9 do memory.writebyte(STATE + 0x204 + 0x20 * (i - 1) + j - 1, name:byte(j) or 0) end
    end
  end
  if NODES and reached and not noded and n >= arrived + 10 then
    noded = true
    -- all but flag 600, "a slot of the diagram is empty": with it set, a diagram can never be answered
    memory.writedword(GET_FLAG, 0xE3500F96)       -- cmp r0, #600
    memory.writedword(GET_FLAG + 4, 0x13A00001)   -- movne r0, #1
    memory.writedword(GET_FLAG + 8, 0x03A00000)   -- moveq r0, #0
    memory.writedword(GET_FLAG + 12, 0xE12FFF1E)  -- bx lr
  end
  if DUMP and marks[n + 1] then L.dump_ram(marks[n + 1] .. ".bin") end  -- with the shot it takes a frame too long
  if marks[n] then
    L.shot(marks[n] .. ".png")
    if n == lastMark then L.stop() end
  end
  if #steps > 0 then step_menu(n) end
  if #pics > 0 then step_pics(n) end
  -- draw only the frames before a shot: the rest of a long run costs a third of the time
  if lastMark then
    local near = false
    for ahead = 0, LEAD do near = near or marks[n + ahead] ~= nil end
    L.skip_render(not near)
  elseif #steps > 0 then
    L.skip_render(queued - n > LEAD)
  elseif #pics > 0 then
    L.skip_render(n < VIEW_START)
  end
  if #views > 0 then
    step_view(n)
    L.skip_render(done == nil and VIEW_SKIP ~= 0)
  end
  if SCENE_FLAG then
    local ok = proof()
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (scene or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
