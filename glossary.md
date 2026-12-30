# Glossary - Onmyou Taisenki: Byakko Enbu

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
Seeded from the finished sister project's glossary (Onmyou Taisenki Zeroshiki, GBA; decision D2) so the series reads
the same; `max` widths and row notes about OBJ sizes there are the GBA game's. Rows for things this game doesn't have
are harmless.

## Rulings (defaults taken, see docs/decisions.md)
- Honorifics: kept, hyphenated (Yakumo-san, Riku-kun, Mahoroba-sama); 先生 as a title = "-sensei", as a job = "teacher".
  Name order: Western (given name first). (D1)
- Romanisation source: official English names where they exist (none known for this series), else Hepburn without
  macrons: ソウタロウ Sotaro, リュージ Ryuji, ユーマ Yuma, ソーマ Soma. (D2)
- Credits: English. (D3)
- Register / flavour: keep light Japanese flavour (shikigami, Tojinshi, -san, onmyoji terms); speech quirks carried
  by English devices (see Style rules). Sound effects: plain words with ! ("Hah!", "Ugh...").
- Abbreviations: full names and terms everywhere, prefer engine changes over shortening (D4).

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> '...', … and ・・・ -> ..., ！？ -> !?, ～ -> drop or "~" only in sing-song
  speech, full-width ＨＰ -> HP.
