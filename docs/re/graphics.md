# Graphics formats and Japanese graphics-text survey

All 932 `EBTX` textures (365 unique images by pixel hash) and all `LGTX` textures inside `EVENT/901` (credits), `sample.pak` and text-named `SKM3` assets have been decoded and visually surveyed. No `TIM2` textures exist on the disc (**verified**).

## Texture formats (verified: `tests/test_formats.py`, PoC cold boot)

### 1. `EBTX` (2D UI, menus, banners, cut-ins, cards, effects)
Decoder & re-encoder: `tools/ebtx.py`.
- 932 instances across `DATA.DAT` (930 inside LZ-packed `PGPK` / `common.lz` + 2 standalone `.tx` files) -> **365 unique images**.
- **Header (`0x80` bytes)**:
  - `0x00`: `"EBTX"`, `0x04..0x2F`: 44-byte NUL-padded ASCII source filename (e.g. `CHUUI_08.PNG`).
  - `0x30`: `u32 flags`, `0x34`: `u32 qwc` (total block size = `0x80 + qwc * 16`).
  - `0x38`: `u32 psm` (`0x00` PSMCT32, `0x01` PSMCT24, `0x13` PSMT8, `0x14` PSMT4).
  - `0x3C`: `u32 cpsm` (`0x00` PSMCT32 CLUT, `0xFFFFFFFF` none).
  - `0x40..0x5B`: `width, height, tw, th, has_clut, pix_off (0x80), clut_off`.
- **Payload**: PS2 GS GIFtag packets (`BITBLTBUF`/`TRXPOS`/`TRXREG`/`TRXDIR` + 1..N `IMAGE` transfers, then CLUT transfer if `has_clut`, ending with `TEXFLUSH`).
  - `PSMT8` CLUTs use standard PS2 **CSM1** swizzling (swapping blocks of 8 at bits 3–4); `PSMT4` CLUTs are linear 16-entry RGBA32 (low nibble = even pixel).
  - PS2 GS alpha is `0x00..0x80` (`0x80` = opaque 255).
  - One texture (`common.lz` `part[2]` `oet_inline.png`, 32×32 `PSMT8`, `flags=4`, `dpsm=0`) is GS-swizzled; all other 931 `EBTX` textures are linear.
- **Verified in-game**: Editing `MENU_36.PNG` (`はい` button) with `ebtx.encode_ebtx`, repacking `common.lz` (`LZB1`) -> `DATA.DAT` -> ISO, and cold-booting showed the edit cleanly on the autosave screen (`work/qa/poc/run2/sheet.png` frame 5).

### 2. `LGTX` (3D `SKM3` model textures — includes staff credits!)
Decoder & re-encoder: `tools/lgtx.py`.
- Embedded inside `LGTP` packs within `SKM3` 3D meshes (`EVENT/901` credits planes, 3D stage/effect textures).
- **Header**: `"LGTX"` at `+0x00`, 36-byte name at `+0x08`, `u8 has_clut, psm, cpsm` at `+0x38..0x3A`, `u16 w, h` at `+0x3C..0x3F`, `BITBLTBUF` at `+0x60` (`dpsm == 0` with `psm == 0x13` means PS2 GS-swizzled `PSMT8`), `u32 pix_pkt_off` at `+0x7C`, `u32 clut_pkt_off` at `+0x15C`.
- **Verified**: Roundtrip tested on `ev901_01` `e_001` (`PSMT4`) and `e_003` (swizzled `PSMT8`) in `tests/test_formats.py`.

---

## Complete Japanese graphics-text survey

Per decision D5, **all** player-visible Japanese graphics text is in scope (title logo, menus, battle UI, HUD nameplates, stage banners, summon/special-move cut-ins, and credits). Because several textures are duplicated verbatim across multiple `.pak`/`.lz` files, phase 7 must patch **every copy** (exact copy list is recorded in `work/ebtx_all/index.tsv` and below).

