-- Debug warp & string viewer for Onmyou Taisenki: Byakko Enbu (SLPS-20417, PS2).
-- Usage:
--   emu.py ROM --out DIR --script tools/debug/warp.lua --var "SCENE='main_menu'" --frames 1500 --sheet
--   emu.py ROM --out DIR --script tools/debug/warp.lua --var "VIEW_ID=10001" --frames 1300 --sheet
--   emu.py ROM --out DIR --script tools/debug/warp.lua --var "VIEW_IDS='10001,12001,20001,35001,50001'" --frames 1800
--   options (--var NAME=1): GOD (pin HP/timer), FAST (unlock all flags + max stats), LOG_TEXT (log TEXT <hex id>)
--
-- Scene manager (g_SceneManager = 0x668E60):
--   +0x04 (0x668E64): Scene* current
--   +0x08 (0x668E68): u32 current_scene_id   (0x00..0x12)
--   +0x0C (0x668E6C): u32 prev_scene_id
--   +0x10 (0x668E70): u32 next_scene_id
--   Scene* +0x04: u8 suspended (push); +0x05: u8 finished (exit to next_scene_id)
--
-- Sub-menu host (Scene 0x12):
--   0x628ED0: SubMenu* current; 0x628EE0: u32 current_sub_id; 0x53A240(sub_id): createSubMenu
--   Sub-menu IDs: 1=mms_move, 2=mms_status, 3=mms_in, 4=mms_card, 5=mms_change,
--                 7=mms_audio, 9=mms_adjust, 15(0x0F)=save, 16(0x10)=load
--
-- Event player (Scene 0x06):
--   0x625924: u32 event_table_index (0..233; 0x5E8D60 stride 0x38; 233 = 901:Credit)
--
-- ActionField (Scene 0x0A):
--   0x6250B8: s16 stage_id (1=01shin, 2=02gi__, 3=03tai_, 4=04last, 5=05open)
--   0x6250BC: s16 room_id  (1..7, 90=boss)
--
-- Global flags bitfield (0x683AA0, 0x500 bytes = 10,240 bits):
--   bit 0x0B (11): prologue cleared (Title -> Main Menu)
--   bit 0x15..0x1C (21..28): 8 playable shikigami unlocked
--   bit 0x18 (24): game cleared / extra unlocks

local function r8(a)  return pcsx2.read8(a)  end
local function r16(a) return pcsx2.read16(a) end
local function r32(a) return pcsx2.read32(a) end
local function w8(a, v)  pcsx2.write8(a, v)  end
local function w16(a, v) pcsx2.write16(a, v) end
local function w32(a, v) pcsx2.write32(a, v) end

local SM_CUR_PTR  = 0x668E64
local SM_CUR_ID   = 0x668E68
local SM_NEXT_ID  = 0x668E70
local SM_STACK    = 0x668E78
local SUB_CUR_ID  = 0x628EE0
local EVENT_IDX   = 0x625924
local AF_STAGE    = 0x6250B8
local AF_ROOM     = 0x6250BC
local FLAGS_BASE  = 0x683AA0
local CONT_STATE  = 0x6E4710  -- Scene 0x10 (0x6E4630) + 0xE0: state 10 calls 0x53A240 -> Scene 0x12
local VS_P1_CHAR  = 0x6A46A8
local VS_P2_CHAR  = 0x6A46AC
local VS_MODE     = 0x6254A8  -- 1 = 1P vs COM, 0 = 1P vs 2P
local VS_STAGE    = 0x6254AC  -- 1..5 (0 = random)
local GAME_MODE   = 0x629168
local PAUSE_MODE  = 0x629BA0
local MG_CUR_ID   = 0x697B54
local EYETOY_PTR  = 0x6296A8  -- non-zero while EyeToy camera mode active (0x55D520)

local function set_flag(bit)
  local a = FLAGS_BASE + (bit >> 3)
  w8(a, r8(a) | (1 << (bit & 7)))
end

