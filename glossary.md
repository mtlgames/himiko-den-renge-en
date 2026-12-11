# Glossary - Himiko-den: Renge (PlayStation, 1999)

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
`tools/batches.py check` enforces the tables: when a JP term is in a line, one of its EN forms (split on ` / `) must
be in the English, and nothing from the Avoid column may be.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Kutani-sama, Tadami's Kutani-han). Name order: Western (given name first).
- Romanisation: no official English release; Hepburn without macrons (Kyushu, Kiyomizu), except Kouran (keeps the
  `ou` so it never reads as "Koran"). Place names that pun on real Kyushu places take the real place's reading.
- Credits: English.
- Register: modern, natural English with a light Japanese flavour (honorifics, Himiko, Yamatai); no translator notes.
- Abbreviations: never to fit. Full names and terms; the engine gets more boxes instead (a translator may add a
  `{wait}` box, see the brief).

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> '...' (titles of things) or "..." (quoted speech), …… / ・・・ -> `...`,
  ！？ -> `!?`, ～ / ー at a word's end -> stretched letters ("Kutani-samaaa") or nothing, ♪ -> `~`.
- ASCII only. Never a backslash (the font draws it as a yen sign). No `{` `}` outside the control codes.
- Stutters: lowercase after the hyphen ("Wh-what", "S-sorry", "Th-th-this"); "I-I'm" and names ("K-Kutani-sama")
  keep the capital (`polish.py stutter` sweeps it).
