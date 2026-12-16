"""Translation batches (docs/translator-brief.md): split untranslated text, check translator output, merge it back.

    python -X utf8 tools/batches.py split [--size 3500] [--bin]  work/tl/bNNN.tsv + build/terms_bNNN.txt (event
                                                                 lines; --bin: EXE/overlay strings)
    python -X utf8 tools/batches.py check [bNNN ...]   a batch's .out.tsv; with no batch, all shipped English (check.py)
    python -X utf8 tools/batches.py merge bNNN ... [--overwrite] [--no-copies]   check, then write the English into
                                                                 script/ (--no-copies: only the named ids)
    python -X utf8 tools/batches.py fit "English" [--form dlg|choice|plate]   the boxes as the game will show them
    python -X utf8 tools/batches.py status             batches written / checked / merged, lines left
    python -X utf8 tools/batches.py rewrap [--write]   re-wrap (balanced) the event boxes that end a paragraph on a
                                                                 stub row under 6 cells; words never change

Copied from the skill's assets/batches.py; the ADAPTER section fits this game. Batch TSV: id, speaker, form, limit,
JP (newlines shown as ` / `). Output: work/tl/bNNN.out.tsv, id<TAB>English, every id once, same order.

Event lines (docs/re/engine.md Renderer): the box wraps by itself at 32 cells and shows 3 rows, so the English is
stored pre-wrapped: merge word-wraps each box (`{wait}` ends a box) at 32 cells. Translators write running prose per
box; ` / ` forces a line break. Identical Japanese lines are batched once (the first in story order) and merge
writes the English to every untranslated copy.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TL = ROOT / "work/tl"
SCRIPT = ROOT / "script"
GLOSSARY = ROOT / "glossary.md"
MAX_ENTRIES = 150

# ---- ADAPTER: this game's text format ----
TOKEN = re.compile(r"\{[^{}\n]*\}")  # control codes ({wait}, {12}, {0A} ...); must survive translation
FREE = {"{wait}"}  # box ends: the English may add boxes (ending rule in problems)
VARIABLE = r"%[-0-9]*[sd]"  # printf conversions in EXE strings
HONORIFICS = {r"(?:様|さま|サマ)": "-sama", "さん": "-san", "はん": "-han", r"(?:くん|君)": "-kun",
              "ちゃん(?!と)": "-chan", "殿": "-dono"}  # ちゃんと = "properly"  # after a Characters-table name (glossary ruling: kept, hyphenated)
# Strings whose fixed-size copy leaves no room for a glossary name (D34: 回青 / 蛇渇, 4 bytes, the prompt drops it)
GLOSSARY_WAIVED = {"ZMAP@800920B4", "ZMAP@800920BC"}
BOX_CELLS, BOX_ROWS = 32, 3  # event window 2 (docs/boxes.tsv `event`)
CHOICE_CELLS, PLATE_CELLS = 32, 23  # op 87 options, op C0 plates (docs/boxes.tsv)
ICON = re.compile(r"\{1[0-3]\}")  # pad-button icons draw one full-width cell
NOT_DRAWN = {"tty", "debug", "nontext"}

# Speaker = first byte of the last op-8D argument (`spk`), matched from who the other party names (session 28).
SPEAKERS = {"01": "Agano", "02": "Imari", "03": "Seika", "06": "Fujina", "07": "Oribe", "08": "Shino", "09": "Ai?",
            "0A": "Io", "0B": "Ue", "0C": "Atago", "0D": "Kiyomizu", "0E": "Otoha?", "10": "Kouran", "16": "Takatora?",
            "25": "Tenmoku", "26": "Kinose?", "34": "Kanya?", "36": "Tadami", "37": "Suzu?", "1A": "Tone?",
            "17": "Enshu?", "14": "Juzen?", "00": "Himiko (present day)?",
            "04": "Kyo",
            "3C":"Himiko's grandfather (archaeologist, Kutani calls him Sensei)",
            "13": "(no portrait: Kutani, narration or a minor character)", "": "(no speaker set)"}


def docs(kinds=("eve", "bin")):
    """(path, doc, entries) per script file."""
    for kind in kinds:
        for path in sorted((SCRIPT / kind).rglob("*.json")):
            doc = json.loads(path.read_text(encoding="utf-8"))
            yield path, doc, doc["lines"]


def bin_groups():
    budget = {}
    for line in (ROOT / "docs/boxes.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            c = line.split("\t")
            budget[c[0]] = int(c[2])
    groups = {}
    for line in (ROOT / "docs/bin_groups.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            c = line.split("\t")
            groups.setdefault(c[0], []).append(c[1])
    return groups, budget


GROUPS, BUDGET = bin_groups()


def is_bin(entry):
    return "/" not in entry["id"]


def drawn_groups(entry):
    return [g for g in GROUPS.get(entry["id"], []) if g not in NOT_DRAWN]


def needs_english(entry):
    if not entry.get("jp", "").strip() or entry.get("en") or entry.get("kind") == "printf" or entry.get("status") == "unused":
        return False
    return bool(drawn_groups(entry)) if is_bin(entry) else True


def form_of(entry):
    if is_bin(entry):
        return "menu"
    if entry.get("kind") == "choice":
        return "plate" if re.search(r"\.\d$", entry["id"]) else "choice"
    return "dlg"


def group_of(entry):
    """Identical Japanese is translated once."""
    return entry["jp"]


def entry_key(entry):
    return entry["id"]


def speaker(entry):
    if is_bin(entry):
        return ",".join(drawn_groups(entry))
    s = entry.get("spk", "")[:2]
    return SPEAKERS.get(s, f"portrait {s}")


def limit_label(entry):
    f = form_of(entry)
    if f == "dlg":
        return f"{BOX_CELLS}x{BOX_ROWS} per box"
    if f == "choice":
        return f"{CHOICE_CELLS} per option"
    if f == "plate":
        return f"{PLATE_CELLS}"
    return f"{bin_limit(entry)}"


def bin_limit(entry):
    return min((BUDGET[g] for g in drawn_groups(entry) if g in BUDGET), default=40)


def cells(line):
    return len(TOKEN.sub(lambda m: "xx" if ICON.fullmatch(m[0]) else "", line))


# %s is linted at the longest English value that can fill it: docs/bin_vars.tsv names the kind per string, the
# kind's value is the longest English among these groups (castle names drop "Castle": map_castle, 10 cells).
STRING_VAR = re.compile(r"%-?(\d*)s")
NUMBER_VAR = re.compile(r"%-?0?(\d*)d")  # %d at its field width, at least 2 digits
VAR_SOURCES = {"castle": ("map_castle",), "name": ("info_name",), "item": ("equip_item", "store_item", "info_name")}
VAR_KINDS = {c[0]: c[1] for c in (ln.split("\t") for ln in (ROOT / "docs/bin_vars.tsv").read_text(
    encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#"))}
_VAR_CELLS = {}


def var_cells(kind):
    if not _VAR_CELLS:
        longest = Counter()
        for _, _, lines in docs(("bin",)):
            for e in lines:
                for g in drawn_groups(e) if e.get("en") else []:
                    longest[g] = max(longest[g], *(cells(r) for r in e["en"].replace("{0A}", "\n").split("\n")))
        _VAR_CELLS.update({k: max(longest[g] for g in gs) for k, gs in VAR_SOURCES.items()})
    return _VAR_CELLS[kind]


def with_vars(entry_id, en):
    """The English as wide as it can draw: each %s filled with its longest value (`%-8s`: its field width).
    KeyError when a bare %s has no docs/bin_vars.tsv row."""
    en = NUMBER_VAR.sub(lambda m: "9" * max(int(m[1] or 0), 2), en)
    return STRING_VAR.sub(lambda m: "W" * (int(m[1]) if m[1] else var_cells(VAR_KINDS[entry_id])), en)


def greedy_rows(words, width):
    rows = []
    for word in words:
        if rows and cells(rows[-1]) + 1 + cells(word) <= width:
            rows[-1] += " " + word
        else:
            rows.append(word)
    return rows or [""]


def balanced_rows(words, width):
    """As few rows as the greedy wrap, with the slack spread evenly (least sum of squared slack, the last row
    included), so a paragraph never ends on a one-word widow."""
    greedy = greedy_rows(words, width)
    n, k = len(words), len(greedy)
    if k < 2 or any(cells(w) > width for w in words):
        return greedy
    w = [cells(x) for x in words]
    inf = float("inf")
    best = [[inf] * (k + 1) for _ in range(n + 1)]  # best[i][r]: words[i:] in r rows
    cut = [[0] * (k + 1) for _ in range(n + 1)]
    best[n][0] = 0
    for r in range(1, k + 1):
        for i in range(n - 1, -1, -1):
            length = -1
            for j in range(i + 1, n + 1):
                length += w[j - 1] + 1
                if length > width:
                    break
                cost = (width - length) ** 2 + best[j][r - 1]
                if cost < best[i][r]:
                    best[i][r], cut[i][r] = cost, j
    if best[0][k] == inf:
        return greedy
    rows, i = [], 0
    for r in range(k, 0, -1):
        j = cut[i][r]
        rows.append(" ".join(words[i:j]))
        i = j
    return rows


def wrap_box(box, width=BOX_CELLS):
    """Word-wrap one box at `width` cells, balanced (balanced_rows); `\\n` in the text is a forced break."""
    return [row for para in box.split("\n") for row in balanced_rows(para.split(" "), width)]


def paragraphs(rows, width=BOX_CELLS):
    """A stored box's rows back into paragraphs: a break is a wrap when the next row's first word would not fit on
    the row before it, else the translator forced it."""
    paras = []
    for row in rows:
        if paras and cells(paras[-1][-1]) + 1 + cells(row.split(" ")[0]) > width:
            paras[-1].append(row)
        else:
            paras.append([row])
    return paras


STUB_CELLS = 6


def stub_rows(rows, width=BOX_CELLS):
    """Rows that end a wrapped paragraph on under STUB_CELLS cells (§Checks: a one-word last line)."""
    return [p[-1] for p in paragraphs(rows, width) if len(p) > 1 and cells(p[-1]) < STUB_CELLS]


def to_stored(entry, out):
    """Translator output (one TSV cell) -> the English as stored in script/ and inserted. A menu string keeps its
    spaces: a list separator is ", " (ZMAP@80091C5C)."""
    out = out.strip("\r\n") if form_of(entry) == "menu" else out.strip()
    if form_of(entry) == "dlg":
        boxes = re.split(r"\s*\{wait\}\s*", out.replace(" / ", "\n").replace("\\n", "\n"))
        return "{wait}".join("\n".join(wrap_box(" ".join(b.split(" ")).strip())) if b.strip() else ""
                             for b in boxes)
    if form_of(entry) == "choice":
        return "\n".join(o.strip() for o in out.split(" / "))
    return out.replace("\\n", "\n")


def width_problems(entry, en):
    f, out = form_of(entry), []
    if f == "dlg":
        boxes = en.split("{wait}")
        for k, box in enumerate(boxes):
            rows = box.split("\n") if box else []
            if len(rows) > BOX_ROWS:
                out.append(f"box {k + 1} has {len(rows)} rows (max {BOX_ROWS}): split it with {{wait}} or shorten")
            out += [f"row over {BOX_CELLS} cells: {r!r}" for r in rows if cells(r) > BOX_CELLS]
            out += [f"paragraph ends on a stub row under {STUB_CELLS} cells: {r!r} (batches.py rewrap)"
                    for r in stub_rows(rows)]
        return out
    if f == "choice":
        want = len(entry["jp"].split("\n"))
        opts = en.split("\n")
        if len(opts) != want:
            out.append(f"{len(opts)} options, the JP has {want} (separate them with ' / ')")
        return out + [f"option over {CHOICE_CELLS} cells: {o!r}" for o in opts if cells(o) > CHOICE_CELLS]
    limit = PLATE_CELLS if f == "plate" else bin_limit(entry)
    if f == "menu" and drawn_groups(entry):
        try:
            en = with_vars(entry["id"], en)
        except KeyError:
            return [f"%s with no row in docs/bin_vars.tsv (say what fills it): {en!r}"]
    return [f"over the {limit}-cell limit (%s at its longest value): {r!r}"
            for r in en.replace("{0A}", "\n").split("\n") if cells(r) > limit]


def encodable(char):
    return " " <= char <= "~" and char != "\\"
# ---- end of ADAPTER ----


def kind(char):
    if "぀" <= char <= "ゟ":
        return "hiragana"
    if "゠" <= char <= "ヿ":
        return "katakana"
    if "一" <= char <= "鿿" or char == "々":
        return "kanji"
    return "other"


def has_term(jp, term):
    """term occurs as a whole kana or kanji run: ミン isn't in タイミング, くも isn't in ぼくも."""
    jp = jp.replace(" / ", "")
    for m in re.finditer(re.escape(term), jp):
        a, b = m.start(), m.end()
        if (a == 0 or kind(jp[a - 1]) != kind(term[0])) and (b == len(jp) or kind(jp[b]) != kind(term[-1])):
            return True
    return False


def glossary(section=None):
    """[(JP forms, EN forms, avoid forms)] from glossary.md's | JP | EN | max | notes | Avoid | tables."""
    rows, current = [], None
    if not GLOSSARY.exists():
        return rows
    for line in GLOSSARY.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
        cells_ = [c.strip() for c in line.strip().strip("|").split("|")]
        if section and current != section:
            continue
        if line.startswith("|") and len(cells_) >= 2 and cells_[0] not in ("JP", "") and not set(cells_[0]) <= set("-: "):
            avoid = [x.strip() for x in cells_[4].split("/") if x.strip()] if len(cells_) > 4 else []
            rows.append(([x.strip() for x in cells_[0].split("/")], [x.strip() for x in cells_[1].split("/")], avoid))
    return rows


