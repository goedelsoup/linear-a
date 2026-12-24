"""How much of the libation formula's word order rests on words that survive whole?

Reads the transliterations of the inscriptions held here. Each word of the formula is graded as the
`preservation` of a link is:
  whole     every sign survives and none is marked doubtful
  doubtful  no sign is lost, and at least one is marked doubtful with `?`
A word with a lost sign is left out. An order between two words counts only where both are in.
The place of a word is counted only where nothing before it is lost.
ZA Zb 3 is left out: it is a wine pithos with a word like the opening one, not a libation text.
Run with `yidam run formula-order`, or by hand from the repository root.
"""
import collections
import glob
import itertools
import math
import os
import re
import sys

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl

FORMS = {
    "I-*301 word": r"[TJ]?A-(TA|NA)-I-\*301(-[A-Z]+)+",
    "JA-SA-SA-RA word": r"J?A-SA-SA-RA-(ME|MA-NA)",
    "U-NA-KA-NA-SI": r"U-NA-(RU-)?KA-NA-(SI|TI)",
    "I-PI-NA-MA": r"I-PI-NA-(MA|MI-NA)",
    "SI-RU-TE": r"SI-RU-TE",
}


def words(content):
    """The words of one line of text in order, as (signs, lost, doubtful, a loss before it)."""
    text = re.sub(r"-\s*/\s*-", "-", content)  # a word carried over to the next side
    found, signs, lost_sign, inside, loss = [], "", False, False, False
    before = False

    def close():
        nonlocal signs, lost_sign, loss
        if re.search(r"[A-Z*]", signs):
            damaged = lost_sign or signs.startswith("-") or signs.endswith("-") or "." in signs
            found.append((signs.replace("?", "").strip("-"), damaged, "?" in signs, before))
        signs, lost_sign = "", False

    for c in text + " ":
        if c in "[]":
            loss = True
            if c == "]" and signs:  # the signs before it in this word are restored
                lost_sign = True
            elif c == "]":
                before = True
            inside = c == "["
        elif c in " •/":
            close()
            before = loss
        else:
            signs += c
            lost_sign |= inside and c not in "-"
    return found


def texts():
    """label -> the formula words that are whole or doubtful, as {form: (place, grade)}."""
    out = {}
    for path in sorted(glob.glob(".yidam/corpus/inscription/*.yml")):
        with open(path, encoding="utf-8") as f:
            node = f.read()
        label = re.search(r"^label: (.*)$", node, re.M)[1]
        content = re.search(r'^  content: "(.*)"$', node, re.M)
        if not content or label == "ZA Zb 3":
            continue
        body = re.sub(r"\.? \[verified\]$", "", content[1])
        if label == "PS Za 2":  # the formula is its second line, in another hand from the first
            body = body.split(" / ", 1)[1]
        seen = {}
        line = words(body)
        for i, (signs, lost, doubtful, loss_before) in enumerate(line):
            for form, pattern in FORMS.items():
                if not lost and re.fullmatch(pattern, signs):
                    seen[form] = {"n": i + 1, "of": len(line), "grade": "doubtful" if doubtful else "whole", "counted": not loss_before}
        if seen:
            out[label] = seen
        check(label, node, seen)
    return out


def check(label, node, seen):
    """The grades here must agree with the ones on this inscription's links."""
    names = {"a-ta-i-301-wa-ja": "I-*301 word", "ja-sa-sa-ra-me": "JA-SA-SA-RA word", "a-sa-sa-ra-me": "JA-SA-SA-RA word",
             "u-na-ka-na-si": "U-NA-KA-NA-SI", "i-pi-na-ma": "I-PI-NA-MA", "si-ru-te": "SI-RU-TE"}
    for name, grade in re.findall(r"sign-sequence/([\w-]+)\.yml\n    relationship: attests\n    preservation: (\S+)", node):
        if name in names:
            here = seen.get(names[name], {}).get("grade", "part-lost")
            if here != grade:
                raise SystemExit(f"{label}: {name} is graded {grade} on its link and {here} here")


def orders(rows):
    """Can one fixed order hold for every text, and how often would it if each text were shuffled?"""
    rows = [r for r in rows if len(r) > 1]

    def fixed(arrangement):
        after = collections.defaultdict(set)
        for r in arrangement:
            for x, y in zip(r, r[1:]):
                after[x].add(y)
        left = set(FORMS)
        while left:
            free = [x for x in left if not any(x in after[y] for y in left)]
            if not free:
                return False
            left -= set(free)
        return True

    # Every arrangement of a set of words is as likely as any other, so texts with the same set of
    # words can be counted together, and all arrangements are tried.
    total = math.prod(math.factorial(len(r)) for r in rows)
    holds = sum(fixed(a) for a in itertools.product(*(itertools.permutations(r) for r in rows)))
    return {"texts_with_two_or_more": len(rows), "one_order_fits_all": fixed(rows), "chance_that_one_order_fits": float(f"{holds / total:.3g}")}


def report(held, grades):
    kept = {t: {f: w for f, w in ws.items() if w["grade"] in grades} for t, ws in held.items()}
    kept = {t: ws for t, ws in kept.items() if ws}
    having = lambda f: [t for t, ws in kept.items() if f in ws]
    places = lambda f: [f"{t}: " + (f"word {kept[t][f]['n']}" if kept[t][f]["counted"] else "after a break") for t in having(f)]
    pairs = {}
    for x, y in itertools.combinations(FORMS, 2):
        both = [t for t in kept if x in kept[t] and y in kept[t]]
        kept_order = [t for t in both if kept[t][x]["n"] < kept[t][y]["n"]]
        pairs[f"{x} then {y}"] = "; ".join(kept_order) or "none"
        if len(both) != len(kept_order):
            pairs[f"{y} then {x}"] = "; ".join(t for t in both if t not in kept_order)
    return {
        "texts": len(kept),
        "words": {f: "; ".join(having(f)) or "none" for f in FORMS},
        "place_of_i_301": places("I-*301 word"),
        "place_of_ja_sa_sa_ra": places("JA-SA-SA-RA word"),
        "ends_with_ja_sa_sa_ra": [t for t in having("JA-SA-SA-RA word") if kept[t]["JA-SA-SA-RA word"]["n"] == kept[t]["JA-SA-SA-RA word"]["of"]],
        "orders_shown": pairs,
        "fixed_order": orders([sorted(ws, key=lambda f: ws[f]["n"]) for ws in kept.values()]),
    }


held = texts()
wl.write(".yidam/computed/formula-order.yml", [
    "The word order of the libation formula from words that survive. Written by `yidam run formula-order`.",
    "The rules are in .yidam/capabilities/formula-order.py.",
], {"whole_words_only": report(held, {"whole"}), "whole_and_doubtful_words": report(held, {"whole", "doubtful"})})
