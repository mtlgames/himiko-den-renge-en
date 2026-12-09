# Polish pass

Minor review findings, deferred to one pass at the end of phase 6 (`references/translation.md` §Review). Tick each
`[x]`: fixed, or `waived: reason`. The release script refuses to run while a line is unticked.

## b001 (review docs/reviews/b001.review.md)
- [x] EVENT0/A_00@00FB1 - "the royal girls" drops "blood"; split the box: "...you'll meet the girls of royal blood!"
- [x] EVENT0/A_00@010DB - "can become her" awkward; "Only an exceptional woman recognized by the gods of Yamatai can become the Himiko."
- [x] EVENT0/A_00@00C66 - ひみこぉ？ double take: "Himikooo?"
- [x] EVENT0/A_00@0141A - "shows up in me" vague: "if a girl's reflected in me"
- [x] EVENT0/A_00@012D7 - too formal for Kutani: "I've got no clue."
- [x] EVENT0/A_00@00515 - "This make" unnatural: "The craftsmanship, the design..."
- [x] EVENT0/A_00@00611 - insistence lost: "I-I told you! Something weird!"
- [x] EVENT0/A_00@00D54 - pouty stretch lost: "Geez, you're such a bruuute..."
- [x] EVENT0/A_00@0026D - "descended" missing: "a Messenger of the Gods, who descended from another world"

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

## Wave 3 reviews (Important fixes merged as b133/b134, session 30)
- [ ] docs/reviews/b062.review.md Minors (b062-b064, 20)
- [ ] docs/reviews/b065.review.md Minors (b065-b067, 16)
- [ ] docs/reviews/b068.review.md Minors (b068-b070, 10)
- [ ] docs/reviews/b071.review.md Minors (b071-b073, 13)
- [ ] docs/reviews/b074.review.md Minors (b074-b076, 11)
- [ ] docs/reviews/b077.review.md Minors (b077-b079, 23)
- [ ] docs/reviews/b080.review.md Minors (b080-b082, 13)
- [ ] docs/reviews/b083.review.md Minors (b083-b085, 11)
- [ ] docs/reviews/b086.review.md Minors (b086-b088, 19)
- [ ] docs/reviews/b089.review.md Minors (b089-b091, 13)
- [ ] docs/reviews/b092.review.md Minors (b092-b094, 14)
- [ ] docs/reviews/b095.review.md Minors (b095-b097, 52)
- [ ] docs/reviews/b098.review.md Minors (b098-b100, 15)
- [ ] docs/reviews/b101.review.md Minors (b101-b103, 35)
- [ ] docs/reviews/b104.review.md Minors (b104-b106, 26)
- [ ] docs/reviews/b107.review.md Minors (b107-b109, 10)
- [ ] docs/reviews/b110.review.md Minors (b110-b112, 15)
- [ ] docs/reviews/b113.review.md Minors (b113-b115, 66)
- [ ] docs/reviews/b116.review.md Minors (b116-b118, 15; plus a Tenmoku voice row for docs/style-reference.md)
- [ ] docs/reviews/b119.review.md Minors (b119-b121, 57)

## EXE/overlay and fix-batch reviews (Important fixes merged as b177/b178, session 31)
- [ ] docs/reviews/b122.review.md Minors (b122-b124, 20)
- [ ] docs/reviews/b125.review.md Minors (b125-b127, 13)
- [ ] docs/reviews/b128.review.md Minors (b128-b130, 22)
- [ ] docs/reviews/b131.review.md Minors (b131-b133, 13)
- [ ] docs/reviews/b134.review.md Minors (b134, 1)

## Sweeps
- [ ] `~` for ～ (b053 review, Important there): the punctuation map allows `~` only for ♪; ～ is stretched letters
  or nothing. `grep -c "~" work/tl/*.out.tsv` found ~100 lines in session 29; fix each, merge --overwrite.
- [ ] Item names shortened to fit the 12/13-cell lists (session 30, b130: Amethyst Box, Seiryu Rock, Ajisai Vase, Hashi Rest, Silver Sticks, Hermit Charm ...): grep event dialogue that names these gifts and make it match the list name; if phase 7 widens store_item/info_equip, restore fuller names.