- Furigana is dropped: the English needs none.
- Official product names keep their form: "EyeToy", "PlayStation 2", MEMORY CARD -> memory card (PS2).
- First-person markers carry voice: オレ = rough boy ("I", contractions, "ya", "gonna"); ボク = polite boy;
  ワシ / わし = old man ("my boy", "eh?", "hmm"); 拙者 = samurai ("this one", formal, "indeed"); マロ = courtly
  noble ("We"/"I" with old-fashioned diction, "most", "pray"); キサマ = hostile "you", "bastard"-level contempt only
  when the scene is vicious; ～ニャ = cat quirk ("-nya" kept at sentence ends, sparingly); ～べ / なんねぇべ =
  rural dialect (dropped g's: "ya can't go in there").
- Tutorial / system lines: short, direct, second person.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| リク | Riku | 45px | default player name; text uses {00C8} | |
| ヤクモ | Yakumo | | Tenryu Tojinshi | |
| コゲンタ | Kogenta | | Byakko (white tiger) shikigami | |
| マホロバ | Mahoroba | | | |
| マサオミ | Masaomi | | | |
| ユーマ | Yuma | | | Yuuma |
| ソーマ | Soma | | | Souma |
| ソウタロウ | Sotaro | | | Soutarou |
| リュージ | Ryuji | | | Ryuuji |
| モモ | Momo | | | |
| ナヅナ | Nazuna | | | |
| ミササ | Misasa | | | |
| ヤマセ | Yamase | | | |
| テル | Teru | | | |
| ヒロコ | Hiroko | | | |
| イッセイ | Issei | | | |
| オロチ | Orochi | | | |
| ランマル | Ranmaru | | | |
| ナギ | Nagi | | | |
| ウンリュウ | Unryu | | | |
| カゲロウ | Kagero | | | Kagerou |
| シラヌイ | Shiranui | | | |
| カムイ | Kamui | | | |
| ゲンタロウ | Gentaro | | shikigami | |
| ランゲツ | Rangetsu | | shikigami | |
| ブリュネ | Brune | | shikigami (Seiryu) | |
| フサノシン | Fusanoshin | | shikigami (Suzaku) | |
| リクドウ | Rikudo | | shikigami (Genbu) | |
| オニシバ | Onishiba | | shikigami | |
| ツイガ | Tsuiga | | shikigami; あか/くろ/しろ = Red/Black/White | |

Other shikigami and NPC names: Hepburn without macrons, as in `script/str_shikigami_names.json` and
`script/str_char_names.json` once translated (the tables are the reference).

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 京東町 | East Kyo Town | | 京 town names: direction + Kyo | |
| 京北町 | North Kyo Town | | | |
| 京西町 | West Kyo Town | | | |
| 京中町 | Central Kyo Town | | | |
| 京南町 | South Kyo Town | | | |
| 天神町 | Tenjin Town | | | |
| 伏魔殿 | Fukumaden | | the demon realm | |
| 鬼門塚 | Kimon Mound | | 鬼門 = Kimon (the demon gate) | |
| 太白神社 | Taihaku Shrine | | | |
| 太陰神社 | Taiin Shrine | | | |
| 御所 | the Gosho | | the palace | |
| 妙霊山 | Mt. Myorei | | | |
| 黄龍のいおり | Koryu's Hermitage | | | |
| 天流修練場 | Tenryu Training Hall | | | |
| 天流の分社 | Tenryu Branch Shrine | | | |
| 神流の隠れ家 | Jinryu Hideout | | | |
| 霊石塚 | Spirit Stone Mound | | | |
| 聖獣のほこら | Sacred Beast Sanctum | | ほこら = Sanctum | |
| 地流ビル | Chiryu Building | | | |
| 地流中継基地 | Chiryu Relay Base | | | |
| 謎の洞窟 | Mystery Cave | | | |
| 竹林 | bamboo grove / Bamboo Grove | | | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 式神 | shikigami | | never "familiar" | familiar |
| 闘神士 | Tojinshi | | shikigami fighters; plural Tojinshi | Toujinshi |
| 天流 | Tenryu | | faction | Tenryuu |
| 地流 | Chiryu | | faction | Chiryuu |
| 神流 | Jinryu | | faction | |
| 陰陽師 | onmyoji | | | |
| 宗家 | head family / Head of the Family / Grand Master | | head of a school | |
| 宗家さま / 宗家様 | Grand Master-sama / Head of the Family-sama | | D11: the title keeps its honorific | |
| 闘神士様 / 闘神士さま | Tojinshi-sama | | D11 (villagers' 闘神士様たち -> "you Tojinshi-sama") | Tojinshi folk |
| 闘神士さん | Tojinshi-san | | D11 | |
| 妖怪 | yokai | | | youkai |
| 邪気 | evil aura | | | |
| 聖獣 | Sacred Beast | | | |
| 白虎 | Byakko | | | |
| 朱雀 | Suzaku | | | |
| 青龍 | Seiryu | | | |
| 玄武 | Genbu | | | |
| 黄龍 | Koryu | | | |
| 相性 | affinity / matchup | | elemental matchup | |
| 連携攻撃 | combo attack / Combo | | | |
| 必殺技 | special move / special / super move | | | |
| 闘神符 | Tojin Talisman / talisman / TALISMAN | | the card game's cards; "Tojin Talisman" in headings, "talisman" in sentences | |
| 気力 | Spirit | | the gauge that pays for actions; Zeroshiki uses "spirit" too | |
| 体力 | HP | | D8 | |
| 気功 / 気合 | spirit | | same word as the gauge | |
| 威力 | Power / power | | | |
| 経験点 | EXP | | | |
| 印勝負 | Seal Battle | | button-mashing duel after a special move | |
| 印入力 | seal | | "seal mode" / "drawing seals" | |
| 通常モード | normal mode | | | |
| ナズナ | Nazuna | | Horin's partner, a shrine maiden | Naduna |
| 太刀花 | Tachibana | | Riku's surname (credits) | |
| 飛鳥 | Asuka | | Yuma and Soma's surname (credits) | |
| 大神 | Ohgami | | Masaomi's surname (credits) | Okami |
| 心の伏魔殿 | Heart Fukumaden | | chapter 1 stage | |
| 技の伏魔殿 | Skill Fukumaden | | chapter 2 stage | |
| 体の伏魔殿 | Body Fukumaden | | chapter 3 stage | |
| 極の伏魔殿 | Ultimate Fukumaden | | chapter 4 stage | |
| 心の秘石 | Mystic Stone of Heart | | | |
| 技の秘石 | Mystic Stone of Skill | | | |
| 秘石 | Mystic Stone / stone | | | |
| 究極の力 | ultimate power | | the lure of the plot: same words every time | |
| 見参 | at your service | | the summon line: "Horin of Holly, at your service!" | |
| 式神降神 | Shikigami, descend | | Nazuna's one-breath version of the summon chant | |
| 桃源郷 | Peach Blossom Paradise | | chapter 1 area | |
| 沈黙の社 | Shrine of Silence | | chapter 1 boss area, versus map | |
| 天守閣 | Castle Keep | | 伏魔殿天守閣 = Fukumaden Castle Keep | |
| 太極神像 | Taiji Colossus | | chapter 3 boss area, versus map | |
| 奥義の間 | Hall of Mysteries | | chapter 4 boss area, versus map | |
| 伏魔殿浅層 | Upper Fukumaden | | versus map: the shallow level | |
| 封印突破 | Seal Breaker | | minigame | |
| 罠回避 | Trap Dodge | | minigame | |
| 葉切り | Leaf Cutter | | minigame | |
| 連撃乱舞 | Combo Frenzy | | minigame | |
| 祭壇 | altar | | | |
| 霊石 | spirit stone | | | |
| 符 | talisman | | | |
| 経験値 | EXP / experience | | | |
| ＨＰ | HP | | | |
| 陰陽道 | Way of Onmyo | | | |
| 印 | seal | | the hand seals the player uses in battle | |
| 楓族 | Maple clan | | kind (族) names: English meaning + "clan" | |
| 消雪族 | Snowmelt clan | | | |
| 雷火 | Thunderfire | | kind; "Fusanoshin of Thunderfire" | |
| 式点 | Shiki Points / Shiki Pts | | the seal gauge shown under HP; "Shiki Pts" only on the status-screen label 129178 (48 px OBJ, flagged D10) | |
| ドライブ | Drive | | the device that holds shikigami | |
| 式・神・降・神 | Shiki-gami, des-cend! | | summon chant, syllables split as in JP | |

## Shikigami names
From `script/str_shikigami_names.json` (names already listed under Characters are not repeated). D2 Hepburn without
macrons drops long-vowel ウ/オ (Tobee, Kofuku, Juzo); the comic suffix ベエ is kept as "-bee" (Tobee, Kujirabee,
Mingobee, Tarobee/Jirobee), not "-be", so it reads as the old "-bei/-bee" nickname rather than the English word "be".

| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ワニュウドウ | Wanyudo | | | Wanyuudou |
| カマイタチ | Kamaitachi | | | |
| コロポックル | Koropokkur | | | |
| トラブシン | Torabushin | | | |
| ツイガあか | Tsuiga Red | | | |
| ツイガくろ | Tsuiga Black | | | |
| ツイガしろ | Tsuiga White | | | |
| カブトオウ | Kabuto-O | | | |
| ココトウ | Kokoto | | | |
| ラクサイ | Rakusai | | | |
| クロイチ | Kuroichi | | | |
| コウフク | Kofuku | | | Koufuku |
| ジャジャ | Jaja | | | |
| リュウコン | Ryukon | | | Ryuukon |
| ヒフミヨ | Hifumiyo | | | |
| アンジ | Anji | | | |
| ヒヨシノ | Hiyoshino | | | |
| ダイカク | Daikaku | | | |
| ミユキ | Miyuki | | | |
| イツム | Itsumu | | | |
| ライザ | Raiza | | | |
| ニンクロウ | Ninkuro | | | Ninkurou |
| ヤタロウ | Yataro | | | Yatarou |
| コンゴウ | Kongo | | | Kongou |
| マガホシ | Magahoshi | | | |
| ナナヤ | Nanaya | | | |
| キバチヨ | Kibachiyo | | | |
| フウライ | Furai | | | Fuurai |
| ジョニザ | Joniza | | | |
| ホウシュン | Hoshun | | | Houshun |
| カニエモン | Kaniemon | | | |
| ガンゾウ | Ganzo | | | Ganzou |
| ライデン | Raiden | | | |
| ミンゴベエ | Mingobee | | | |
| ホリン | Horin | | | |
| エレキテル | Elekiter | | | |
| イザヨイ | Izayoi | | | |
| ルリ | Ruri | | | |
| ツルヤッコ | Tsuruyakko | | | |
| ベニマル | Benimaru | | | |
| コマキ | Komaki | | | |
| ミソヒト | Misohito | | | |
| バラワカ | Barawaka | | | |
| マスラオ | Masurao | | | |
| ムミョウ | Mumyo | | | Mumyou |
| オトチカ | Otochika | | | |
| タンカムイ | Tankamui | | | |
| ツクモ | Tsukumo | | | |
| ゲンパク | Genpaku | | | |
| カンタロウ | Kantaro | | | Kantarou |
| エビヒコ | Ebihiko | | | |
| フジ | Fuji | | | |
| コロク | Koroku | | | |
| ジャクヤ | Jakuya | | | |
| トウベエ | Tobee | | | Toubee |
| ナマズボウ | Namazubo | | | Namazubou |
| チヨロズ | Chiyorozu | | | |
| ネネ | Nene | | | |
| シラトリ | Shiratori | | | |
| クレナイ | Kurenai | | | |
| クラダユウ | Kuradayu | | | Kuradayuu |
| イソロク | Isoroku | | | |
| コマチ | Komachi | | | |
| チュウキチ | Chukichi | | | Chuukichi |
| ズクマル | Zukumaru | | | |
| サネマロ | Sanemaro | | | |
| クジラベエ | Kujirabee | | | |
| ジュウゾウ | Juzo | | | Juuzou |
| コタロウ | Kotaro | | | Kotarou |
| タカマル | Takamaru | | | |
| ゴローザ | Goroza | | | |

## Special moves
Same English in the move lists, the talisman list, the spoken line 12247 and the cut-in graphics. The rows with
"(Zeroshiki)" were already in that patch.

| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 破軍孤影斬 | Army-Breaker Shadow Slash | | Kogenta, Heart | |
| 怒涛斬魂剣 | Raging Soulcutter | | Kogenta, Skill | |
| 弧月拳舞 | Crescent Fist Dance | | Kogenta, Body | |
| 華押武威斬 | Signature Might Slash | | Kogenta, unique; 華押 is a signature flourish | |
| 十六夜欠落 | Waning Izayoi Moon | | Horin, Heart | |
| 浄化之産声 | Purifying First Cry | | Horin, Skill (Zeroshiki) | |
| 風神降臨陣 | Wind God's Advent | | Horin, Body | |
| 羽剣爆砕 | Feather Blade Burst | | Fusanoshin, Heart | |
| 電光雷火撃 | Lightning Thunderfire Strike | | Fusanoshin, Skill (Zeroshiki) | |
| 神翼合切剣 | Divine Wing Cleaver | | Fusanoshin, Body | |
| 邪鬼滅殺砲 | Demon-Slayer Cannon | | Kibachiyo, Heart | |
| 福福招来加神 | Fortune God's Blessing | | Kibachiyo, Skill | |
| 奮迅熱風旋 | Furious Heat Cyclone | | Kibachiyo, Body | |
| 舞突幻通斬 | Phantom Dance Thrust | | Kibachiyo, unique | |
| 灼熱気弾 | Scorching Spirit Shot | | Isoroku, Heart | |
| 金剛力弾球 | Diamond Might Ball | | Isoroku, Skill (Zeroshiki) | |
| 合掌爆殺 | Praying Palms Blast | | Isoroku, Body | |
| 旋風演舞 | Whirlwind Dance | | Sanemaro, Heart | |
| 真槍三禁突 | True Spear Triple Thrust | | Sanemaro, Skill (Zeroshiki) | |
| 猿臂断固破砕 | Resolute Ape-Arm Crusher | | Sanemaro, Body | |
| 邪五行滅衰 | Evil Five Elements Ruin | | Rangetsu, Heart | |
| 裂紙大逆剣 | Paper-Rend Treason Sword | | Rangetsu, Skill (Zeroshiki) | |
| 爆砕牙点穴 | Fang Burst Pressure Point | | Rangetsu, Body | |
| 四方強襲斬 | Four-Way Assault Slash | | Rangetsu, unique | |
| 捨身爆砕身 | Sacrificial Body Blast | | Namazubo, Heart | |
| 鳴動震撼波 | Rumbling Quake Wave | | Namazubo, Skill | |
| 急々迫震戟 | Rushing Quake Halberd | | Namazubo, Body | |

## Shikigami clans
One English word or pair per clan, as in Zeroshiki. Titles read "Horin of Holly".

| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 椿 | Camellia | | | |
| 芽吹 | Sprout | | | |
| 青錫 | Blue Tin | | | |
| 消雪 | Snowmelt | | | |
| 榎 | Hackberry | | Sanemaro | |
| 大火 | Blaze | | | |
| 繁茂 | Overgrowth | | | |
| 赤銅 | Copper | | Isoroku | |
| 甘露 | Nectar | | | |
| 楓 | Maple | | | |
| 癒火 | Healfire | | | |
| 豊穣 | Harvest | | | |
| 白銀 | Silver | | | |
| 秋水 | Autumn Water | | Namazubo | |
| 柊 | Holly | | Horin | |
| 埋火 | Embers | | | |
| 霜花 | Frost Flower | | | |
| 黒鉄 | Black Iron | | | |
| 凝寂 | Stillness | | | |

## Decisions from earlier batches
None in this game yet. The b-numbers below are Zeroshiki's batches, kept for voices and wording; its {00XX} codes don't
exist here.
- b001-b004 (contract scenes): けいやくした -> "You formed a contract with X."; けいやく -> contract; だんな -> "boss";
  item quotes keep "..." ("honey", "sake", "gold koban", "Peacock Fan", "Silver Sake Cup", "Golden Arrow").
- Shikigami voices so far: Goroza rough ("boss", dropped g's); Takamaru/Kotaro solemn; Bannai polite; Juzo/Fuji
  samurai "this one"; Kujirabee/Genpaku old man ("my boy", "eh?"); Sanemaro courtly "We/thou ... ojaru";
  Zukumaru/Masurao Kansai hustler ("pal", "ya"); Isoroku Satsuma ("lad", "I reckon"); Kuradayu archaic diviner;
  Chiyorozu sultry ("darlin'"); Namazubo DJ ("the great me", "Yo!"); Onishiba drifter ("this fella", "boss");
  Kantaro country boy ("y'know!" for っしょ); Brune soldier ("sir!"); Otochika baby-talk genius ("it iz", z for s);
  Komachi/Komaki/Jakuya bratty ("Stuuupid!").
- Shikigami kinds (str_shikigami_kinds) get English meanings: 霜花 Frost Flower, 埋火 Embers, 柊 Holly, 秋水 Autumn
  Water, 白銀 Silver, 豊穣 Harvest, 癒火 Healfire (one word like Thunderfire: the shikigami page header needs it in 3 cells), 楓 Maple, 甘露 Nectar, 赤銅 Copper, 繁茂 Overgrowth, 大火 Blaze,
  榎 Hackberry, 消雪 Snowmelt, 青錫 Blue Tin, 芽吹 Sprout, 雷火 Thunderfire, 椿 Camellia, 凝寂 Stillness, 黒鉄 Black
  Iron; 麒麟/白虎/朱雀/青龍/玄武 keep their names (Kirin, Byakko, Suzaku, Seiryu, Genbu). The 32 px menu cells need
  engine work (phase 7) for these.
- b005-b009: item gets 『X』を手に入れた -> "You got{0000}the 'X'!" (capitalised item names: 'Honey', 'Gold Koban',
  'Sake', 'Peacock Fan', 'Fish', 'Earth Scroll', 'Silver Sake Cup', 'Golden Arrow', 'Snake Fang', 'Bamboo Leaves',
  'Seashell', 'Rainbow Stone', 'Momo's Lunch Box'); give prompts 「X」を、わたす？ -> 'Hand over the "X"?'.
- b010-b015: 四転王 -> "the Four Kings" (Mahoroba's: Kagero, Unryu, Nagi, Shiranui); 地流産業 -> "Chiryu Industries";
  京南ダム(湖) -> South Kyo Dam (Lake); 巫女 -> shrine maiden; ネング -> rice tax; 朝廷 -> the Imperial Court; ～どの ->
  "-dono" (Teru, Unryu); 降神 alone -> "descend"; trainer tally 通算で{00CB}勝 {00CC}敗 -> "Total: {00CB} wins,
  {00CC} losses."; 'Ryuji's Lunch Box'. Mahoroba speaks with the royal "We/Us". Voices: Ryuji rough health nut
  ("ya", veggies); Misasa rough girl ("Hyahaha"); Nakamura rural ("I am!", "shaddup", だ); Teru polite, always
  hungry; Otsuwa crone ("thou", "dearie", "Feh feh feh"); kid 0069 creepy ("Kikekekeke"); Ikejiri salaryman
  (courteous sales talk); 0072 woman "hon"; Ranmaru samurai "this one"/"thou"; Nagi Tosa dialect ("ye", "it were");
  0018 farmer ("Oh, what a fix, what a fix...").
  Honorific on the player's name is hyphenated ({00C8}-kun, {00C8}-dono): allowed, it is not an ordinal.
  Kinds as clans: 黒鉄族 Black Iron clan, 榎族 Hackberry clan, 柊族 Holly clan, 青錫族 Blue Tin clan, 癒火族 Healing
  Fire clan, 青龍族 Seiryu clan. 村井ヒロコ = Hiroko Murai (Murai-san). ソウタロウおじいちゃん = Grandpa Sotaro.
  Voices: Tsuruyakko brassy princess ("kiddo", "ya"); Ruri sultry ("little boy"); Izayoi/Kaniemon/Kabuto-O archaic
  "thou/thee"; Elekiter/Mingobee/Kofuku party guys ("man", dropped g's); Horin Kyoto sharp tongue ("ya", "dear");
  Raiden/Kongo/Rakusai old men ("my boy", "eh"); Itsumu である tic -> "so it is / so I do"; Jaja ぞよ tic -> ", I say";
  Hiyoshino せっちゃ lisp -> "thith one"; Ryukon polite "So sorry"; Kogenta rough ("ya", "trainin'", "the great me").
  Names: カブトオウ Kabuto-O, エレキテル Elekiter, ツイガ黒/赤 Tsuiga Black/Red.
- b016-b020: 大・降・神 -> "Great-Des-cent" (Koryu's one-time power-up, split like the summon chant); オーブ -> orb,
  霊玉 -> spirit orb; X のほこら -> "X Sanctum" (Byakko/Genbu/Seiryu/Koryu Sanctum); X の村 -> "X Village";
  聖獣の祭壇 -> "Sacred Beast Altar" (also the system prompt "Go to the Sacred Beast altar?"); 式神界 -> shikigami
  realm; 人間界 -> human world; 前「地流」宗家 -> former "Chiryu" Grand Master (Mahoroba); 四聖式神 -> Four Holy
  Shikigami; 修羅 -> "the path of war" / war demon; 一門のかんばん -> "my school's name"; どこかで、扉が開いたようだ ->
  "It seems a door opened somewhere."; よくぞ来た -> "So you have come!". Faction names keep their 「」 quotes.
  Voices: Yakumo friendly mentor (ボク, "Hahaha"); Nazuna cheerful shrine maiden ({00C8}-san, "Here I gooooo!");
  Gentaro (Kogenta's senior, "little brother in training") gruff-formal, calls the player {00C8}-dono; Koryu old hermit
  ("Fefefe", "my boy", "eh"); Kotaro solemn; Genbu villager rural ("ain't", "dooo!"); Shiran (シラン = 知らん pun:
  "Dunno..." / "Shiran", "The world's going to the dogs").
- b021-b026: stats 攻撃力 Attack, 防御力 Defense, 加護力 Guard, 妖力 Power, 素早さ Speed (str_system cells 32/48 px);
  術 (status arts) -> arts; conditions 睡眠 Sleep, 呪縛 Bind, 毒 Poison, 石化 Petrify, 呪い Curse, 混乱 Confusion,
  魅了 Charm, 一撃死 Instant Death, ＨＰ吸収 HP Drain, 幻影 Phantom, カウンター Counter; battle message pieces that
  follow a name/number start with a space (" damage!", " was defeated!"); 【】 -> [ ]; ability multipliers "x1.5" on
  row 2 (`\n`); 地下ＮＦ -> (BNF); かみかくし -> spirited away; マホロバ封印 -> "Mahoroba... SEAL!"; Kyoto maiko
  (～やっこ, どす) -> polite "dear"; ヒロシです -> "It's Hiroshi..." (comedian gag); おねえさん tag -> "Lady".
  Hiroko reveals she belongs to a third power (neither Tenryu nor Chiryu: the Jinryu).
- b029-b033 (shikigami battle quotes 03-08): named weapons/skills (str_skills, b037 must match): ラ・マルセイエーズ
  La Marseillaise, 雷鳴王 Thunder King, 稲妻王 Lightning King, 西海道虎鉄 Saikaido Kotetsu, 紅星 Crimson Star, 瑠璃蓮華
  Lapis Lotus, 我妻誉 Agatsuma Homare, 虎の巻 Tiger Scroll; 錫杖 monk's staff, 念珠 prayer beads, 小槌 little mallet,
  鎌 sickle, ボーガン crossbow. Voices: でちゅ baby-talk genius = z for s ("iz", "brainz"); せっちゃ knight = th-lisp
  ("thith one", "ith"); あちき = "hon"; Yo!/Hey! DJ = "the great me"; あっし = "boss"/"ya"; のぅ old man = "eh";
  どす = "dear"; っしょ = "y'know"; ごわす = "lad", "I will"; ぞよ = ", I say"; である = "so it is"; であります
  soldier = "sir!". ♪ and ～ dropped.
- b034-b041 (quotes 08-10, tech quotes, techniques, skills, weapons, system, tutorial): 相性 always "affinity"
  (lint wants the word; "affinities" fails); 属性 element (Fire/Water/Earth/Wood/Metal); 空間 the field ("Make the
  field Fire"); 相殺 clash ("The clash has sealed my action"); 控え reserve; 入れ替え/交替 swap (out); ＳＰ kept "SP";
  技 move; X の術 -> "X Art" (Bind Art, Power Up Art); 陰陽X weapons -> "Onmyo X"; 経験値 EXP; tutorial help menu
  【交替】【一覧】【逃げる】【防御】【攻撃】 -> [Swap] [List] [Run] [Guard] [Attack] (Drive actions, also in Bannai's
  lecture); kinds/names as in `script/str_shikigami_kinds.json` / `str_shikigami_names.json` (names table below).
  Voices: たい/ごわす Kyushu -> "lad"; ニャ cat girl -> "meow"; ネネ = Nene (third person); マロ+ござる -> "Maro ... it
  shall"; でっせ/やさかい Kansai -> "pal"/"ya". Polish candidates: 羅知鱈喪来 kept as "Rachi Tara Morai"; 鯔驚 "Mullet
  Shock"; 茶子菜々 "Chako Nana" (readings unsure).
- Puns: 誇り/埃 (pride/dust) -> "pride" / lion pride; 鯛/恋 quiz kept as "koi"... love (polish candidate).
- Reviewer pass (b042 fixes): 宗家さま = "Grand Master-sama", 闘神士さん = "Tojinshi-san" (D1 honorifics apply to titles
  too); weapon names inside battle quotes use the str_skills English (Big Dipper Crossing, Pressure-Point Horn,
  Blazing Flight, Dragon Wrath Fang); items 金の矢 Golden Arrow, 笹 Bamboo Leaves, お弁当 "Lunch Box" (Ryuji's/Momo's),
  回天三八式改 Kaiten Type 38 Modified; 逆天砲武嵐 = "Comeback Home Run" (逆転ホームラン pun); 交替 always "swap",
  never "switch" (かえる "switch" is fine); Bannai's lectures and old-man quotes keep a light "my boy"/"eh" marker.
