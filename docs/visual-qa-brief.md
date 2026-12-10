# Visual-QA reviewer brief - Himiko-den: Renge (PS1)

You review contact sheets from the translated build's screen tour and give each one a verdict. Read-only on
everything: you can't write files or run programs; the controller writes your verdict file from your last message.

## Inputs (in your prompt)
- A chunk: one `id<TAB>path` line per sheet (`work/qa/tour/<scene>/vqa.png`, more pages `vqa_2.png`..: frames from
  the warp on, one shot every 300 frames at full size, repeats dropped, frame number under each tile). Each tile is
  a pair: **left = the English build, right = the original Japanese disc at the same frame.** Read every sheet in
  it; none may be skipped. The id is `<scene>/vqa` (or `/vqa_2`..).
- `glossary.md` (names and terms; read it in parts with offset/limit, the file is long) and `tools/debug/scenes.tsv`
  (what each scene is: last column).

## How to look
- Read each sheet whole. When something on the left looks wrong, look at the right half of the same tile: if the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- The two halves need not line up exactly: the English build loads a little longer in places, and dialogue
  is advanced by a button pressed every 40 frames, so a tour stops at different lines. Judge what is on screen.

## Judge
An `issue` is any of:
- Japanese still visible (text, menus, labels, cards, plates drawn as pictures), except the standing art below;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box, a label, a title;
- garbage tiles, wrong or missing glyphs, stray pixels across letters, letters touching or overlapping;
- broken line breaks: a word split mid-line, a box ending mid-sentence with no continuation, a one-word last line;
- an empty box where the original shows text;
- a name that differs from `glossary.md`;
- a black or frozen screen where the original sheet moves on (say which frame).

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp, black frames between scenes;
- anything identical in the original's sheet (the same screen with English in place of Japanese is the point);
- kept as art on purpose (decision D5): the 火魅子伝 title logo, publisher/developer logos, the 天 emblem on
  costumes, signs and writing that are part of the scenery;
- save slots labelled "C01".."C99" (castle count; the save header has no room for more) and the TACT camera panel's
  "Tri, Square" (decision D19 and the session-38 defaults in `docs/status.md`);
- an English line shorter or longer than the Japanese, or wrapped differently: only overflow or a bad break is an
  issue;
- a debug-warp artefact the original shows too (the warp starts scenes without their normal lead-in).

## Verdicts
Your last message is the verdict file, one line per id in the chunk and nothing else:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which frame tile (its frame number), which text, what is wrong;
for ok, a few words on what the sheet shows).
