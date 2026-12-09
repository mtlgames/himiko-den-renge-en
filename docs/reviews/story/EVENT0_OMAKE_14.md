# Story review: EVENT0_OMAKE_14 (Otoha's bonus scenes)

## Issues

### Critical
None.

### Important
These three lines share one cause. All four `そうですね` lines in this chapter have the same English, "It does.", which was written to answer 006EB ("The sea breeze feels great, huh?"). `docs/skill-gotchas.md` says batches are deduplicated by identical JP, so that answer was copied to every `そうですね` line. In the three places below it no longer answers what Kutani just said. Either give these lines their own English despite the dedup, or use one wording that fits all four (for example "Yes, indeed.").

- **EVENT0/OMAKE_14@007D7** – そうですね, agreeing that the shell is lovely – "It does." doesn't answer "That's kind of lovely...". – `Yes, it is.`
- **EVENT0/OMAKE_14@02F4D** – そうですね, agreeing that Kutani has no choice but to join the snowball fight – "It does." doesn't answer "Guess I've got no choice...", so her teasing beat is lost. – `I'm afraid so.`
- **EVENT0/OMAKE_14@03721** – そうですね, agreeing to grab every clam – "It does." doesn't answer "Let's grab every clam on this beach!". It's also the setup for her clam obsession in the tsunami gag. – `Yes, let's!`

### Minor
- **EVENT0/OMAKE_14@01955** – え？なにが？, asking what hasn't changed – After "It hasn't changed.", the reply "What is?" is ungrammatical. – `Huh? What hasn't?`
- **EVENT0/OMAKE_14@018F4** – そうかぁ？, Kutani doubting her remark – "Is it?" doesn't answer "Frolicking like a child...". – `Was I?` or `You think?`
- **EVENT0/OMAKE_14@038A5** – あそこにはあさりまで！, "and even asari over there!" – 0381D already said "a big clam", so "There are even clams" is illogical. The JP escalates from hamaguri to asari, and the English lost that, which weakens the gag where she keeps collecting. – `Oh! And a whole bed of little ones over there!`. 038CC can stay as it is ("Clam miso soup tonight, then!").
- **ふふふ / うふふ (Otoha's laugh)** – Her laugh varies with no difference in the JP: "Hehe" at 0049F, 0146A, 01BB4 and 01F89; "Heh heh" at 014EF and 02E11; "Oh, my..." at 0318A. "Heh heh" reads smug for her gentle voice. – Use "Hehe" throughout, or "Fufu" if she should have a distinct laugh.
- **EVENT0/OMAKE_14@007F6** – さざなみの音, the sound of small waves heard in the shell – "The sound of the ripples" is odd for a seashell. – `...the sound of the waves lapping...`
- **EVENT0/OMAKE_14@01F61** – お団子 on a 名月 (harvest moon) night, i.e. moon-viewing dumplings – Plain "dumplings" loses the custom (optional fix). – `...munch on some moon-viewing dumplings.`

## Assessment
`issue`: three copies of the deduplicated `そうですね` ("It does.") don't answer the line before them, breaking the flow of three scenes.

Otoha's voice is consistent all chapter: gentle, polite and motherly. Kutani stays a relaxed teen. The comic beats (Kinose's check-up, the snowball rematch, the Takatora aside, the tsunami) and the quieter ones (the crying, the sea that never changes) all keep their force.