local function unlock_all()
  -- Prologue cleared, all stages/chapters, all 8 shikigami, all cards, all special moves
  set_flag(0x0B)
  for b = 0x00, 0x60 do set_flag(b) end
  for ch = 0, 7 do
    set_flag(0x15 + ch)
    for m = 0, 19 do set_flag(0x44C + ch * 0x64 + m) end
  end
  -- Unlock cards (bits 0x100..0x240)
  for b = 0x100, 0x240 do set_flag(b) end
end

local pending_scene = nil

-- Hook SceneManager::run at 0x41A240 (right AFTER current->onExit() returns and BEFORE lw $v1, 0x10($s3))
-- so an onExit() that calls SetNextScene(2) (like Scene 0x01) cannot override our warp target!
L.on_exec(0x41A240, function()
  if pending_scene ~= nil then
    w32(SM_NEXT_ID, pending_scene)
    pending_scene = nil
  end
end)

local function goto_scene(id)
  local ptr = r32(SM_CUR_PTR)
  if ptr == 0 then return false end
  pending_scene = id
  w32(SM_NEXT_ID, id)
  w8(ptr + 5, 1)  -- Scene::finished = 1 -> clean onExit() + onEnter(id)
  return true
end

local function push_scene(id)
  local ptr = r32(SM_CUR_PTR)
  if ptr == 0 then return false end
  pending_scene = id
  w32(SM_NEXT_ID, id)
  w8(ptr + 4, 1)  -- Scene::suspended = 1 -> push on stack
  return true
end

