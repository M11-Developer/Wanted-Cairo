#!/usr/bin/env python3
"""Validate the C# ArabicShaper in Core.cs against the reference arabic-reshaper.

Run:  /home/user/tools-venv/bin/python tools/test_shaper.py
Exit code 0 = every game string matches the reference (modulo intentional
isolated-form substitution: our fonts ship no isolated presentation forms).
"""
import re
import sys
import glob
import unicodedata

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
except Exception:
    arabic_reshaper = None
    get_display = None

ISO_REVERSE = {}  # presentation iso glyph -> base char

def load_csharp_table(core_cs):
    """Parse the T[,] initializer out of Core.cs into rows of 4 ints."""
    src = open(core_cs, encoding="utf-8").read()
    m = re.search(r"static readonly int\[,\] T = new int\[42, 4\]\s*\{(.*?)\};", src, re.S)
    if not m:
        raise SystemExit("T table not found in Core.cs")
    rows = []
    for row in re.finditer(r"\{([^}]*)\}", m.group(1)):
        vals = [int(x.strip(), 0) for x in row.group(1).split(",") if x.strip()]
        if len(vals) == 4:
            rows.append(vals)
    if len(rows) != 42:
        raise SystemExit(f"expected 42 rows, parsed {len(rows)}")
    return rows

def lookup(rows, ch):
    o = ord(ch)
    if 0x0621 <= o <= 0x064A:
        return rows[o - 0x0621]
    return None

def ca(v):  # can join toward next (draw left)
    return v[1] != 0 or v[2] != 0

def cb(v):  # can accept from previous (draw right)
    return v[3] != 0 or v[2] != 0

def shape(rows, s):
    """Python mirror of ArabicShaper.Shape (must stay in lockstep with C#)."""
    if not s or not any("ء" <= c <= "ي" for c in s):
        return s
    src = "".join(c for c in s if not ("ً" <= c <= "ٟ") and c != "ٰ")
    n = len(src)
    lig = [False] * n
    ligcode = [0] * n
    chars = list(src)
    m = 0
    out_items = []
    i = 0
    while i < n:
        c = src[i]
        if c == "ل" and i + 1 < n:
            a = src[i + 1]
            code = {"ا": 0xFEFB, "آ": 0xFEF5, "أ": 0xFEF7, "إ": 0xFEF9}.get(a, 0)
            if code:
                out_items.append(("ل", True, code))
                i += 2
                continue
        out_items.append((c, False, 0))
        i += 1
    m = len(out_items)
    res = []
    for idx in range(m):
        b, is_lig, lcode = out_items[idx]
        if is_lig:
            jp = False
            if idx > 0 and not out_items[idx - 1][1]:
                pv = lookup(rows, out_items[idx - 1][0])
                if pv and ca(pv):
                    jp = True
            res.append(chr(lcode + (1 if jp else 0)))
            continue
        v = lookup(rows, b)
        if v is None or all(x == 0 for x in v):
            res.append(b)
            continue
        join_prev = False
        if idx > 0 and not out_items[idx - 1][1]:
            pv = lookup(rows, out_items[idx - 1][0])
            if pv and ca(pv) and cb(v):
                join_prev = True
        join_next = False
        if idx < m - 1:
            if out_items[idx + 1][1]:
                join_next = ca(v)
            else:
                nv = lookup(rows, out_items[idx + 1][0])
                if nv and ca(v) and cb(nv):
                    join_next = True
        if join_prev and join_next:
            f = v[2]
        elif join_prev:
            f = v[3]
        elif join_next:
            f = v[1]
        else:
            f = v[0]
        if f == 0 or f == v[0]:
            f = ord(b)
        res.append(chr(f))
    # reverse with latin/digit runs kept logical
    out = []
    j = len(res) - 1

    def latinish(ch):
        return ch.isascii() and (ch.isalnum() or ch in ".,%:-/")

    while j >= 0:
        if latinish(res[j]):
            st = j
            while st >= 0 and latinish(res[st]):
                st -= 1
            out.extend(res[st + 1:j + 1])
            j = st
        else:
            out.append(mirror(res[j]))
            j -= 1
    return "".join(out)

def mirror(ch):
    return {"(": ")", ")": "(", "«": "»", "»": "«", "[": "]", "]": "["}.get(ch, ch)

def norm_ref(s, iso_reverse):
    """Normalize reference output: strip tashkeel, iso presentation -> base."""
    s = "".join(c for c in s if not ("ً" <= c <= "ٟ") and c != "ٰ")
    out = []
    for ch in s:
        out.append(iso_reverse.get(ch, ch))
    return "".join(out)

def game_strings():
    """All Arabic string literals in the game code."""
    strs = set()
    for f in glob.glob("Assets/Scripts/*.cs"):
        src = open(f, encoding="utf-8").read()
        for lit in re.findall(r'"([^"\n]*)"', src):
            if any("ء" <= c <= "ي" for c in lit):
                strs.add(lit)
    return sorted(strs)

def main():
    if arabic_reshaper is None:
        print("arabic_reshaper not installed in this interpreter")
        return 2
    rows = load_csharp_table("Assets/Scripts/Core.cs")
    # build iso -> base from the table itself
    for idx, (iso, ini, med, fin) in enumerate(rows):
        if iso:
            ISO_REVERSE[chr(iso)] = chr(0x0621 + idx)
    reshaper = arabic_reshaper.ArabicReshaper()
    fails = 0
    strs = game_strings()
    for s in strs:
        mine = shape(rows, s)
        ref = get_display(norm_ref(reshaper.reshape(s), ISO_REVERSE))
        if mine != ref:
            fails += 1
            print(f"FAIL: {s!r}\n  mine: {mine!r}\n  ref : {ref!r}")
    print(f"strings: {len(strs)}, mismatches: {fails}")
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