- Spelling: American (color, apologize), the house default for player-facing English.
- Voices: `docs/style-reference.md`.
- Honorific mapping: 様/さま/サマ -> -sama, さん -> -san, はん -> -han (Tadami's Kansai), くん/君 -> -kun,
  ちゃん -> -chan, 殿 -> -dono. 先生 as a form of address -> Sensei. 姉さん/姉上 -> "sis" / "sister" in context.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 九峪 | Kutani | | protagonist, modern high-school student; called 神の御遣い | |
| 雅比古 | Masahiko | | Kutani's given name | |
| 日魅子 | Himiko | | Kutani's childhood friend from the present day (not the title 火魅子) | |
| 伊万里 | Imari | | | |
| 上乃 | Agano | | Imari's friend (the game spells it あがの) | Ueno |
| 仁清 | Ninsei | | | |
| 星華 | Seika | | | |
| 亜衣 | Ai | | Seika's retainer, sister of Io and Ue | |
| 夷緒 | Io | | | |
| 羽江 | Ue | | youngest of the three sisters, inventor (機巧士); the game spells it ウエ (Ai/Io/Ue, D16) | Hae |
| 藤那 | Fujina | | | |
| 閑谷 | Kanya | | Fujina's retainer; the game spells it カンヤ (D16) | Shizutani |
| 志野 | Shino | | dancer (白拍子) | |
| 珠洲 | Suzu | | Shino's companion | |
| 織部 | Oribe | | | |
| 只深 | Tadami | | merchant, Kansai speech | |
| 香蘭 | Kouran | | martial artist from the continent | Koran |
| 紅玉 | Kogyoku | | Kouran's mother | |
| 清瑞 | Kiyomizu | | ninja (the game spells it きよみず) | Seizui |
| 伊雅 | Iga | | | |
| 天目 | Tenmoku | | | |
| 音羽 | Otoha | | | |
| 愛宕 | Atago | | | |
| 忌瀬 | Kinose | | herbalist (薬士); the game spells it キノセ, and B_10 puns on きのせい (D16) | Imase |
| キョウ | Kyo | | spirit of the Tenmakyo mirror | Kyou |
| 兎華乃 | Tokano | | Demon Rabbit queen | |
| 兎奈美 | Tonami | | | |
| 兎音 | Tone | | | |
| 魅土 | Mizuchi | | the game spells it ミヅチ (D16) | Mido |
| 永閃 | Eisen | | | |
| 永楽 | Eiraku | | | |
| 遠州 | Enshu | | | |
| 土岐 | Toki | | | |
| 寝太郎 | Netaro | | | |
| 重然 | Juzen | | the game spells it ジュウゼン (D16) | Shigenari |
| 虎桃 | Koto | | | |
| 砥部 | Tobe | | | |
| 嵩虎 | Takatora | | the game spells it タカトラ (D16) | Suko |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 耶麻台国 / 耶麻台 | Yamatai | | the fallen kingdom being restored | Yamataikoku |
| 狗根国 | Kukone | | the occupying empire | Kunekoku |
| 九洲 | Kyushu | | | |
| 枇杷島 | Biwajima | | | |
| 耶牟原城 / 耶牟原 | Yanbaru Castle / Yanbaru | | furigana in A_00: やんばる; the present-day dig is "the Yanbaru ruins" | Yamuhara |
| 陀斉城 | Dazai Castle | | | |
| 世振城 | Sefuri Castle | | | |
| 筑護城 | Chikugo Castle | | | |
| 比坂島城 | Hisakajima Castle | | | |
| 佐瀬帆城 | Sasebo Castle | | | |
| 野茂崎城 | Nomozaki Castle | | | |
| 縞原城 | Shimabara Castle | | | |
| 植生城 | Ueki Castle | | | |
| 飛田城 | Hita Castle | | | |
| 阿楚城 | Aso Castle | | | |
| 国咲城 | Kunisaki Castle | | | |
| 油布城 | Yufu Castle | | | |
| 沙駕関城 | Sagaseki Castle | | | |
| 重丘城 | Shigeoka Castle | | | |
| 貴千穂城 | Takachiho Castle | | | |
| 邦見城 | Kunimi Castle | | | |
| 火奈久城 | Hinagu Castle | | | |
| 雨草城 | Amakusa Castle | | | |
| 和潮城 | Washio Castle | | | |
| 鷹鍋城 | Takanabe Castle | | | |
| 壱来城 | Ichiki Castle | | the game spells it イチキ (D16); map labels: Ichiki (D17) | Iki |
| 米羅城 | Mera Castle | | | |
| 四尾城 | Shibi Castle | | the game spells it シビ (D16); map labels: Shibi (D17) | Shio |
| 海老乃城 | Ebino Castle | | | |
| 輪二塚城 | Wanizuka Castle | | | |
| 久指間城 | Kushima Castle | | | |
| 鹿谷城 | Kanoya Castle | | | |
| 国府城 | Kokubu Castle | | | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 火魅子 | Himiko | | the title of Yamatai's fire-wielding queen | |
| 火魅子候補 | Himiko candidate | | one of the girls of royal blood | |
| 神の御遣い / 神の遣い | Messenger of the Gods | | Kutani's title | |
| 天魔鏡 | Tenmakyo | | the mirror that brought Kutani | |
| 時の御柱 | Pillar of Time | | moves once there is a queen; opens the Tenketsu | |
| 天穴 | Tenketsu | | the hole between worlds the Pillar of Time opens | |
| 神の世界 | world of the gods / world of gods | | where Kutani came from; "world of gods" only in Kouran's broken speech | |
| 倭 | Wa | | the old name for Japan | |
| 初詣 | New Year's shrine visit / shrine visit / New Year's prayers / New Year / shrine / pray for victory | | dialogue varies the phrase by speaker; FIE_C_01/03@007A2/008AD fold 戦勝祈願で初詣 into "pray for victory" (they are already at the shrine) | |
| 稲妻落とし | Lightning Drop | | | |
| 緑青病 | Verdigris Disease | | | |
| 十三年寝太郎 | Thirteen-Year Netaro | | | |
| 戦車 | tank / Chariot | | "tanks" for the units dropped from the fortress (EVENT1/B_99); KAKU@80092EF0 is a special-move name, "Chariot" | |
| 天空人 | Sky People | | | |
| 魔兎族 | Demon Rabbit | | "the Demon Rabbit clan" | |
| 方術 | sorcery / Cast | | "Cast" only as the 4-cell battle command | |
| 方術士 | sorcerer | | | |
| 左道士 | Sado sorcerer / Sado Mage | | Kukone's dark sorcerers; "Sado Mage" only in 12-cell name/class fields (ranks: 習 Sado Novice, 成 Sado Adept, 長 Sado Chief, 将 Sado General, 監補 Sub-Overseer) | |
| 埴輪兵 | haniwa soldier | | clay soldiers | |
| 復興軍 | Restoration Army | | the Yamatai army | |
| 女王 | queen | | | |
| 女王候補 | candidate | | "candidate for queen" / "queen candidate" | |
| 耶麻台国軍 | Yamatai | | "the Yamatai army" | |
| 耶麻台王家 | Yamatai | | "the royal house of Yamatai" | |
| 総大将 | commander | | Kutani's post: "Commander" / "commander-in-chief" | |
| 魔界 | Demon World / demon realm | | | |
| 天界 | Heaven | | "Heaven", "the heavens", "heavenly realm" | |
| 人間界 | human world / human realm | | | |
| 魔人 | demon | | | |
| 飛竜 | wyvern | | | dragonfly |
| 七支刀 | Seven-Branched Sword / Shichishito | | "Shichishito" only in 13-cell item fields | |
| 紫香楽 | Shigaraki | | Kukone general | |
| 帖佐 | Chosa | | | |
| 東山 | Higashiyama | | | |
| 天穴 | Tenketsu | | the rift between eras (Kyo: "like a time tunnel") | |
| 時の御柱 | Pillar of Time | | | |
| 副王 | viceroy | | Iga's former post | |
| 倭 | Wa | | old name of Japan | |
| 隠れ里 | hidden village / Hideaway | | "Hideaway" as the map/menu place name (10-cell labels) | |
| ミー君 | Mii-kun | | Atago's pet snake | Mee-kun |
| 奴狼 | Doro | | | |
| 相馬 | Soma | | | |
| 蛇渇 | Jakatsu | | Kukone general | Dakatsu |
| 回青 | Kaisei | | name plate カイセイ (gfx/names.tsv 42) | |
| 趙次郎 | Chojiro | | | |
| 平八郎 | Heihachiro | | | |
| 鋼雷 | Korai | | | |
| 雲母 | Kirara | | | |
| 石川島源三 | Genzo Ishikawajima | | Oribe's late "old man", head of her thief gang | |
| 花火様 | Hanabi | | Seika's alias, Hanabi-sama (花火 alone is usually "fireworks") | |
| 討魔の鈴 | Demon-Quelling Bell | | | |
| 火魅子の鈴 | Himiko's bell | | "the bell" for 鈴 alone | |
| 竜人族 | dragonfolk | | | Dragon-folk |
| 仙族 | Immortal clan / Immortal | | the people who raised Fujina; "Immortal" alone only in 13-cell item names (仙族の指輪 Immortal Ring) | |
| 仙界 | Immortal Realm / Hermit | | "Hermit" only in short item names (仙界のお守り Hermit Charm, 13-cell list) | |
| 宗像神社 | Munakata Shrine | | | |
| 宗像三姉妹 | Munakata sisters | | | |
| 禍つ八嶋 | Magatsu Yashima | | | Cursed Eight Isles |
| 左道士監 | Overseer | | "Overseer of the Sado sorcerers" | |
| 天界の扉 | Gate of Heaven | | | |
| 機動要塞 | Mobile Fortress | | the Mobile Fortress 'Biwajima' | |
| 九峪王国 | Kingdom of Kutani | | | |
| 白拍子 | dancer | | | |
| 人形使い | puppeteer | | | |
| 勾玉 | magatama | | | |
| 総司令官 | supreme commander | | | |
| 親衛隊 | personal guard | | | |
| 第十三代火魅子 | thirteenth Himiko | | | |
| 耶牟原神殿 | Yanbaru temple | | | |
| 玄武 | Genbu | | the four beasts keep their Japanese names (short fields; summons "Shadow Genbu" for 裏・玄武) | Black Tortoise |
| 白虎 | Byakko | | | |
| 朱雀 | Suzaku | | | Vermilion Bird / Red Phoenix |
| 青竜 / 青龍 | Seiryu | | | Azure Dragon |
| 四天王 | Four Heavenly Kings / Big Four | | "Big Four" only in 12-cell fields | |
| 無限の笙 | Endless Sho | | the instrument that turns out to be the ruins | Infinite Sho |
| 天光環 | Celestial Ring | | 12-cell fields (store, item lists; the EXE spells it 天光還): Heaven Ring (D17) | |
| 山人 / 山人の里 | hill folk / Hill Folk / Hill Village / Hill Town | | Imari's people (ZMAP1); 10-cell map label: Hill Town (D17) | Hillmen |
| 魔獣界 | Demon Beast Realm | | | |
| 展望台 | observation tower | | town-building proposal | lookout tower |
| 運動会 | sports day | | town-building proposal | field day |
| 自警団 | neighborhood watch | | town-building proposal | town watch |
| 王様ゲーム | King Game | | | |
| じごろ | playboy | | the kids' running gag about Kutani | gigolo |
| 願掛け | prayer rite | | | |
| 姫神子 | Himemiko | | the Sky People's clan head who founded Yamatai (furigana ひめみこ); a title, not "princess-priestess" | princess-priestess |
| 氷貴将軍 | Frost General | | Chosa; with 飛燕将軍 Flying Swallow General (Korai), 日輪将軍 Sun General (Tenmoku), 月影将軍 Moonshadow General (Kirara) | Noble Ice General |
| 飛燕将軍 | Flying Swallow General | | | |
| 日輪将軍 | Sun General | | | |
| 月影将軍 | Moonshadow General | | | |
| 上将軍 | High General | | | |
| 出面 | Izumo | | punning place name, real reading (D11) | |
| 山都 | Yamato | | Kukone's capital | |
| お札 | talisman | | the weekly proposal resource (EVENT@80091D10 "talismans issued") | bills |
| 交番 | police box | | | guard post |
| 山手線ゲーム | category game / categories game / word game | | | Yamanote |
| 易棒 | divination stick / fortune stick | | Ai's fortune-telling stick (not a dowsing "divining rod"); item name "Fortune Stick" | divining rod / Divining |
| 気合 | Spirit / guts / heart | | "Spirit" for the battle gauge and its items/spells; "guts" in dialogue | |
| おまけもーど | Extras | | omake (bonus) menu plate, EVCG 238 | Bonus Mode / Omake |
| おんがく | Music | | omake menu plate | |
| イベント絵 | Event Art | | omake menu plate and gallery header (EVCG 238/239, 649-663) | Event CG |
| ムービー | Movies | | omake menu plate | |