-- Scene definitions.
-- Fields:
--   scene   : target top-level scene ID (0x00..0x12)
--   sub     : if set, warp via Scene 0x10 -> 0x53A240(sub) -> Scene 0x12
--   event   : if set (with scene=0x06), event table index (0..233)
--   stage, room : if set (with scene=0x0A), ActionField stage/room
--   mg      : if set, enter ActionField (stage=1, room=1) and rewrite minigame ID in 0x4B7E00 -> Scene 0x0D
--   vs      : {p1, p2} shikigami IDs for Versus (scene=0x0C)
--   unlock  : true to set unlock_all() before entering
--   mode    : GAME_MODE value ([0x629168])
--   no_warp : true for boot-native scenes (0x00 EyeToy notice, 0x01 autosave)
local SCENES = {
  -- Boot & logos
  boot_eyetoy   = { scene = 0x09, eyetoy_notice = true },
  boot_autosave = { scene = 0x01, wait_autosave = true },
  caution1      = { scene = 0x02 },
  logos         = { scene = 0x03 },
  caution2      = { scene = 0x04 },
  title_demo    = { scene = 0x05 },
  title         = { scene = 0x07, unlock = true },
  calibration   = { scene = 0x08 },
  ctrl_select   = { scene = 0x09, no_warp = true },

  -- Main Menu & all 9 Sub-Menus (Scene 0x11 & Scene 0x12)
  main_menu     = { scene = 0x11, unlock = true },
  sub_stage     = { sub = 1,  unlock = true },   -- mms_move (Stage Select / Free Mode)
  sub_status    = { sub = 2,  unlock = true },   -- mms_status (Strength / Stats)
  sub_seals     = { sub = 3,  unlock = true },   -- mms_in (Seal Check / Practice)
  sub_cards     = { sub = 4,  unlock = true },   -- mms_card (Toujin-fu Card Check)
  sub_shikigami = { sub = 5,  unlock = true },   -- mms_change (Shikigami Select)
  sub_audio     = { sub = 7,  unlock = true },   -- mms_audio (Audio Options)
  sub_adjust    = { sub = 9,  unlock = true },   -- mms_adjust (Screen Adjust)
  sub_save      = { sub = 15, unlock = true },   -- Save Menu
  sub_load      = { sub = 16, unlock = true },   -- Load Menu

  -- ActionField chapters (Prologue + Ch1..Ch4 + Stage starts + Boss rooms + Ch3 room 4)
  ch0_prologue  = { scene = 0x0A, stage = 5, room = 90, mode = 0, unlock = true },
  ch0_start     = { scene = 0x0A, stage = 5, room = 1, mode = 0, unlock = true },
  ch0_boss      = { scene = 0x0A, stage = 5, room = 90, mode = 0, unlock = true },
  ch1_start     = { scene = 0x0A, stage = 1, room = 1, mode = 0, unlock = true },
  ch1_heart     = { scene = 0x0A, stage = 1, room = 2, mode = 0, unlock = true },
  ch1_boss      = { scene = 0x0A, stage = 1, room = 90, mode = 0, unlock = true },
  ch2_start     = { scene = 0x0A, stage = 2, room = 1, mode = 0, unlock = true },
  ch2_tech      = { scene = 0x0A, stage = 2, room = 2, mode = 0, unlock = true },
  ch2_boss      = { scene = 0x0A, stage = 2, room = 90, mode = 0, unlock = true },
  ch3_start     = { scene = 0x0A, stage = 3, room = 1, mode = 0, unlock = true },
  ch3_body      = { scene = 0x0A, stage = 3, room = 2, mode = 0, unlock = true },
  ch3_room4     = { scene = 0x0A, stage = 3, room = 4, mode = 0, unlock = true },
  ch3_boss      = { scene = 0x0A, stage = 3, room = 90, mode = 0, unlock = true },
  ch4_ultimate  = { scene = 0x0A, stage = 4, room = 1, mode = 0, unlock = true },
  ch4_boss      = { scene = 0x0A, stage = 4, room = 90, mode = 0, unlock = true },

  -- Battles, Pause, Results & Continue/Game Over
  story_battle    = { scene = 0x0A, stage = 1, room = 2, mode = 0, battle = true, unlock = true },
  boss_battle     = { scene = 0x0A, stage = 1, room = 90, mode = 0, battle = true, unlock = true },
  ch4_boss_battle = { scene = 0x0A, stage = 4, room = 90, mode = 0, battle = true, unlock = true },
  versus_battle   = { scene = 0x0C, vs = {101, 104}, mode = 3, unlock = true },
  stage_results   = { scene = 0x10, via_af = true, cont_state = 1, unlock = true },
  continue_scr    = { scene = 0x10, via_af = true, cont_state = 5, unlock = true },
  pause_menu      = { scene = 0x0A, stage = 1, room = 2, mode = 0, pause = true, unlock = true },

  -- Minigames (Scene 0x0D via ActionField -> 0x4B7E00 hook)
  mg_seal_break = { mg = 1,  unlock = true },   -- 31mgsh01 (Seal Break / 封印突破)
  mg_trap_dodge = { mg = 22, unlock = true },   -- 33mgta02 (Trap Dodge / 罠回避)
  mg_leaf_cut   = { mg = 3,  unlock = true },   -- 31mgsh03 (Leaf Cut / 葉切り)
  mg_challenge  = { mg = 24, unlock = true },   -- 33mgta04 (Minigame 4)

  -- Events: Summon calligraphy (all 8), Story cutscenes, Special move cut-ins, Credits (901)
  ev_kogenta    = { scene = 0x06, event = 1 },   -- 001:Pop_Kogenta
  ev_horin      = { scene = 0x06, event = 3 },   -- 002:Pop_Horin
  ev_fusanoshin = { scene = 0x06, event = 5 },   -- 003:Pop_Fusanoshin
  ev_rangetsu   = { scene = 0x06, event = 7 },   -- 004:Pop_Rangetsu
  ev_namazu     = { scene = 0x06, event = 11 },  -- 006:Pop_Namazu
  ev_kibachiyo  = { scene = 0x06, event = 13 },  -- 007:Pop_Kibachiyo
  ev_sanemaro   = { scene = 0x06, event = 19 },  -- 010:Pop_Sane
  ev_isoroku    = { scene = 0x06, event = 21 },  -- 011:Pop_Isoroku
  ev_story_101  = { scene = 0x06, event = 25 },  -- 101
  ev_story_102  = { scene = 0x06, event = 26 },  -- 102
  ev_story_103  = { scene = 0x06, event = 27 },  -- 103
  ev_story_104  = { scene = 0x06, event = 28 },  -- 104
  ev_sp_501     = { scene = 0x06, event = 29 },  -- 501 (Kogenta special)
  ev_sp_502     = { scene = 0x06, event = 31 },  -- 502 (Kogenta special 2)
  ev_sp_510     = { scene = 0x06, event = 47 },  -- 510 (TRIPLE_SP_01)
  ev_sp_521     = { scene = 0x06, event = 49 },  -- 521 (HORIN_01)
  ev_sp_524     = { scene = 0x06, event = 55 },  -- 524 (horin_524 flying letters)
  ev_sp_541     = { scene = 0x06, event = 67 },  -- 541 (FUSA_01)
  ev_sp_561     = { scene = 0x06, event = 85 },  -- 561 (Rangetsu 04.PNG)
  ev_sp_570     = { scene = 0x06, event = 103 }, -- 570 (TRIPLE_SP_02)
  ev_sp_601     = { scene = 0x06, event = 123 }, -- 601 (NAMAZU_01)
  ev_sp_621     = { scene = 0x06, event = 141 }, -- 621 (Kibachiyo 01.PNG)
  ev_sp_681     = { scene = 0x06, event = 197 }, -- 681 (SANEMARO_01)
  ev_sp_701     = { scene = 0x06, event = 215 }, -- 701 (ISOROKU_01)
  credits       = { scene = 0x06, event = 233 }, -- 901:Credit (9-page staff roll)
}

