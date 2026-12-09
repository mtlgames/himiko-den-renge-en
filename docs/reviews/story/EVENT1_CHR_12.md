### Issues
#### Critical
(none)

#### Important
- `EVENT1/CHR_12@0309D` - う、羽江さん？あの煙は？ (Kutani stammers her name) - "Uh, H-Ue-san?" is left over from the D16 rename (Hae → Ue). The stutter now starts with a letter her name doesn't have, so it reads like a typo just as the carpet starts smoking. The JP う is the first sound of ウエ itself. - `U-Ue-san? What's that smoke?{wait}` (or `Uh, Ue-san? What's that smoke?{wait}`)
  - The same rename leftovers appear outside this chapter. A grep of `script/` finds them in these lines; I'm listing them for the controller and didn't judge them here:
    - `EVENT0/OMAKE_12` (same line)
    - `EVENT2/CHR_12@0309D`
    - `EVENT1/EVENT2 FIE_C_12` "H-Ue-chaaan" and "Heyyy, Haeee!" (the old name still appears in full there)
    - `EVENT1/EVENT2 REN_C_11` "H-Ue went to a group date...!?"

    Suggested sweep: `H-Ue` → `U-Ue`, `Haeee` → `Ueee`.

#### Minor
- `@01238` - ふー 助かった…… - "I'm saved..." is stiff for Kutani after the runaway Ginjiro. - `Phew... That was close...{wait}`
- `@00F25` - そういうときは (when it gets boring) - "When that happens" is vague. It's answering "that's boring". - `When I get bored, I switch / Ginjiro to manual and dig up / clams myself!{wait}`
- `@01967` - 用意……周到だな - "Well... aren't you prepared..." is a flat deadpan. - `Wow... you really came / prepared...{wait}`
- `@0330F` / `@03772` - それよりも - "More importantly" is stiff in Kutani's mouth both times. - `Don't "ehehe" me! Just get / off me already...{wait}` / `Told you it's fine, didn't I? / Anyway... these turned out / pretty good!{wait}`
- `@03EDE` - 羽江にはちょっと早いシチュエーションだな - Kutani says this to her face (she pouts in reply), so talking about her as "Ue" reads like an aside. Saying it to her also ties back to the "a little grown-up" tease at @03C29. - `This kind of situation's a / little too grown-up for you, Ue.{wait}`
- `@03BEB` - 設定的にどうかな - The fourth-wall joke works, but "character profile" is a bit clinical. - `...but does it really fit your / character design...?{wait}`
- `@03D9F` - つめたーい - The stretched vowel was dropped, which flattens Ue's voice here. - `Eek, it's coooold!{wait}`
- `@00E2A` vs `@029B5` - 対潮干狩り用… / 対九峪さま用… - Ue gives both inventions the same pompous naming pattern ("special anti-X model"). The second keeps it ("anti-Kutani-sama"), the first doesn't, so the echo is weaker. This is optional. - `It's fine! I left it to Ginjiro, / my Special Clam-Digging / Excavator!{wait}`

Everything else holds up:
- Ue's voice is consistent all chapter: stretched vowels, "Ehehe", "Hmph!", and third-person "Ue" exactly where the JP uses 羽江.
- Kutani stays casual and teasing.
- The punchlines land: the watermelons, the infomercial "manual AND my handprint", "Don't 'whyyy' me!", "Don't 'ehehe' me!", and the "same as always" outfit.
- The sweets scene keeps its emotional beat.

### Assessment
`issue` - the "H-Ue-san" stutter at @0309D is a leftover of the Hae → Ue rename, and it also appears in four other files.
