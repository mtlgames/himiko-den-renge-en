# Translator brief - Himiko-den: Renge (PlayStation, 1999)

You translate part of the Japanese script of Himiko-den: Renge into English for a fan patch. It is a dating and
strategy game in ancient Kyushu: Kutani, a present-day high-school boy, leads an army to restore the kingdom of
Yamatai and grows close to the women around him. Tone: warm, comic, romantic, with war drama.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before
the next. Do all translation yourself; do not dispatch subagents. Read long files in parts (offset/limit): an
output-trimming plugin replaces whole reads above ~4 KB with a stub.

## Read first
1. `docs/style-reference.md` - character voices and approved example pairs. Match this voice.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (full table in `glossary.md`; its Rulings and
   Style rules sections apply to every batch).
3. `docs/synopsis.md` - setting, who is who, script file order.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`
- form: `dlg` (one dialogue/narration entry: one or more boxes), `choice` (menu options, ` / ` between options),
  `plate` (one option on a fixed plate), `menu` (EXE/overlay strings: names, menus, help lines; speaker = the
  screen group).
- In the Japanese, ` / ` is a line break inside a box and `{wait}` ends a box (the player presses a button).
  `{12}`, `{0A}`, `%s`, `%d` and other `{..}` codes are control codes.
- speaker comes from the portrait id; a `?` marks a guess, and "(no portrait ...)" means Kutani, narration or a
  minor character: decide from the text.
- Lines are in story order (a file's id prefix is its scene, e.g. `EVENT1/FIE_C_02`): use neighbours for context.
  Each distinct Japanese line appears once; your English is reused wherever the same line recurs, so keep it
  context-neutral when the line is generic.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id exactly once, same order. Plain ASCII: straight quotes, `...`, `--`; no tabs
inside the English, no Japanese or fullwidth characters, no `\uXXXX`, never a backslash (the font draws it as a yen
sign), no `{` `}` except copied control codes.
- `dlg`: write each box as running prose; the tool word-wraps it at 32 characters, and a box shows at most 3 rows
  (about 90 characters). Keep every `{wait}` where the Japanese box ends, including the final one: the English must
  end with `{wait}` exactly when the Japanese does. If a box's English needs more than 3 rows, split it with an
  extra `{wait}` at a natural pause (allowed; never cut meaning to fit). Use ` / ` only to force a line break
  (a poem, a list, a stammer on its own line).
- `choice`: the options in order, separated by ` / `, each at most 32 characters.
- `plate`: at most 23 characters. `menu`: within the limit column (characters).
- Copy every other control code (`{12}`, `{0A}`, `%s`, `%d`) exactly, the same number of times.

To see how a box will look: `python -X utf8 tools/batches.py fit "your English{wait}"` (add `--form choice`).

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning. Don't add details the Japanese doesn't
  state; don't summarise or skip. Adapt wordplay so the joke still lands (no translator notes).
- Keep the speaker audible (docs/style-reference.md). JP register markers carry voice and must turn into English
  devices, not vanish: Iga's じゃ/のう ("eh?", "my boy"), Tadami's Kansai (うち/はん/や: "Kutani-han", "ain't",
  "y'know"), Seika's ですわ/わたくし (regal, "I shall"), Kouran's broken Japanese (broken English), Hae's stretched
  childish vowels. A line any speaker could have said is a mistake.
- Use names and terms exactly as in the glossary. Never abbreviate to fit: split the box with `{wait}` instead.
- Honorifics are kept, hyphenated: 九峪様/さま/サマ -> Kutani-sama, 九峪はん -> Kutani-han, さん -> -san,
  くん -> -kun, ちゃん -> -chan, 殿 -> -dono. 先生 as an address -> Sensei. Name order Western.
- Punctuation: 「」 -> "...", 『』 -> '...', …… / ・・・ -> `...`, ！？ -> `!?`, ♪ -> `~`. Stammers: "I-I...".
  Sound effects and gasps in English: "Hmph!", "Huh?", "Ah...!", "*Thud*" style for noises.
- Kutani's inner monologue (no portrait, thinking) stays first person, present-day teen voice.
- Repeated stock lines (greetings, "Kutani-sama...", "Yes.") stay identical every time they recur.

## `menu` batches (EXE/overlay strings)
- The speaker column is the screen group (docs/boxes.tsv says where it is drawn: `info_class` = unit class on the
  status screen, `map_castle` = castle name on the map, `kaku_skill` = duel skill, `council_msg` = council advice
  box, `tact_*` = battle screens). The limit is in characters per line; `{0A}` and ` / ` break lines.
- Names of people, castles and items must match the glossary. Castle names alone (陀斉城 on the map, 10 cells) drop
  "Castle": "Dazai". In sentences, `%s城` is a castle name the game fills in without 城: write "%s Castle".
- Fields are tight. Write the full English if it fits; if no full form fits, use the clearest short form that
  keeps the meaning (no dotted abbreviations if a short word exists) and report `LONG: id - full form` so the field
  can be widened in phase 7.
- Enemy generals with ateji names (魔狼牙, 麗魅羅) are romanised from the reading (Marouga, Reimira); spells and
  skills with set-phrase kanji names are translated ("凍てつく氷柱" -> "Freezing Icicles").

## Notes from earlier batches
- b123-b125 (D15): names and classes in the name/class tables get 12 cells (the info-screen fields are widened in
  phase 7). Never squeeze letters out of a name ("Kuzrans", "MokmSol"): write the full romanisation; if a class
  or title is over 12, use a real short word ("Archsorcerer", "Mokume Men"), never a vowel-dropped one.
- b001: never trim meaning to fit three rows ("the royal girls" for 王家の血を引く娘): add a `{wait}` box instead,
  and put it at a sentence break, not mid-sentence.
- b001: drawn-out endings (ひみこぉ？, 野蛮なんだからぁ) are part of the beat: "Himikooo?", "such a bruuute...".
- b001: Kutani's rough endings (ねえ/つかねえ/だろ) stay casual: "I've got no clue", not "I haven't the faintest".
- b005: Kouran's subject pronoun is "I", never "Me" ("I pick up, light get strong", "I understand!").
- b006/b018: check direction words: 気が荒い = bad-tempered (not skittish); 対九峪さま用 = anti-Kutani-sama (a
  weapon aimed at him, not built for him).
- b015: puns must survive into the punchline: the follow-up line has to correct what the setup line said.
- b015: 神の遣い and 神の御遣い are both "Messenger of the Gods" (glossary), never "envoy".
- b001: 火魅子 is one title: "the Himiko", never "these Himiko"; candidates are "Himiko candidates".

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