local cfg = (SCENE and SCENE ~= "") and SCENES[SCENE] or nil
if EVENT_ID and EVENT_ID ~= "" then
  cfg = { scene = 0x06, event = tonumber(EVENT_ID) }
end
if SCENE and SCENE ~= "" and not cfg then
  error("warp.lua: unknown scene " .. tostring(SCENE))
end

-- Parse optional VIEW_IDS list for String Viewer mode (supports "10201" or "10201:2" for page 2)
local view_list = {}
local view_pages = {}
if VIEW_ID then
  view_list[1] = tonumber(VIEW_ID)
  view_pages[1] = VIEW_PAGE and tonumber(VIEW_PAGE) or nil
elseif VIEW_IDS and VIEW_IDS ~= "" then
  for tok in tostring(VIEW_IDS):gmatch("[^,%s]+") do
    local idx = #view_list + 1
    local id_s, pg_s = tok:match("^(%d+):(%d+)$")
    if id_s then
      view_list[idx] = tonumber(id_s)
      view_pages[idx] = tonumber(pg_s)
    else
      view_list[idx] = tonumber(tok)
      view_pages[idx] = nil
    end
  end
end
local view_idx = 1
local view_active = #view_list > 0
local view_shot_at = 0
if (VIEW_PAGE and VIEW_ID) or view_active or LOG_TEXT then
  L.on_exec(0x47E610, function()
    local ptr = pcsx2.get_reg("a0")
    if ptr == 0 then return end
    local mid = r32(ptr)
    local want_pg = view_active and view_pages[view_idx] or nil
    if want_pg and view_list[view_idx] == mid then
      assert(want_pg >= 1 and want_pg <= r8(ptr + 4))
      pcsx2.set_reg("a1", want_pg - 1)
      L.log(string.format("VIEW_PAGE %d %d", mid, want_pg))
    end
    local pg = (pcsx2.get_reg("a1") & 0xFF) + 1
    if (LOG_TEXT or view_active) and pg >= 2 then
      L.log(string.format("TEXT %X", 0x1000000 | (mid << 4) | pg))
    end
  end)
end