NAMES = None


def problems(entry, en, terms):
    """Every rule, on the English as stored."""
    global NAMES
    if NAMES is None:
        NAMES = glossary("Characters")
    jp = entry["jp"]
    if not en.strip():
        return ["empty English"]
    out = []
    plain = TOKEN.sub("", en)
    if bad := sorted({c for c in plain if not encodable(c) and c != "\n"}):
        out.append(f"unencodable characters {bad} (ASCII only, no backslash)")
    if re.search(r"\\u[0-9a-fA-F]{4}", en) or "\t" in en:
        out.append("escape sequence or tab in the English")
    want = Counter(t for t in TOKEN.findall(jp) if t not in FREE)
    have = Counter(t for t in TOKEN.findall(en) if t not in FREE)
    if want != have:
        out.append(f"control codes differ: JP {dict(want)} EN {dict(have)}")
    if jp.endswith("{wait}") != en.endswith("{wait}"):
        out.append("must end with {wait} exactly when the JP does")
    if "{wait}" in jp and "{wait}" not in en:
        out.append("the JP has {wait} boxes, the English none")
    def convs(s):  # a %s field may change width (the save slot line pads names to 10: %-10s)
        return [re.sub(r"%-?\d*s", "%s", c) for c in re.findall(VARIABLE, s)]
    if convs(jp) != convs(en):
        out.append("printf conversions (%s %d) differ")
    jp_plain = TOKEN.sub("", jp).replace("\n", "")
    en_terms = " ".join(TOKEN.sub(" ", en).split()).lower()
    for jps, ens, avoid in terms:
        if is_bin(entry):  # castle names on the map and in menus have no room for "Castle" (map_castle: 10 cells)
            ens = ens + [e.removesuffix(" Castle") for e in ens]
        if any(has_term(jp_plain, j) for j in jps) and not any(" ".join(e.split()).lower() in en_terms for e in ens) \
                and entry.get("id") not in GLOSSARY_WAIVED:
            out.append(f"glossary: {jps[0]} -> {ens[0]}")
        out += [f"glossary Avoid: {a}" for a in avoid if re.search(rf"\b{re.escape(a)}\b", en)]
    flat = " ".join(en.split())
    for jps, ens, _ in NAMES:
        for jp_form, en_form in HONORIFICS.items():
            if any(re.search(re.escape(j) + jp_form, jp_plain) for j in jps) and \
                    not any(f"{e}{en_form}".lower() in flat.lower() for e in ens):
                out.append(f"honorific: {jps[0]}{jp_form} needs {ens[0]}{en_form}")
    return out + width_problems(entry, en)


