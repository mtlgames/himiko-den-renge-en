# Polish pass

Minor review findings, deferred to one pass at the end of phase 6 (`references/translation.md` §Review). Tick each
`[x]`: fixed, or `waived: reason`. The release script refuses to run while a line is unticked.

## b001 (review docs/reviews/b001.review.md)
- [ ] EVENT0/A_00@00FB1 - "the royal girls" drops "blood"; split the box: "...you'll meet the girls of royal blood!"
- [ ] EVENT0/A_00@010DB - "can become her" awkward; "Only an exceptional woman recognized by the gods of Yamatai can become the Himiko."
- [ ] EVENT0/A_00@00C66 - ひみこぉ？ double take: "Himikooo?"
- [ ] EVENT0/A_00@0141A - "shows up in me" vague: "if a girl's reflected in me"
- [ ] EVENT0/A_00@012D7 - too formal for Kutani: "I've got no clue."
- [ ] EVENT0/A_00@00515 - "This make" unnatural: "The craftsmanship, the design..."
- [ ] EVENT0/A_00@00611 - insistence lost: "I-I told you! Something weird!"
- [ ] EVENT0/A_00@00D54 - pouty stretch lost: "Geez, you're such a bruuute..."
- [ ] EVENT0/A_00@0026D - "descended" missing: "a Messenger of the Gods, who descended from another world"

## Wave 1 reviews (Minor sections of each report; tick each line inside the report's list as you go)
- [ ] docs/reviews/b002.review.md Minors (b002-b004, 16)
- [ ] docs/reviews/b005.review.md Minors (b005, b006, b008, 12)
- [ ] docs/reviews/b009.review.md Minors (b009, b010, b014, 19)
- [ ] docs/reviews/b015.review.md Minors (b015-b017, 17)
- [ ] docs/reviews/b018.review.md Minors (b018-b020, 36)
- [ ] docs/reviews/b021.review.md Minors (b021, b024, b025, 16)

## Wave 2 reviews
- [ ] docs/reviews/b007.review.md Minors (b007, b011, b012, 22)
- [ ] docs/reviews/b013.review.md Minors (b013, b022, b023, 44)
- [ ] docs/reviews/b026.review.md Minors (b026-b028, 15)
- [ ] docs/reviews/b029.review.md Minors (b029-b031, 27)
- [ ] docs/reviews/b032.review.md Minors (b032-b034, 19)
- [ ] docs/reviews/b035.review.md Minors (b035-b037, 20)
- [ ] docs/reviews/b038.review.md Minors (b038-b040, 18)
- [ ] docs/reviews/b041.review.md Minors (b041-b043, 15)
- [ ] docs/reviews/b044.review.md Minors (b044-b046, 51)
- [ ] docs/reviews/b047.review.md Minors (b047-b049, 17)
- [ ] docs/reviews/b050.review.md Minors (b050-b052, 27)
- [ ] docs/reviews/b053.review.md Minors (b053-b055, 11)
- [ ] docs/reviews/b056.review.md Minors (b056-b058, 20)
- [ ] docs/reviews/b059.review.md Minors (b059-b061, 56)

## Sweeps
- [ ] `~` for ～ (b053 review, Important there): the punctuation map allows `~` only for ♪; ～ is stretched letters
  or nothing. `grep -c "~" work/tl/*.out.tsv` found ~100 lines in session 29; fix each, merge --overwrite.
- [ ] Item names shortened to fit the 12/13-cell lists (session 30, b130: Amethyst Box, Seiryu Rock, Ajisai Vase, Hashi Rest, Silver Sticks, Hermit Charm ...): grep event dialogue that names these gifts and make it match the list name; if phase 7 widens store_item/info_equip, restore fuller names.