-- Text coverage & String Viewer hooks
if TRACE_WIDTH then
  local function fl(a)
    return (string.unpack("<f", string.pack("<I4", r32(a))))
  end
  local n = 0
  L.on_exec(0x483424, function()
    if n > 55 then return end
    local s = pcsx2.get_reg("s4")
    local gp = pcsx2.get_reg("gp")
    L.log(string.format("INK %d %X %g %g %g %g %g %g", L.frame, pcsx2.get_reg("s5"),
      fl(gp-0x6798), fl(gp-0x6780), fl(gp-0x6754), fl(s+0x14), fl(s+0x1c), fl(s+0x18)))
    n = n+1
  end)
end
if TRACE_BANK then
  local seen = {}
  L.on_exec(0x47E6F0, function()
    local bank = pcsx2.get_reg("a0") & 0x1FFFFFF
    local id = pcsx2.get_reg("a1") & 0xFFFFFFFF
    local key = string.format("BANK %X count=%d id=%d", bank, r32(bank+8), id)
    if not seen[key] then
      seen[key] = true
      L.log(key .. " frame=" .. L.frame)
    end
  end)
end
if view_active or LOG_TEXT then
  -- Hook FontWidget::setMessageId($a0 = widget, $a1 = msg_id) at 0x458620
  L.on_exec(0x458620, function()
    local cur = pcsx2.get_reg("a1") & 0xFFFFFFFF
    if view_active and (not VIEW_FROM or VIEW_FROM == cur) then
      local want = view_list[view_idx]
      if want then
        pcsx2.set_reg("a1", want)
        L.log(string.format("VIEW_SET frame=%d orig=%d -> id=%d (0x%X)", L.frame, cur, want, want))
        cur = want
        if not cfg then
          view_shot_at = L.frame + 45
        end
      end
    end
    if LOG_TEXT or view_active then
      L.log(string.format("TEXT %X", cur))
    end
  end)
end

-- Hook Scene 0x11 MainMenu button hover/click (0x545708/0x5457B0) + 0x53A240 (createSubMenu)
-- Entering Scene 0x12 from Scene 0x11 keeps mm_common_map.pak, 3D backdrop, and fade-in intact!
local sub_click_armed = false
local sub_hook_armed = false
if cfg and cfg.sub then
  L.on_exec(0x5456EC, function()
    if sub_click_armed then
      pcsx2.set_reg("v0", 1)   -- bypass 0x4b6a70 cursor-inside-button check
    end
  end)
  L.on_exec(0x545708, function()
    if sub_click_armed then
      pcsx2.set_reg("v0", 1)   -- pretend hovered on a sub-menu button
    end
  end)
  L.on_exec(0x5457B0, function()
    if sub_click_armed then
      pcsx2.set_reg("v0", 1)   -- pretend clicked -> calls 0x53A240 + SetNextScene(0x12)
      sub_click_armed = false
      L.log(string.format("SUB_CLICK frame=%d -> sub=%d", L.frame, cfg.sub))
    end
  end)
  L.on_exec(0x53A240, function()
    if sub_hook_armed then
      pcsx2.set_reg("a0", cfg.sub)
      sub_hook_armed = false
      L.log(string.format("SUB_HOOK frame=%d -> sub=%d", L.frame, cfg.sub))
    end
  end)
end

-- Hook ActionField portal check (0x48965C/0x489804/0x489854) + 0x4B7E00 (createMinigame) for Scene 0x0D
local mg_hook_armed = false
if cfg and cfg.mg then
  L.on_exec(0x48965C, function()
    if mg_hook_armed then
      pcsx2.set_reg("v1", 0)   -- bypass room-end distance check -> 0x4897D4
    end
  end)
  L.on_exec(0x489804, function()
    if mg_hook_armed then
      pcsx2.set_reg("v1", 1)   -- force portal type = 1 (minigame) -> 0x48984C
      w16(AF_STAGE, 3)         -- ensure stage=3, room=1 path -> 0x4898DC -> 0x4B7E00
      w16(AF_ROOM, 1)
    end
  end)
  L.on_exec(0x4B7E00, function()
    if mg_hook_armed then
      local params_ptr = pcsx2.get_reg("a1") & 0xFFFFFFFF
      if params_ptr ~= 0 then
        w32(params_ptr, cfg.mg)
        L.log(string.format("MG_HOOK frame=%d -> mg=%d", L.frame, cfg.mg))
      end
      mg_hook_armed = false
    end
  end)