def index():
    result = {}
    for _, _, entries in docs():
        for e in entries:
            key = entry_key(e)
            if key in result:
                raise ValueError(f"duplicate batch key {key!r}: supply a unique addr or adapt entry_key")
            result[key] = e
    return result


def read_tsv(path):
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def existing():
    return sorted(TL.glob("b[0-9][0-9][0-9].tsv"))


def shown(jp):
    return jp.replace("\n", " / ")


def split(size, kinds):
    """Numbers on from the last batch and leaves out ids already batched, so a repeat run can't duplicate work."""
    index()  # reject ambiguous ids before writing any batches
    TL.mkdir(parents=True, exist_ok=True)
    (ROOT / "build").mkdir(exist_ok=True)
    taken = {r[0] for p in existing() for r in read_tsv(p)}
    taken_jp = {e["jp"] for e in index().values() if e["id"] in taken}
    n = max((int(p.stem[1:]) for p in existing()), default=0)
    groups = {}
    for _, _, entries in docs(kinds):
        for e in entries:
            if needs_english(e) and e["jp"] not in taken_jp:
                groups.setdefault(group_of(e), []).append(e)
    batches, cur, chars, last_file = [], [], 0, None
    for group in groups.values():
        e = group[0]  # one row per distinct Japanese line
        c = len(TOKEN.sub("", e["jp"]))
        f = e["id"].split("@")[0]
        # a new file starts a new batch once the current one is half full, so batches follow scene borders
        if cur and (chars + c > size or len(cur) + 1 > MAX_ENTRIES or (f != last_file and chars > size // 2)):
            batches.append(cur)
            cur, chars = [], 0
        cur.append(e)
        chars += c
        last_file = f
    if cur:
        batches.append(cur)
    for batch in batches:
        n += 1
        name = f"b{n:03d}"
        path = TL / f"{name}.tsv"
        if path.exists():
            sys.exit(f"{path} already exists")
        rows = [f"{entry_key(e)}\t{speaker(e)}\t{form_of(e)}\t{limit_label(e)}\t{shown(e['jp'])}" for e in batch]
        path.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
        write_terms(name)
    print(f"{len(batches)} new batches in {TL}, {len(taken)} ids already batched")


def write_terms(name):
    """build/terms_<batch>.txt: the glossary rows (JP, every EN form) whose JP is in the batch. Re-run after a
    glossary change: `batches.py terms bNNN ...`."""
    jps = " ".join(TOKEN.sub("", r[4]) for r in read_tsv(TL / f"{name}.tsv"))
    used = [(j, " / ".join(ens)) for jpl, ens, _ in glossary() for j in jpl if has_term(jps, j)]
    (ROOT / f"build/terms_{name}.txt").write_text("".join(f"{j}\t{e}\n" for j, e in used)
                                                  or "(no glossary terms in this batch)\n", encoding="utf-8", newline="\n")


def check_batch(batch, entries, terms):
    want = [r[0] for r in read_tsv(TL / f"{batch}.tsv")]
    out = TL / f"{batch}.out.tsv"
    if not out.exists():
        return [f"{out.name} missing"], {}
    rows = [(r[0], "\t".join(r[1:])) for r in read_tsv(out)]
    bad = []
    if [r[0] for r in rows] != want:
        got = [r[0] for r in rows]
        dup = sorted(i for i, c in Counter(got).items() if c > 1)
        bad.append(f"ids differ: missing {sorted(set(want) - set(got))[:8]} extra {sorted(set(got) - set(want))[:8]} "
                   f"duplicate {dup[:8]} (order must match too)")
    stored = {}
    for eid, en in rows:
        if eid in entries:
            stored[eid] = to_stored(entries[eid], en)
            bad += [f"{eid}: {p}: {en!r}" for p in problems(entries[eid], stored[eid], terms)]
    return bad, stored


def merge(new, overwrite, copies=True):
    """Writes each line's English to it and to every untranslated line with the same Japanese. Refuses to replace
    different English unless told to, before anything is written. copies=False (--no-copies) writes the named
    lines only: a field wider than the other copies of its Japanese keeps a longer form (D17)."""
    entries = index()
    by_jp = {entries[i]["jp"]: en for i, en in new.items()} if copies else {}
    # copies of a line carry the representative's old English: a fix (--overwrite) replaces them too
    old = {entries[i]["jp"]: entries[i].get("en") for i in new if entries[i].get("en")}
    if not overwrite:
        for i, en in new.items():
            if entries[i].get("en") and entries[i]["en"] != en:
                sys.exit(f"{i} would lose {entries[i]['en']!r}: pass --overwrite if that is meant")
    plan = []
    for path, doc, lines in docs():
        todo = []
        for e in lines:
            copy = needs_english(e) or (overwrite and e.get("en") and e["en"] == old.get(e["jp"]))
            en = new.get(e["id"]) or (by_jp.get(e["jp"]) if copy else None)
            if en and e.get("en") != en:
                todo.append((e, en))
        if todo:
            plan.append((path, doc, todo))
    # a copy in a narrower field than the batch line fails here, before anything is written
    if bad := [f"{e['id']}: {p}" for _, _, todo in plan for e, en in todo if e["id"] not in new
               for p in width_problems(e, en)]:
        sys.exit("copies would not fit (give them their own form in a --no-copies batch):\n  " + "\n  ".join(bad))
    for path, doc, todo in plan:
        for e, en in todo:
            e["en"] = en
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"merged: {sum(len(t) for _, _, t in plan)} entries changed")


def rewrap_english(en):
    """Re-wrap only the boxes whose rows end a paragraph on a stub (stub_rows): each paragraph (forced breaks
    kept, see paragraphs) gets balanced_rows. Words and their order never change."""
    boxes = []
    for box in en.split("{wait}"):
        rows = box.split("\n") if box else []
        if stub_rows(rows):
            new = [r for p in paragraphs(rows) for r in balanced_rows(" ".join(p).split(" "), BOX_CELLS)]
            if len(new) <= BOX_ROWS and " ".join(new).split() == " ".join(rows).split():
                rows = new
        boxes.append("\n".join(rows))
    return "{wait}".join(boxes)


def rewrap(write):
    changed = 0
    for path, doc, lines in docs(("eve",)):
        hit = False
        for e in lines:
            if e.get("en") and form_of(e) == "dlg" and (new := rewrap_english(e["en"])) != e["en"]:
                changed, hit = changed + 1, True
                e["en"] = new
        if hit and write:
            path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"rewrap: {changed} entries {'re-wrapped' if write else 'would change (pass --write)'}")


