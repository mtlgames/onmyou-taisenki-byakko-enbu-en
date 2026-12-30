# Debug tool, scene manager, string viewer and save addresses

All addresses below are **verified** from disassembly of `SLPS_204.17` (`$gp = 0x0062CE70`) and live cold-boot runs in `pcsx2-headless` (`tools/debug/warp.lua`, `tools/debug/scenes.tsv`, `tools/debug/save.py`).

## Scene manager (`g_SceneManager = 0x00668E60`)
- `+0x04` (`0x668E64`): `Scene* current` (`+0x04` `u8 suspended` pushes next scene; `+0x05` `u8 finished` exits to `next_id`)
- `+0x08` (`0x668E68`): `u32 current_scene_id` (`0x00..0x12`)
- `+0x0C` (`0x668E6C`): `u32 prev_scene_id`
- `+0x10` (`0x668E70`): `u32 next_scene_id` (read at `0x41A240` right after `current->onExit()` returns)
- `+0x18` (`0x668E78`): `u32 stack_depth`
- `+0x1C` (`0x668E7C`): `Scene* table[64]`
- `0x419920(id, ptr)` registers scenes; `0x419A30(id)` sets `next_scene_id`.

### Top-level scene IDs (`0x00..0x12`)
| ID | Pointer | Scene |
|---|---|---|
| `0x00` | `0x68E9A0` | Boot init (`common.lz` already loaded) |
| `0x01` | `0x68EA20` | Autosave / Memory Card check (`40001`; pushes `0x09` at boot; `onExit` calls `SetNextScene(2)`) |
| `0x02` | `0x68E910` | Safety caution 1 (`caution.pak`, `CHUUI_08.PNG`) |
| `0x03` | `0x68E890` | Company logos (`campany_logo.pak`) |
| `0x04` | `0x6E4480` | Safety caution 2 / opening narration (`caution.pak`, `10001`) |
| `0x05` | `0x68EAA0` | Title demo (`title_demo.pak`) |
| `0x06` | `0x6E4530` | **Event player**: reads event table index (`0..233`) from `u32 [0x625924]` (`0x5E8D60` stride `0x38`; `233` = `901:Credit`) |
| `0x07` | `0x697D20` | Title screen (`tm.pak`) |
| `0x08` | `0x6C6610` | EyeToy calibration / camera options (`calib.pak`) |
| `0x09` | `0x70E4A0` | Control method select (`操作方法`: EyeToy vs Analog Controller) & EyeToy-not-connected notice (`30101`) |
| `0x0A` | `0x690C80` | **ActionField**: `s16 [0x6250B8]` stage (`1=01shin, 2=02gi__, 3=03tai_, 4=04last, 5=05open`), `s16 [0x6250BC]` room (`1..7, 90=boss`) |
| `0x0B` | `0x693080` | **Battle** (`battle.lz`; triggered from ActionField encounter radius check at `0x4CAFB4`) |
| `0x0C` | `0x6E4860` | Versus arena host (`[0x6A46A8]`/`[0x6A46AC]` P1/P2 shikigami IDs, `[0x6254A8]` mode, `[0x6254AC]` stage) |
| `0x0D` | `0x697B10` | **Minigame** (`0x4B7E00` factory; registry at `0x5C4490`, 8 IDs: `1, 3, 4, 11, 12, 22, 23, 24`) |
| `0x0F` | `0x6C6EC0` | Pause menu (`38001`; pushed over ActionField with `[0x629BA0] = 0`) |
| `0x10` | `0x6E4630` | Stage Results (state `1`) & Continue prompt `36001` (state `5->6`; dispatch at `0x57F254`, `s0 + 0xE0`) |
| `0x11` | `0x6C5260` | Main Menu (`mm_first.pak`; loads `mm_common_map.pak`) |
| `0x12` | `0x6C5160` | **Sub-menu host**: `u32 [0x628EE0]` active sub ID, `0x53A240(sub_id)` factory |

### Scene `0x12` sub-menu IDs (`0x53A240`)
`1` = `mms_move` (Stage Select), `2` = `mms_status` (Stats), `3` = `mms_in` (Seal Check/Practice), `4` = `mms_card` (Toujin-fu Cards), `5` = `mms_change` (Shikigami Select), `7` = `mms_audio` (Audio), `9` = `mms_adjust` (Screen Adjust), `15` (`0x0F`) = Save, `16` (`0x10`) = Load. Entering `0x12` via Main Menu `0x11` (`0x5456EC`/`0x545708`/`0x5457B0` + `0x53A240`) keeps the 3D backdrop and fade-in intact.

## String viewer & text coverage hook
- With a single `VIEW_ID`, set `VIEW_PAGE=4` for 10201 or `VIEW_PAGE=3` for 10202 to reach the last page. Page numbers are one-based here. With `SCENE`, use `VIEW_FROM=50001` to replace only the requested widget initialization.
- `TRACE_BANK=1` records the first lookup per bank and ID at `0x47E6F0`. `TRACE_WIDTH=1` records up to 56 glyph positions, scales, cell sizes and spacing values at `0x483424`.
- `MG_RESULT=1` with `SCENE='mg_seal_break'` and the Start cursor route in `tools/marker_qa.py` reaches the tally via state 5 at `0x4C106C` and the real score routine at `0x4C0890`. Shoot at frame 1650 before the transition back into the field.
- `0x458620`: `FontWidget::setMessageId($a0 = widget, $a1 = msg_id)`.
- In `tools/debug/warp.lua`, `--var "VIEW_IDS='10001,12001,...'"` stays on `Scene 0x09` (`操作方法`), swaps `$a1` to each requested `MSDA` ID on entry, logs `TEXT <hex id>`, shoots `view_<id>.png`, and re-enters `Scene 0x09` (`goto_scene(0x09)`) to render the next ID in the game's own `ScenarioMessage` box (~10 strings/sec).
- `--var LOG_TEXT=1` logs `TEXT <hex id>` on every `FontWidget::setMessageId` call for `textcover.py`.

## Cheats & Save RAM
- **Global flags bitfield**: `0x683AA0`, `0x500` bytes (10,240 bits). Bit `0x0B` = prologue cleared; bits `0x15..0x1C` = 8 playable shikigami unlocked; `0x44C + ch*0x64 + 0..19` = learned moves/seals.
- **Playable shikigami stats**: `0x70D670`, 8 × `0x1C` bytes (IDs `101, 102, 103, 104, 106, 107, 110, 111`).
- **Battle P1 HP (`GOD=1`)**: `p1 = *(u32*)0x6A42E8`; current HP float at `p1 + 0x804` (`1000.0f` = `0x447A0000`).
- **Save format (`BISLPS-20416OET`)**: see [save_layout.md](../../tools/debug/save_layout.md) and `tools/debug/save.py`.
