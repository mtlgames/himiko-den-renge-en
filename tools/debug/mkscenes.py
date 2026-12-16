"""Regenerate tools/debug/scenes.tsv: one scene per EVE script (each disc's own copy) plus the overlay screens.

  python -X utf8 tools/debug/mkscenes.py

Pokes per family come from tools/debug/evevars.py (v3.1 is the turn counter the talk scripts branch on):
FIE_C needs a turn its talks exist for, or the script ends at once. Hand-made scenes (HAND) are kept as listed.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools/debug/scenes.tsv"
COLS = ["scene", "disc", "folder", "eve", "ovl", "frames", "poke", "press", "sav", "note"]

# scene, disc, folder, eve, ovl, frames, poke, press, sav, note. press: a route played once the scene is ready
# (tools/debug/warp.lua PRESS); sav: memory card for slot 1, repo-relative.
HAND = [
    ("title", 1, 0, "", 6, 11000, "", "", "", "title screen (OPENING reloaded)"),
    ("staff1", 1, 0, "", 7, 12000, "", "", "", "staff roll, disc 1"),
    ("staff3", 3, 2, "", 7, 12000, "", "", "", "staff roll, disc 3 (STAFF.CHM differs)"),
    ("zmap2", 2, 1, "", 1, 12000, "", "", "", "world map, first half"),
    ("zmap3", 3, 2, "", 1, 12000, "", "", "", "world map, second half (faction card first)"),
    ("tact", 2, 1, "", 3, 12000, "", "", "", "tactics battle"),
    ("kaku", 2, 1, "", 4, 12000, "", "", "", "KAKU real-time battle (leftover debug setup menu first)"),
    # B_/C_ scripts also run under EVENT.BIN (OPENING can name \B_00.EVE): their branch for that case holds
    # lines the ZMAP-run scene never reaches (session 66, text coverage).
    ("b_00_1ev", 2, 1, "B_00", "", 20000, "", "", "", "B_00 under EVENT.BIN"),
    ("c_00_2ev", 3, 2, "C_00", "", 20000, "", "", "", "C_00 under EVENT.BIN"),
    ("c_14_2ev", 3, 2, "C_14", "", 20000, "", "", "", "C_14 under EVENT.BIN"),
    ("c_15_2ev", 3, 2, "C_15", "", 20000, "", "", "", "C_15 under EVENT.BIN"),
]
# evcg_N: any EVCGDATA card N shown full screen. OMAKE_B (the disc-swap prompt) picks EVCG 646/647/648 by the disc
# it wants; from a warp it takes the 648 (DISC 3) branch, whose op at 0x4F (89 88 02) is patched to show N. Used for
# cards whose own scene is hard to reach: the ZMAP1 tutorial ones (army 665-667, HUD 230/231) stall the emulator
# when its sections are called straight from a warp.
for _h in (646, 647, 142, 143, 230, 231, 238, 240, 665, 666, 667, 649, 653, 660, 239, 228, 249):
    HAND.append((f"evcg_{_h}", 1, 0, "OMAKE_B", "", 12000, f"s0x4F=89{_h & 0xFF:02X}{_h >> 8:02X}", "", "",
                 f"OMAKE_B patched to show EVCGDATA entry {_h}"))
# scroll_N: the 4-bit story scrolls, shown by op 9E (task type 21; 9E 08 = 87 in ZMAP1, 9E 07 = 167 Chosa's letter
# in C_18, disc 3), panned rightward 1 px per 8 frames: the same OMAKE_B op patched to `9E k 08` (08 = nop).
for _h, _k, _f in ((87, 8, 18000), (167, 7, 20000)):
    HAND.append((f"scroll_{_h}", 1, 0, "OMAKE_B", "", _f, f"s0x4F=9E{_k:02X}08", "", "",
                 f"OMAKE_B patched to run story scroll {_h} (op 9E {_k:02X})"))
# strip_N: location strips and boss plates, which scripts load with op 9A x y N and draw column by column with op
# 9B x y u v w h (six constant expressions, `10 lo hi 00` each; B_00, C_00, N3, ZMAP1). OMAKE_B's op at 0x4F is
# overwritten with its card, 93, the load, one 9B per column (laid side by side from x 16) and a long wait (90 FFF).
STRIPS = {222: [(0, 32, 72)], 223: [(0, 24, 72)], 224: [(0, 32, 104)], 226: [(0, 32, 72)], 227: [(0, 32, 112)],
          251: [(0, 24, 144)], 253: [(0, 40, 112)],
          41: [(0, 24, 120), (24, 16, 88), (40, 32, 72)], 101: [(0, 32, 144), (32, 32, 120)],
          103: [(0, 24, 144), (24, 24, 88), (48, 24, 104), (72, 24, 96)],
          129: [(0, 24, 128), (24, 24, 64), (48, 24, 96)],
          159: [(0, 24, 136), (24, 32, 72), (56, 32, 88), (88, 40, 72)],
          161: [(0, 24, 128), (24, 20, 64), (44, 20, 104), (64, 24, 64)],
          163: [(0, 16, 80), (16, 16, 48), (32, 24, 72), (56, 24, 56)],
          174: [(0, 16, 112), (16, 16, 112), (32, 24, 120), (56, 24, 96)],
          176: [(0, 24, 120), (24, 24, 120), (48, 24, 128), (72, 32, 64)],
          180: [(0, 24, 48), (24, 16, 112), (40, 24, 88), (64, 24, 56)]}   # N3 0x1723 (disc 3), 翌日 caption


def _e(v):
    return f"10{v & 0xFF:02X}{v >> 8:02X}00"


# Each strip is cut from a background card and drawn with that card's CLUT (it has the same one): show it first.
STRIP_BG = {222: 74, 223: 93, 224: 93, 226: 98, 227: 98, 251: 209, 253: 209, 41: 40, 101: 100, 103: 102,
            129: 128, 159: 158, 161: 160, 163: 162, 174: 173, 176: 175, 180: 523}
for _h, _cols in STRIPS.items():
    # its background card (89 bg), then 93 as ZMAP1 does before its 9A (without 93 nothing shows)
    _bg = STRIP_BG[_h]
    _hex, _x = f"89{_bg & 0xFF:02X}{_bg >> 8:02X}93" f"9A00000000{_h & 0xFF:02X}{_h >> 8:02X}", 16
    for _u, _w, _ht in reversed(_cols):          # on screen the first column stands rightmost, as in the scripts
        _hex += "9B" + "".join(_e(v) for v in (_x, 16, _u, 0, _w, _ht))
        _x += _w + 16
    HAND.append((f"strip_{_h}", 1, 0, "OMAKE_B", "", 11000, f"s0x4F={_hex}90FF0F", "", "",
                 f"OMAKE_B patched to draw EVCGDATA strip/plate {_h} column by column"))
# EVENT.BIN sub-screens: its mode byte 0x80060119 picks the handler (docs/re/flow.md); blank card in slot 1.
# Mode 4 stalls the emulator between f10500 and f10800 (same frame on every run), after its sub-screen and the
# council text have shown (f9600-f9900): end it at f10200. That stall is N0's next-target proposal with no heroine
# joined (FAMILY "N0" below); the poke 0x800537D8=0 (heroine 1 joined) keeps the build's mode 1 out of it too.
for _m in (1, 2, 3, 4, 5, 7):
    HAND.append((f"evmode{_m}", 2, 1, "N0", "", 10200 if _m == 4 else 11000, f"0x80060119={_m},0x800537D8=0", "",
                 "tools/pcsx/memcard1.mcd",
                 f"EVENT.BIN mode {_m} sub-screen"))
# Load scenes (no eve, no ovl): boot, load the card's first save; poke = what must hold in RAM after the load.
# work/saves/edit_ok.mcd = save.py set on the card evmode7 writes (docs/re/save.md).
HAND.append(("load2", 2, 1, "", "", 6000, "v0.5=4660,v0.10=-3", "", "work/saves/edit_ok.mcd",
             "load an edited save (save.py) on disc 2: council screen"))
# edit_d3.mcd = base_n0.mcd with --var 5=4660 --field disc=2: the story's disc byte says disc 3.
HAND.append(("load3", 3, 2, "", "", 6000, "v0.5=4660,0x80060118=2", "", "work/saves/edit_d3.mcd",
             "load a save edited to need disc 3 (save.py --field disc=2), on disc 3"))
# Council menu (装備 贈り物 心鏡 記録 終了) after loading that save; shots p01.. after each step.
_D = "6 down;20 -;"
for _name, _route, _note in (
        ("menu_equip", "300 -;6 circle;120 -;6 down;30 -;6 circle;120 -", "council > 装備 equipment"),
        ("menu_gift", "300 -;" + _D + "6 circle;120 -;6 circle;120 -", "council > 贈り物 gifts"),
        ("menu_kokoro", "300 -;" + _D * 2 + "6 circle;120 -;6 circle;120 -;6 right;60 -", "council > 心鏡"),
        ("menu_save", "300 -;" + _D * 3 + "6 circle;180 -;6 circle;120 -;6 cross;120 -", "council > 記録 save"),
        ("menu_end", "300 -;" + _D * 4 + "6 circle;120 -;6 circle;900 -", "council > 終了 (end the council)")):
    HAND.append((_name, 2, 1, "", "", 6000, "v0.5=4660", _route, "work/saves/edit_ok.mcd", _note))
# edit_items.mcd = base_n0.mcd with --var 5=4660 and every gift count (save field gifts, +0x4CB) = 1: the list
# fills, and giving one plays the character's reaction.
HAND.append(("menu_gift_list", 2, 1, "", "", 6000, "v0.5=4660",
             "300 -;" + _D + "6 circle;120 -;6 circle;120 -;6 down;30 -;6 down;30 -;6 circle;120 -;6 circle;120 -",
             "work/saves/edit_items.mcd", "council > 贈り物 with every gift owned: list, give one, reaction"))
# World map (live, after council 終了). Start = map menu ターン終了/記録/道具一覧. Left puts the cursor on 国府城;
# circle there opens the command ring 移動 練兵 偵察 攻撃 探索 情報 編成 誘い (right/down rotate it). A ring command
# takes circle only once the ring has settled (~150 frames); with this early save only 情報 opens, the other seven
# stay on the ring (docs/re/flow.md).
_MAP = "300 -;" + _D * 4 + "6 circle;120 -;6 circle;1200 -;"
_RING = _MAP + "4 left;30 -;6 circle;120 -;"
for _name, _route, _note in (
        ("menu_map", _MAP + "6 start;90 -;6 down;30 -;6 down;30 -", "map > Start: map menu"),
        ("menu_map_items", _MAP + "6 start;60 -;" + _D * 2 + "6 circle;150 -;6 cross;90 -",
         "map menu > 道具一覧 item list (empty with this save)"),
        ("menu_map_save", _MAP + "6 start;60 -;" + _D + "6 circle;180 -;6 circle;180 -;6 cross;120 -;6 cross;120 -",
         "map menu > 記録: confirm, slot list"),
        ("menu_map_turn", _MAP + "6 start;60 -;6 circle;120 -;6 circle;300 -;600 -;600 -;6 circle;600 -",
         "map menu > ターン終了: confirm, advisor, next council"),
        ("menu_map_ring", _RING + "6 right;60 -;" * 8, "map > castle 国府城 > command ring, every label"),
        ("menu_map_info", _RING + "6 right;60 -;" * 5 + "90 -;30 circle;150 -;6 down;60 -;30 circle;150 -;"
         "6 right;60 -;30 circle;150 -;6 right;60 -;6 left;60 -",
         "ring > 情報: unit list, unit detail, roster panel")):
    HAND.append((_name, 2, 1, "", "", 9500, "v0.5=4660", _route, "work/saves/edit_ok.mcd", _note))
# edit_store.mcd = edit_rich.mcd with every map item count (save field store, +0x830, 96 bytes) = 1.
HAND.append(("menu_map_store", 2, 1, "", "", 11000, "v0.5=4660",
             _MAP + "6 start;60 -;" + _D * 2 + "6 circle;150 -;" + "6 down;40 -;" * 24 + "6 right;60 -;" * 3
             + "6 cross;90 -", "work/saves/edit_store.mcd", "map menu > 道具一覧 with every item: list, scrolled"))
# edit_rich.mcd = edit_ok.mcd with money (save +0x500, u16) = 9999: 練兵 偵察 攻撃 探索 誘い then open from the ring
# (移動 and 編成 still stay on it). k = right presses from 移動.
for _name, _k, _note in (
        ("menu_map_train", 1, "ring > 練兵 training: advisor talk, experience up"),
        ("menu_map_scout", 2, "ring > 偵察 scouting: target prompt"),
        ("menu_map_attack", 3, "ring > 攻撃 attack: target prompt"),
        ("menu_map_search", 4, "ring > 探索 search: finds an item (talk)"),
        ("menu_map_invite", 7, "ring > 誘い invite: 誰を誘う scene")):
    HAND.append((_name, 2, 1, "", "", 8000, "v0.5=4660", _RING + "6 right;60 -;" * _k
                 + "90 -;30 circle;150 -;6 circle;150 -;6 down;60 -;6 circle;150 -;6 circle;150 -;6 cross;120 -",
                 "work/saves/edit_rich.mcd", _note))
# A real battle: 攻撃 from 国府城, hold the free map cursor toward a castle on the road (20 up: the north castle;
# 30 right + 10 up: the east one), circle through the confirms; 読み込み中 card, then TACT ("PUSH START BUTTON").
# Start, circle on the unit = command cross; 移動 (centre) shows the move-target screen, 方術 (right) the spell list.
_ATK = _RING + "6 right;60 -;" * 3 + "90 -;30 circle;150 -;"
_GO = ";30 -;6 circle;150 -;6 circle;150 -;6 circle;150 -;6 circle;150 -;@+0x800608E0=3;600 -;6 start;300 -;"
for _name, _aim, _cmd, _note in (
        ("battle_n_move", "20 up", "6 circle;90 -;6 circle;150 -;20 up;30 -;6 circle;150 -;300 -",
         "攻撃 the north castle: loading card, real TACT battle, 移動 target screen"),
        ("battle_e_kaku", "30 right;10 -;10 up", "6 circle;90 -;6 right;30 -;6 circle;150 -;6 circle;150 -;"
         "6 circle;150 -;300 -", "攻撃 the east castle: TACT, units meet (対 card), KAKU duels, 消耗率 時間切れ 敗北"),
        ("game_over", "30 right;10 -;10 up", "6 circle;90 -;6 right;30 -;6 circle;150 -;6 circle;150 -;"
         "6 circle;150 -;300 -", "battle_e_kaku run on: every duel lost -> game over (滅, 耶麻台国復興の夢はついえた)")):
    HAND.append((_name, 2, 1, "", "", {"battle_e_kaku": 20000, "game_over": 26500}.get(_name, 16000), "v0.5=4660",
                 _ATK + _aim + _GO + _cmd, "work/saves/edit_rich.mcd", _note))
    if _name == "game_over":
        # The other four game-over cards: OPENING 0x80094448 picks GAMEOVER.DAT entry (halfword 0x80086048) - 1, which
        # the loss sets to 1; held from the end of the route, so the card load reads N (run to ~f29000).
        for _k in range(2, 6):
            HAND.append((f"game_over_{_k}", 2, 1, "", "", 29000, "v0.5=4660",
                         _ATK + _aim + _GO + _cmd + f";!0x80086048={_k}", "work/saves/edit_rich.mcd",
                         f"game_over with GAMEOVER.DAT card {_k} (index poked)"))
# battle_n_move with 九峪 given abilities and spells (docs/re/flow.md "Battle generals"; held from the first frame:
# poked after the battle starts is too late): the command cross's 方術 (right) list of TCCMN ability names.
_SKILLS = ("!v0.70=3,0x80053797=0,0x80053798=12,0x80053799=24,0x8005379A=51,0x8005379B=57,0x8005379C=54,"
           "0x8005379D=40,0x8005391F=32,0x80053920=36,0x80053921=33,0x80053922=45,0x80053923=42,0x80053924=39,"
           "0x80053925=40;")
HAND.append(("battle_skill", 2, 1, "", "", 16000, "v0.5=4660", _SKILLS + _ATK + "20 up" + _GO.split("@")[0]
             + "@+0x800608E0=3;300 -;300 -;6 start;300 -;6 circle;90 -;6 right;30 -;6 circle;120 -;6 down;30 -;"
             "6 down;30 -;6 down;30 -", "work/saves/edit_rich.mcd",
             "real TACT battle, 九峪 with abilities: 方術 list (TCCMN ability names) and help lines"))
# Disc 1 map tutorial (ZMAP1, New Game state): wait for its 移動先 prompt (ZMAP prompt flag 0x800BE288 = 1, index
# 0x800D0AE8 = 0), move the cursor from 隠れ里 to the right-hand node, circle; the tutorial then starts the practice
# TACT battle (練習面). Circle on the unit opens the command cross 情報 (up) 道具 (left) 移動 (centre) 方術 (right)
# 退却 (down). 退却 + はい shows the 敗北 (defeat) art, then the tutorial goes back to the move prompt.
_TUT = ("@+0x800BE288=1,0x800D0AE8=0;14 right;10 -;19 up;20 -;6 circle;60 -;@+0x800608E0=3;600 -;6 start;120 -;"
        "6 circle;90 -;")
for _name, _route, _frames, _note in (
        ("tact_tut_menu", _TUT + "6 up;30 -;6 circle;120 -;6 down;60 -;6 cross;90 -;6 circle;90 -;6 left;30 -;"
         "6 circle;120 -;6 down;60 -;6 cross;90 -;6 circle;90 -;6 right;30 -;6 circle;120 -;6 down;60 -;6 cross;90 -;"
         "6 cross;90 -", 25000, "practice TACT battle: command cross, 情報 / 道具 / 方術 panels"),
        ("tact_tut_defeat", _TUT + "6 down;30 -;6 circle;120 -;6 circle;120 -;6 left;30 -;6 circle;120 -;"
         "@+0x800608E0=1;300 -", 26000, "practice TACT battle: 退却 confirm, 敗北 defeat art, back to the map")):
    HAND.append((_name, 1, 0, "ZMAP1", 1, _frames, "", _route, "", _note))
# Title menu: one line across the logo, cycled with up/down (new game, sound, vibration...; English in the original).
HAND.append(("title_menu", 1, 0, "", "", 11000, "", "6 start;120 -" + ";6 down;60 -" * 6 + ";6 circle;120 -",
             "", "title > Start: menu entries, then circle on the last (cold boot, no warp)"))
# Ending E_00 (disc 1 only): sections branch on v3.1 (queen 1-6, 1 = 伊万里) and v3.2 (0-15). E_00 sets both
# itself on entry, so poke their inputs: v3.2 = v0.245; v3.1 = op F6 (EVENT 0x8009E378), 1 + the index of the
# highest of six 12-byte records at 0x80085CC8 (key u16 +4, then +0, +2; ties go to the first). Byte +5 = 127
# makes record j-1 win. e_00_0 (family row) is v3.1=1 (no poke), v0.245=1; these cover every other v3.2, then
# every other v3.1. A whole run (mash every 40 frames) tells the story to ~f35000, rolls the staff list to
# ~f42000, then sits in the clear-save screen: E00_FRAMES ends every variant there.
E00_QUEEN = 0x80085CC8 + 5
E00_SKIP4 = "s0x1A=" + "08" * 12  # nop E_00's first four section calls (none tests v3.2)
E00_FRAMES = 48000
for _k in [0] + list(range(2, 16)):
    HAND.append((f"e_00_h{_k:02d}", 1, 0, "E_00", "", E00_FRAMES, f"{E00_SKIP4},v0.245={_k}", "", "",
                 f"ending from section 5, v3.2={_k}"))
for _j in range(2, 7):
    HAND.append((f"e_00_r{_j}", 1, 0, "E_00", "", E00_FRAMES, f"0x{E00_QUEEN + 12 * (_j - 1):08X}=127,v0.245=1",
                 "", "", f"ending, v3.1={_j}"))

# family prefix -> (runs under ZMAP?, poke, frames)
FAMILY = {
    "A_00": (False, "", 12000),
    "E_00": (False, "v0.245=1", E00_FRAMES),
    "OMAKE": (False, "", 12000),
    # N0's council end proposes the next target through a heroine who has joined (byte +0x28 of her 0x38-byte
    # record at 0x80053778, 0xFF = not joined; 0x00 as Kutani and Kiyomizu have in a real save). Warped from New
    # Game none has, and the game indexes before its line table and hangs in sprintf (docs/re/flow.md §Warp).
    "N0": (False, "0x800537D8=0", 12500),
    "N": (False, "", 12500),
    "CHR_": (False, "v3.1=6", 12500),
    "REN_C_": (False, "v3.1=6,v3.2=1", 12500),
    "FIE_C_": (True, "v3.1=5", 13000),
    "TANSAKU": (True, "v3.1=5", 13000),
    "B_": (True, "", 13000),
    "C_": (True, "", 13000),
    "ZMAP1": (True, "", 13000),
}


def family(stem):
    for k in sorted(FAMILY, key=len, reverse=True):
        if stem.startswith(k):
            return FAMILY[k]
    raise SystemExit(f"no family for {stem}")


def main():
    rows = [list(map(str, r)) for r in HAND]
    for disc, folders in ((1, [0]), (2, [1]), (3, [2])):
        for folder in folders:
            for p in sorted((ROOT / f"work/disc{disc}/tree/EVENT{folder}").glob("*.EVE")):
                zmap, poke, frames = family(p.stem)
                rows.append([f"{p.stem.lower()}_{folder}", str(disc), str(folder), p.stem, "1" if zmap else "",
                             str(frames), poke, "", "", "ZMAP-run script" if zmap else "EVENT.BIN script"])
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        fh.write("\t".join(COLS) + "\n")
        for r in rows:
            assert len(r) == len(COLS), r
            fh.write("\t".join(r) + "\n")
    print(f"{len(rows)} scenes -> {OUT}")


if __name__ == "__main__":
    sys.exit(main())