def status():
    entries = index()
    left = [e for e in entries.values() if needs_english(e)]
    eve = [e for e in left if not is_bin(e)]
    merged = [p.stem for p in existing() if all(entries.get(r[0], {}).get("en") for r in read_tsv(p))]
    pending = [p.stem for p in existing() if p.stem not in merged]
    print(f"batches {len(existing())}, merged {len(merged)}, pending {len(pending)}: {' '.join(pending)}")
    print(f"untranslated: {len(eve)} event lines ({len({e['jp'] for e in eve})} distinct), "
          f"{len(left) - len(eve)} drawn EXE/overlay strings")


def main(argv):
    if not argv:
        sys.exit(__doc__)
    cmd, args = argv[0], argv[1:]
    if cmd == "split":
        size = int(args[args.index("--size") + 1]) if "--size" in args else 3500
        return split(size, ("bin",) if "--bin" in args else ("eve",))
    if cmd == "status":
        return status()
    if cmd == "rewrap":
        return rewrap("--write" in args)
    if cmd == "terms":
        for name in args:
            if re.fullmatch(r"b\d{3}", name):
                write_terms(name)
        return 0
    if cmd == "fit":
        form = args[args.index("--form") + 1] if "--form" in args else "dlg"
        fake = {"id": "X/fit@0" + (".0" if form == "plate" else ""), "jp": "", "kind": "line" if form == "dlg"
                else "choice"}
        text = to_stored(fake, args[0])
        for k, box in enumerate(text.split("{wait}")):
            print(f"-- box {k + 1}")
            for r in box.split("\n"):
                print(f"{cells(r):3d} |{r}")
        print("\n".join(width_problems(fake | {"jp": text}, text)) or "fits")
        return 0
    overwrite, copies = "--overwrite" in args, "--no-copies" not in args
    names = [a for a in args if a not in ("--overwrite", "--no-copies")]
    entries, terms = index(), glossary()
    if cmd == "check" and not names:
        bad = [f"{i}: {p}: {e['en']!r}" for i, e in entries.items() if e.get("en") for p in problems(e, e["en"], terms)]
        print(f"{len(entries)} entries, {len(bad)} problems")
        print("\n".join(bad[:200]))
        return 1 if bad else 0
    if cmd not in ("check", "merge") or not names:
        sys.exit(__doc__)
    if bad := [b for b in names if not re.fullmatch(r"b\d{3}", b)]:
        sys.exit(f"bad batch names {bad} (bNNN)")
    failed = 0
    for batch in names:
        bad, rows = check_batch(batch, entries, terms)
        failed += bool(bad)
        print(f"{batch}: " + ("OK" if not bad else f"{len(bad)} problems"))
        for line in bad:
            print("  " + line)
        if cmd == "merge" and not bad:
            merge(rows, overwrite, copies)
            entries = index()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