### Group A — Boot, Title & Logos (7 textures, `EBTX`)
| Texture | Source(s) (copies) | Size / fmt | Japanese content | Notes |
|---|---|---|---|---|
| `CHUUI_08.PNG` | `CAUTION/caution.pak` (1x) | 640×480 `PSMT8` | Health/safety warning (Riku voice: `人や物にあたるとあぶないから…`) | With furigana |
| `CHUUI_07.PNG` | `CAUTION/caution.pak` (1x) | 640×480 `PSMT8` | Health/safety warning (Kogenta voice: `…遊ぶんだぜ。`) | With furigana |
| `OET_TITLE_LOGO.PNG` | `MENU/TM/tm.pak` (1x) | 512×512 `PSMCT32` | `陰陽大戦記 白虎演舞` title logo | D5: translate ("ONMYOU TAISENKI: BYAKKO ENBU") |
| `OET_TITLE_ILLUST.PNG` | `MENU/TM/tm.pak` (1x) | 640×512 `PSMCT32` | Bottom copyright line (`©海童博行・富沢義彦/集英社・WiZ・サンライズ・陰陽製作委員会・テレビ東京 2004 ©BANDAI 2005`) | Translate/romanize copyright line |
| `START.PNG` | `MENU/TM/tm.pak` (1x) | 256×128 `PSMT8` | `スタート` (Start button, normal) | |
| `START2.PNG` | `MENU/TM/tm.pak` (1x) | 256×128 `PSMT8` | `スタート` (Start button, lit) | |
| `debug_title.tx`, `MENU/TM/title.tx` | `PIC/debug_title.tx`, `MENU/TM/title.tx` (2x) | 512×448 `PSMCT24` | `陰陽大戦記 デバッグ モード` / EyeToy debug title | Unused debug art; verify if reachable |

*(No Japanese text in `LOGO_BANDAI.PNG`, `LOGO_MATRIX.PNG`, `LOGO_EYETOY.PNG`, `TITLE_BG1..4.PNG`, or `TITLE_DEMO/*.PNG`.)*