end

-- Jump to the post-race tally after the seal-break instruction window is up.
if MG_RESULT then
  local armed = true
  L.on_exec(0x4C106C, function()
    local obj = pcsx2.get_reg("a0")
    if armed and L.frame > 1500 then
      local vt = r32(obj + 0x274)
      assert(r32(vt + 0x2C) == 0x4C0890)
      w16(obj + 0x25C, 5)
      w16(obj + 0x25E, 70)
      L.log("MG_RESULT " .. L.frame)
      armed = false
    end
  end)
end

-- Hook Scene 0x10 (Continue) state dispatch (0x57F254) to jump directly to "Continue?" prompt (state 6)
local cont_hook_armed = false
if cfg and cfg.cont_state then
  L.on_exec(0x57F254, function()
    if cont_hook_armed then
      local s0 = pcsx2.get_reg("s0") & 0xFFFFFFFF
      if s0 >= 0x00100000 and s0 < 0x01F00000 then
        w32(s0 + 0xE0, cfg.cont_state)
      end
      pcsx2.set_reg("a2", cfg.cont_state)
      cont_hook_armed = false
      L.log(string.format("CONT_HOOK frame=%d s0=0x%X -> state=%d", L.frame, s0, cfg.cont_state))
    end
  end)
end

-- Hook ActionField enemy encounter radius check (0x4CAFB4) to enter real Story/Boss Battle (Scene 0x0B)
local battle_hook_armed = false
if cfg and cfg.battle then
  L.on_exec(0x4CAFB4, function()
    if battle_hook_armed then
      local s0 = pcsx2.get_reg("s0") & 0xFFFFFFFF
      if s0 >= 0x00100000 and s0 < 0x01F00000 then
        w32(s0 + 0x210, 0x49742400)  -- 1000000.0f trigger radius -> immediate encounter!
        battle_hook_armed = false
        L.log(string.format("BATTLE_HOOK frame=%d s0=0x%X", L.frame, s0))
      end
    end
  end)
end

local function cheats()
  if FAST then unlock_all() end
  if GOD then
    -- Keep player 1 shikigami HP pinned at max (0x6A42E8 -> entity + 0x804 float HP)
    local p1 = r32(0x6A42E8)
    if p1 >= 0x00100000 and p1 < 0x01F00000 then
      local hp_bits = r32(p1 + 0x804)
      if hp_bits > 0 and hp_bits < 0x447A0000 then  -- 0 < HP < 1000.0f
        w32(p1 + 0x804, 0x447A0000)                -- restore to 1000.0f
      end
    end
  end
end

local stage = 0       -- state machine: 0=wait 0x09, 1=pick Analog, 15=load save in 0x01, 2=warp, 4..7=multi-step
local t0 = 0
local warped = (cfg == nil) or (cfg.no_warp == true)
local last_ok = nil
local last_scene = -1

