### Issues

#### Critical
None.

#### Important
None.

#### Minor
- **EN speaker metadata (not player-visible)**: The extractor labels every line from `0DAA0` to `0E008` as "Atago". These lines are really about eleven different characters, each giving a three-line reply to a proposal: accept, reject, then "not enough talismans". The voices tell them apart: Fujina, Kouran, Tadami, probably Kiyomizu, Seika, probably Agano, probably Shino, Imari, Ue, a rough-spoken character (Oribe?), a soft polite one (Io or Otoha?), and Atago. `0E26B` and `0E2DC` are labelled "Kyo", but the Kansai speech (でっか, ええ男やないの, 話だけでも聞いてや) makes them Tadami's first meeting with Kutani. The English already uses the right voices, so nothing in-game is wrong. `UNSURE:` the speaker tagging for N0 should be fixed so later passes don't apply Kyo's or Atago's voice to these lines.
- **0DC25** - 仕方あるまいな - If this set is Kiyomizu (ふん……当然だな / 役に立たんヤツだ), the contraction breaks her row in the style reference, which uses this exact phrase as its example. - "It cannot be helped..."
- **0DC40** - 役に立たんヤツだ - Same character: "you're / useless" uses a contraction. - "...Honestly... you are / useless."
- **0DC86** - さすが九峪様ですわ - Seika's ですわ register reads more proper without the contraction. - "Just as I would expect of you, / Kutani-sama."
- **0DDA5** - 困った人ですね…… - Probably Shino. "You are a troublesome one..." sounds stiff; her row calls for gentle, mature teasing. - "...Oh? Kutani-sama? It seems we / lack the talismans. What a / troublesome man you are..."
- **0E2DC** - なあ、なあ、ええやろ、なあ、なあ - Tadami's pushy Kansai sales pitch goes flat at "it's fine, right?". - "Now that we've finally met, at / least hear me out. C'mon, c'mon, / whaddya say? C'mon, c'mon!"

### Assessment
`ok` - Each character's three proposal replies keep their own voice (Fujina's drinking, Kouran's broken English, Tadami's Kansai, Seika's prim register, Ue's and Atago's stretched vowels), and Tadami's pushy first meeting with Kutani works as a comic beat; what's left is a few contractions and speaker labels the extractor got wrong.