### Group B — Main & Sub-Menus, Calibration & Options (31 textures, `EBTX`)
| Texture | Source(s) (copies) | Size / fmt | Japanese content |
|---|---|---|---|
| `MENU_C_01.PNG` | `common.lz`, `MENU/mm_first.pak` (**2x**) | 512×256 `PSMT8` | `シナリオモード`, `対戦モード`, `フリーモード`, `セーブ・ロード`, `オプション`, `始`, `決`, `戻`, `左` |
| `MENU_01.PNG` | `common.lz`, `MENU/mm_first.pak`, `MENU/mms_game.pak` (**3x**; check hash — `mms_game` has slight variant) | 512×256 `PSMT8` | `強さ確認`, `印の確認`, `闘神符確認`, `シナリオモード` |
| `MENU_36.PNG` | `common.lz` (1x) | 256×256 `PSMT8` | `はい`, `いいえ` round buttons (blank templates right below!) |
| `MENU_37.PNG` | `common.lz` (1x) | 128×64 `PSMT8` | `次` (Next orb button) |
| `MENU_NEW.PNG` | `common.lz` (1x) | 384×192 `PSMT8` | `1P 印の確認`, `2P 印の確認`, `気力不足！` |
| `MENU_02.PNG` | `MENU/mm_first.pak` (1x) | 512×256 `PSMT8` | `式神選択`, `強さ確認`, `フリーモード`, `印の確認`, `闘神符確認` |
| `MENU_12.PNG` | `MENU/mm_first.pak` (1x) | 512×256 `PSMT8` | `スクリーンアジャスト`, `オーディオ`, `オプション`, `ゲーム設定`, `アジャスト` |
| `MENU_24.PNG` | `MENU/mm_first.pak` (1x) | 512×512 `PSMT8` | `対戦形式`, `対戦場所`, `1P vs 2P`, `1P vs COM`, `伏魔殿浅層`, `伏魔殿天守閣`, `沈黙の社`, `奥義の間`, `太極神像`, `ランダム`, `対戦モード` |
| `MENU_31.PNG` | `MENU/mm_first.pak` (1x) | 512×256 `PSMT8` | `セーブ・ロード` tabs |
| `MODE.PNG` | `MENU/mm_first.pak` (1x) | 256×256 `PSMT8` | `シナリオモード`, `フリーモード`, `対戦モード`, `セーブ・ロード`, `オプション` |
| `MENU_23.PNG` | `MENU/CALIBRATION/calib.pak` (1x) | 512×256 `PSMT8` | `"EyeToy"カメラオプション`, `"EyeToy"カメラ`, `アナログコントローラ`, `通常`, `印入力`, `感度調整`, `明るさ調整`, `低`/`中`/`高`, `暗`/`明` |
| `MENU_23B.PNG` | `MENU/CALIBRATION/calib.pak` (1x) | 256×256 `PSMT8` | `操作方法`, `コントローラ操作`, `戻る`, `次へ○`, `×オプション`, `×戻る`, `光色調整` |
| `MENU_15.PNG` (calib) | `MENU/CALIBRATION/calib.pak` (1x) | 512×256 `PSMT8` | `カメラ調整`, `操作方法`, `色決定`, `感度設定`, `動作確認`, `L1 設定を戻す`, `R1 表示を消す`, `マニュアルフォーカスダイヤル` |
| `MENU_16.PNG` (calib) | `MENU/CALIBRATION/calib.pak` (1x) | 128×80 `PSMT8` | `定` fragment (verify if drawn) |
| `MENU_17.PNG` | `MENU/mms_adjust.pak` (1x) | 256×256 `PSMT8` | `スクリーンアジャスト` |
| `MENU_16.PNG` (audio) | `MENU/mms_audio.pak` (1x) | 256×256 `PSMT8` | `オーディオ設定`, `モノラル`, `ステレオ`, `BGM`/`SE`/`VOICE` |
| `MENU_25.PNG` | `MENU/mms_card.pak` (1x) | 256×256 `PSMT8` | `カードを枠にあわせてみよう！` |
| `MENU_04.PNG` | `MENU/mms_change.pak` (1x) | 512×512 `PSMT8` | `極七六伍四参弐壱` rank badges, `1P`/`2P`/`COM` |
| `NAME.PNG` | `MENU/mms_change.pak` (1x) | 512×512 `PSMT8` | Vertical calligraphy names of all 8 playable shikigami (`白虎のコゲンタ`, `雷火のフサノシン`, `榎のサネマロ`, `柊のホリン`, `白虎のランゲツ`, `秋水のナマズボウ`, `赤銅のイソロク`, `青龍のキバチヨ`), `MEMORY CARD 差込口 1 2`, `データロード` |
| `MENU_13.PNG` | `MENU/mms_eyetoy.pak` (1x) | 512×256 `PSMT8` | `EyeToyカメラ`, `明`/`暗`, `感度設定`, `焦点設定`, `部屋の明るさ` |
| `MENU_18.PNG` | `MENU/mms_game.pak` (1x) | 512×256 `PSMT8` | `背景カメラ設定`, `カード位置`, `ゲーム設定` |
| `MENU_09.PNG` | `MENU/mms_in.pak` (1x) | 256×256 `PSMT8` | `練` (Practice orb button) |
| `ICHI.PNG`, `NI.PNG`, `SAN.PNG` | `MENU/mms_in.pak` (3 files) | 128×128 `PSMT8` | `壱`, `弐`, `参` (1, 2, 3 countdown) |
| `MIGOTO.PNG`, `HAJIME.PNG` | `MENU/mms_in.pak` (2 files) | 256×128 `PSMT8` | `見事!`, `始め!` |
| `MENU_03.PNG` | `MENU/mms_move.pak` (1x) | 512×256 `PSMT8` | `前半`/`後半`, `ステージ選択`, `心`/`技`/`体`, `激`/`難`/`普` |
| `MENU_19.PNG` | `MENU/mms_op_camera.pak` (1x) | 256×256 `PSMT8` | `フル表示`, `部分表示` |
| `MENU_20.PNG` | `MENU/mms_op_card.pak` (1x) | 256×256 `PSMT8` | `左`, `右` |
| `MENU_14.PNG` | `MENU/mms_op_kando.pak` (1x) | 256×256 `PSMT8` | `感度設定`, `低`/`中`/`高` |
| `MENU_15.PNG` (syouten) | `MENU/mms_op_syouten.pak` (1x) | 512×256 `PSMT8` | `焦点設定`, `カーソル色決定` |
| `MENU_05.PNG` | `MENU/mms_status.pak` (1x) | 512×512 `PSMT8` | `体力`, `経験点`, `次回`, `極七六伍四参弐壱` |
| `MENU_06.PNG` | `MENU/mms_versus.pak` (1x) | 512×512 `PSMT8` | `ランダム`, `伏魔殿浅層`, `伏魔殿天守閣`, `沈黙の社`, `太極神像`, `奥義の間` |