-- Boot sequence observed on cold boot:
--   frame ~694: Scene 0x00 (boot init)
--   frame ~700: Scene 0x01 (autosave) -> pushes Scene 0x09 (stack_depth=1)
--   frame ~705: Scene 0x09 (操作方法: "EyeToy"カメラ vs アナログコントローラ)
-- Selecting "アナログコントローラ" (down + circle) cleanly enables Analog Controller mode
-- and pops Scene 0x09 back to Scene 0x01 (stack_depth=0), preventing EyeToy disconnect popups.
L.on_frame(function(n)
  cheats()

  local cur_scene = r32(SM_CUR_ID)
  local stack_d   = r32(SM_STACK)
  if cur_scene ~= last_scene then
    L.log(string.format("SCENE_CUR frame=%d id=0x%X ptr=0x%X stack=%d sub=%d",
      n, cur_scene, r32(SM_CUR_PTR), stack_d, r32(SUB_CUR_ID)))
    last_scene = cur_scene
  end

  -- String viewer mode without SCENE: stay on Scene 0x09 (操作方法) and re-enter Scene 0x09
  -- after each shot so FontWidget::setMessageId (0x458620) runs fresh for every ID in view_list.
  if view_active and not cfg then
    if view_shot_at > 0 and n == view_shot_at then
      local shown = view_list[view_idx]
      local pg = view_pages[view_idx]
      local fname = pg and string.format("view_%d_p%d.png", shown, pg) or string.format("view_%d.png", shown)
      L.shot(fname)
      L.log(string.format("VIEW_SHOT frame=%d id=%d page=%d", n, shown, pg or 1))
      view_shot_at = 0
      if view_idx < #view_list then
        view_idx = view_idx + 1
        goto_scene(0x09)
      elseif not FRAMES then
        L.stop()
      end
    end
  end

  -- Boot -> Analog Controller mode (or EyeToy notice if cfg.eyetoy_notice)
  if cfg and not cfg.no_warp then
    if stage == 0 then
      if cur_scene == 0x09 then
        stage = 1
        t0 = n + 45
      end
    elseif stage == 1 then
      if cfg.eyetoy_notice then
        -- Confirm default "EyeToy"カメラ so Scene 0x09 shows the EyeToy-not-connected prompt (30101)
        if n >= t0 and n < t0 + 6 then
          pcsx2.set_input("circle")
        elseif n >= t0 + 30 then
          stage = 99
          warped = true
          L.log("WARP " .. SCENE .. " (eyetoy_notice) frame " .. n)
        end
      else
        -- Select "アナログコントローラ" (down, then circle)
        if n >= t0 and n < t0 + 6 then
          pcsx2.set_input("down")
        elseif n >= t0 + 30 and n < t0 + 36 then
          pcsx2.set_input("circle")
        elseif n >= t0 + 60 and (n % 30 < 6) and cur_scene == 0x09 then
          pcsx2.set_input("circle")
        elseif cur_scene == 0x01 and stack_d == 0 then
          if cfg.wait_autosave then
            stage = 99
            warped = true
            L.log("WARP " .. SCENE .. " (autosave) frame " .. n)
          elseif LOAD_SAVE then
            stage = 15
            t0 = n + 90
            L.log("LOAD_SAVE_START frame=" .. n)
          else
            stage = 2
            t0 = n + 15
          end
        end
      end
    elseif stage == 15 then
      -- Move Analog cursor onto "Yes" orb (top-right) and press circle so Scene 0x01 loads memcard1.ps2
      local dt = n - t0
      if dt >= 0 and dt < 29 then
        pcsx2.set_input("lx=1.0")
      elseif dt >= 29 and dt < 33 then
        pcsx2.set_input("ly=0.5")
      elseif dt >= 43 and dt < 49 then
        pcsx2.set_input("circle")
      elseif dt >= 80 and cur_scene ~= 0x01 then
        stage = 2
        t0 = n + 10
        L.log(string.format("LOAD_SAVE_DONE frame=%d cur=0x%X flags1=0x%02X", n, cur_scene, r8(FLAGS_BASE + 1)))
      end
    elseif stage == 2 and n >= t0 then
      if cfg.unlock and not LOAD_SAVE then unlock_all() end
      if cfg.mode ~= nil then w32(GAME_MODE, cfg.mode) end

      if cfg.sub then
        sub_hook_armed = true
        goto_scene(0x11)  -- Main Menu loads mm_common_map.pak + 3D backdrop, then clicks into Scene 0x12
        stage = 4
        t0 = n + 90
        L.log("WARP_STEP1 " .. SCENE .. " -> Scene 0x11 frame " .. n)
      elseif cfg.mg then
        mg_hook_armed = true
        w16(AF_STAGE, 1)
        w16(AF_ROOM, 2)   -- 01shin02 runs ActionField update immediately (no long intro cutscene)
        w32(GAME_MODE, 0)
        goto_scene(0x0A)
        stage = 99
        warped = true
        L.log("WARP " .. SCENE .. " (mg=" .. cfg.mg .. ") frame " .. n)
      elseif cfg.event ~= nil then
        w32(EVENT_IDX, cfg.event)
        goto_scene(0x06)
        stage = 99
        warped = true
        L.log("WARP " .. SCENE .. " (event=" .. cfg.event .. ") frame " .. n)
      elseif cfg.stage ~= nil then
        if cfg.battle then battle_hook_armed = true end
        w16(AF_STAGE, cfg.stage)
        w16(AF_ROOM, cfg.room or 1)
        goto_scene(0x0A)
        if cfg.pause then
          stage = 5
          t0 = n + 200
        else
          stage = 99
          warped = true
        end
        L.log("WARP " .. SCENE .. " (stage=" .. cfg.stage .. " room=" .. (cfg.room or 1) .. ") frame " .. n)
      elseif cfg.via_af then
        w16(AF_STAGE, 1)
        w16(AF_ROOM, 2)
        w32(GAME_MODE, 0)
        goto_scene(0x0A)
        stage = 6
        t0 = n + 180
        L.log("WARP_VIA_AF " .. SCENE .. " frame " .. n)
      elseif cfg.vs then
        if cfg.via_menu then
          goto_scene(0x11)
          stage = 7
          t0 = n + 90
          L.log("WARP_VIA_MENU " .. SCENE .. " frame " .. n)
        else
          w32(VS_MODE, 1)
          w32(VS_STAGE, 1)
          w32(VS_P1_CHAR, cfg.vs[1])
          w32(VS_P2_CHAR, cfg.vs[2])
          goto_scene(0x0C)
          stage = 99
          warped = true
          L.log("WARP " .. SCENE .. " (vs) frame " .. n)
        end
      else
        goto_scene(cfg.scene)
        stage = 99
        warped = true
        L.log("WARP " .. SCENE .. " (scene=0x" .. string.format("%X", cfg.scene) .. ") frame " .. n)
      end
    elseif cfg.sub and stage == 4 and cur_scene == 0x11 and n >= t0 then
      sub_click_armed = true
      stage = 99
      warped = true
      L.log("WARP_STEP2 " .. SCENE .. " (sub=" .. cfg.sub .. ") frame " .. n)
    elseif cfg.pause and stage == 5 and cur_scene == 0x0A and n >= t0 then
      w32(PAUSE_MODE, 0)
      push_scene(0x0F)
      stage = 99
      warped = true
      L.log("WARP_PAUSE " .. SCENE .. " frame " .. n)
    elseif cfg.via_af and stage == 6 and cur_scene == 0x0A and n >= t0 then
      if cfg.cont_state then cont_hook_armed = true end
      push_scene(cfg.scene)
      stage = 99
      warped = true
      L.log("WARP_CONT " .. SCENE .. " frame " .. n)
    elseif cfg.via_menu and stage == 7 and cur_scene == 0x11 and n >= t0 then
      w32(GAME_MODE, cfg.mode or 3)
      w32(VS_MODE, 1)
      w32(VS_STAGE, 1)
      w32(VS_P1_CHAR, cfg.vs[1])
      w32(VS_P2_CHAR, cfg.vs[2])
      goto_scene(0x0C)
      stage = 99
      warped = true
      L.log("WARP_VS " .. SCENE .. " frame " .. n)
    end
  end

  -- SCENE_FLAG / SCENE_VAL check for scene_states.py regen
  if SCENE_FLAG then
    local val = (SCENE_VAL > 0xFF) and r32(SCENE_FLAG) or r8(SCENE_FLAG)
    local ok = warped and (val == SCENE_VAL)
    if ok ~= last_ok then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last_ok = ok
    end
  end
end)