### Group C — Battle UI, HUD, Stage Cards & Minigames (19 textures, `EBTX`)
| Texture | Source(s) (copies) | Size / fmt | Japanese content |
|---|---|---|---|
| `KOUBOU.PNG` | `BATTLE/battle.lz` (1x) | 128×64 `PSMT8` | `攻` / `防` (Attack / Guard indicator) |
| `SHOURI.PNG` | `BATTLE/battle.lz` (1x) | 256×128 `PSMT8` | `勝利!` (Victory!) |
| `HIKIWAKE.PNG` | `BATTLE/battle.lz` (1x) | 256×128 `PSMT8` | `引き分け!` (Draw!) |
| `SWITCH.PNG` | `common.lz` (1x) | 512×80 `PSMT8` | Digits + `点` (pts) and `秒` (sec) |
| `HP_GAUGE.PNG` | `common.lz` (1x) | 384×256 `PSMT8` | Digits + `〇一二三四五六七八九十` |
| `EFE03.PNG` | `common.lz` (1x) | 256×256 `PSMT8` | `連斬` (Combo / Slash chain; `HIT` already English beside it) |
| `CHANCE.PNG` | `common.lz` (1x) | 128×64 `PSMT8` | `チャンス!!` (Chance!!) |
| `SHIN_STAGE.PNG` | `ACTIONFIELD/01shin*.pak` | 256×64 `PSMT8` | `心の伏魔殿` (with furigana) |
| `GI_STAGE.PNG` | `ACTIONFIELD/02gi__*.pak` | 256×64 `PSMT8` | `技の伏魔殿` (with furigana) |
| `TAI_STAGE.PNG` | `ACTIONFIELD/03tai_*.pak` | 256×64 `PSMT8` | `体の伏魔殿` (with furigana) |
| `KIWAMI_STAGE.PNG` | `ACTIONFIELD/04last*.pak` | 256×64 `PSMT8` | `極の伏魔殿` (with furigana) |
| `MINI_GAME_2D_2.PNG` | `ACTIONFIELD/31mgsh*.pak` (4x) | 256×256 `PSMT8` | `ゴール` / `スタート` (minigame progress bar) |
| `ETC.PNG` (×8 shikigami) | `CHR/0101koge*.lz` (4x), `0102hori*.lz` (4x), `0103fusa*.lz` (4x), `0104rang*.lz` (7x), `0106nama*.lz` (4x), `0107kiba*.lz` (4x), `0110sane*.lz` (4x), `0111isor*.lz` (4x) | 128×128 `PSMT8` | HUD nameplates: `コゲンタ`, `ホリン`, `フサノシン`, `ランゲツ`, `ナマズボウ`, `キバチヨ`, `サネマロ`, `イソロク` (35 total copies across `CHR/*.lz`!) |

### Group D — Battle Effect / Status Kanji & Bagua Seal Glyphs (`EBTX` + `LGTX`)

- **Sample assets** in `DATA/sample.pak` (LZW1 at `0x80`, offsets in the decoded PGPK). `IN_1_01.PNG` through `IN_4_02.PNG` show 離, 坎, 兌 and 震 in pairs of plain and glowing variants. `SAMPLE.PNG` at `0x47e380` has two button labels 決 and 戻 (confirm and back). These nine EBTX images are distinct from the other banks. In-game use is unverified. Survey shots in `work/qa/sample.png` and `work/qa/sample-buttons.png`.
- **`common.lz` `MOJI_*` (32 unique `EBTX` textures)**: status/card/buff floating kanji (`MOJI_SOKU64/128` `速`, `KOU` `攻`, `BOU` `防`, `BOU64BATU` crossed `防`, `IN` `印`, `HIRO` `拾`, `TEN` `点`, `MUTEKI`/`MU`/`TEKI` `無敵`, `SIKI` `式`, `FUU` `封`, `FUKA` crossed `符`, `FU` `符`, `BAIFU`/`BAIFU_MINI` `倍符`, `KYOUFU`/`KYOUFU_MINI` `強符`, `SIBI` `痺`, `KEKKAI` `結界`, `ASI` `足`) + `GUARD.PNG` (`防`) + `GYOKU_SIN/GI/TAI.PNG` (`心`/`技`/`体`).
- **`CARD/*.pak` `MOJI_*` (10 unique `EBTX` textures, duplicated across 32 card paks)**: `MOJI_MOKU128` `木`, `GYAKU` `逆`, `HI128` `火`, `KI` `気`, `FUTU` `復`, `KATU` `活`, `TEN` `転`, `SEI` `生`, `JO` `除`, `SHI` `死`.
- **Bagua trigram seal icons (`common.lz` `IN_1..4.PNG`, `KANJI_PIC_01..08.PNG`, `ACTIONFIELD/04last90.pak` `last90_kanji` `LGTX`)**: the 8 traditional Bagua trigrams (`震 巽 離 坤 兌 乾 坎 艮`). Evaluate in phase 6 whether to translate or keep as stylized onmyodo symbols (note: D5 default is translate all Japanese text unless owner agrees to keep).
- **`common.lz` & `ACTIONFIELD` 3D `LGTX` kanji**: `jin_moji_bou` (`防`, 3x in `common.lz`), `kaesi_moji` (`返`, 2x in `common.lz` + `EVENT`), `kiken_ki` (`危`) & `kiken_ken` (`険`) in `ACTIONFIELD/03tai_04.pak`.

### Group E — Event Cut-in Calligraphy (`EBTX`, `DATA/EVENT/`)
- **18 special-move vertical calligraphy banners** (`512×512` `PSMT8`, 2–6 copies each across `EVENT/`):
  - `04.PNG` (`邪五行滅衰` / `裂紙大逆剣`), `03.PNG` (`破軍孤影斬` / `弧月拳舞`), `02.PNG` (`怒涛斬魂剣` / `奮迅熱風旋`), `TRIPLE_SP_01.PNG` (`華押武威斬` / `舞突幻通斬`), `HORIN_01.PNG` (`十六夜欠落` / `浄化之産声`), `HORIN_02.PNG` (`風神降臨陣`), `FUSA_01.PNG` (`電光雷火撃` / `羽剣爆砕`), `FUSA_02.PNG` (`神翼合切剣`), `05.PNG` (`爆砕牙点穴`), `TRIPLE_SP_02.PNG` (`四方強襲斬`), `NAMAZU_01.PNG` (`鳴動震撼波` / `捨身爆砕身`), `NAMAZU_02.PNG` (`急々迫震戟`), `01.PNG` (`邪鬼滅殺砲` / `福福招来加神`), `SANEMARO_01.PNG` (`真槍三禁突` / `旋風演舞`), `SANEMARO_02.PNG` (`猿臂断固破碎`), `ISOROKU_01.PNG` (`金剛力弾球` / `灼熱気弾`), `ISOROKU_02.PNG` (`合掌爆殺`).
- **110 summon-intro single-character textures** (`128×128` `PSMT8`, 55 pairs of `<CHAR>_TOUJYOU_NN.PNG` + `_A.PNG` alpha/glow mask, 2x copies each across `EVENT/001..031`):
  - 8 shikigami summon titles drawn one character per 128×128 card (`白虎のコゲンタ`, `柊のホリン`, `雷火のフサノシン`, `白虎のランゲツ`, `秋水のナマズボウ`, `青龍のキバチヨ`, `榎のサネマロ`, `赤銅のイソロク`). In English, each card slot can hold a word/syllable or letter group cleanly across the 5–8 cards!

### Group F — Ending Staff Credits (9 pages, `LGTX` inside `EVENT/901/`)
- **9 full 512×512 credits textures** (`e_001`..`e_009`, `PSMT4` except `e_003` swizzled `PSMT8`) mapped onto 3D scrolling planes across `EVENT/901/ev901_01.pak` (`e_001..003`), `ev901_02.pak` (`e_003..006`), `ev901_03.pak` (`e_001..008`), and `ev901_04.pak` (`e_008..009`) — 17 total `LGTX` instances to patch!
- Per D3, credits are translated to English.

### Group G — Attract-mode Movies (`MOVIE/DEMO.PSS`, `DEMO1.PSS`, `DEMO2.PSS`)
- Three 10–12 s silent MPEG-2 gameplay demo videos with burned-in Japanese HUD (`キバチヨ`, `ランゲツ`, `コゲンタ`, `チャンス!!`, `2連斬`). No voices or subtitles; note for phase 6/9 whether to leave as attract footage or re-encode from patched gameplay.

## Redraws (phase 6)

`tools/gfx.py` holds the whole survey now. `gfx/<group>.tsv` says how each label is redrawn; `gfx/inventory.tsv` lists
every other texture as `none` (no Japanese) or `kept` (with the reason). `gfx.py check` fails on a texture in neither.
The survey above was made by eye and missed: 解 in `MENU_03`, 決 / 戻 in `SAMPLE.PNG`, the flying letters `horin_524`
(`EVENT/224`), the opening's trigrams `6501opka`..`6508opkh` (`ACTIONFIELD/05open01.pak`). All are redrawn.
Output: `build/gfx/en/<hash>.png`, same size and palette limit as the original; `build/gfx/index.tsv` gives each hash's
places on the disc for the build. Check in the game (phase 8): the two halves of the copyright line on credits page
`e_009`, the order of the 危 / 険 boards, special-move banners at the right edge of the camera, and small letters on
the round buttons.
