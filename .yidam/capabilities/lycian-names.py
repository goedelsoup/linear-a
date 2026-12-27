"""Do the words listed on Linear A tablets look like names of people in Lycia?

Finkelberg leans most on Lycian names. personal-names.py tried the names of the Hittite archives instead, since no list
of Lycian names is held here. But the epitaphs of Lycia follow one pattern, "this tomb NAME built, son of NAME, for his wife
and children", so names can be picked out of their texts by place.
The rules, fixed before any name was compared with a Linear A word, with only the number of names known:
  names      the word after a form of "built" (prNnawa-); the word before "son" or "daughter" (tideimi, tideri) if it ends in the
             -h of a father's name, without the -h; and the word before that. Words on more than three of the 45
             texts are part of the pattern and are left out, as is any form of "built". Names are spelled by the rule of
             syllables.py, and those of three syllables or more are used
  entries    those of personal-names.py: whole words of three signs or more directly before a number, all of agreed value
  whole      entries spelled as a name is
  stem       entries that are the same as a name but for the last syllable, whatever it is
  stretches  of the different pairs of neighbouring syllables in the entries, the share found in some name
  main       each against the signs of the entries dealt out again, first with first, middle with middle, last with
             last. There are three tests, so each passes at p < 0.0167. `stretches` must also stand further above its chance
             than 95 in 100 of lists of as many words from Hurrian, Hattic and Akkadian, each of them
  others     how far above its own chance `stretches` stands for lists of as many words of other kinds, 300 of each
             kind, and how often such a list stands as far above as the Lycian names do
  power      how often each main test passes if all, half or a quarter of the entries are names of the Hittite archives,
             the rest its ordinary Hittite words, and the list is as many other names of the archives. The archives name one
             world of people, so this is about the most the test could do
  elements   the six elements Finkelberg lists, in the names, in the other Lycian words and in the entries
The plan was to stop if there were fewer than about 40 names. There are 40.
What was known before: the names themselves had been read once, to check the rule that picks them, and the entries were known
from earlier tests. No name had been set beside an entry.
Run with `yidam run lycian-names`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import importlib
import operator
import random
import re
import sys

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from anatolian import known, redealt_signs, value
from syllables import KINDS, LYCIAN, spell, tlhdig

SHUFFLES, DRAWS, RUNS, RUN_SHUFFLES = 10000, 300, 200, 200
MARK = 0.05 / 3


def lycian():
    """(names, other words) of the Lycian texts, each as rows of syllables, and the names as written."""
    texts = collections.OrderedDict()
    for row in wl.source("descot21-lycian-concordance").splitlines():
        w, where = row.split("|")
        texts.setdefault(where.split(":")[3], []).append(w.replace("-", ""))
    on = collections.Counter(w for ws in texts.values() for w in set(ws))
    out = lambda w: on[w] > 3 or re.match("prN+n", w)
    names = set()
    for ws in texts.values():
        for i, w in enumerate(ws):
            if re.match(r"prN*n+[aeA]w+[aAe]t", w) and i + 1 < len(ws) and not out(ws[i + 1]):
                names.add(ws[i + 1])
            if re.match(r"tide(im|r)", w) and i and ws[i - 1].endswith("h") and not out(ws[i - 1]):
                names.add(ws[i - 1][:-1])
                if i > 1 and not out(ws[i - 2]):
                    names.add(ws[i - 2])

    def rows(words):
        found = collections.defaultdict(set)
        for w in words:
            letters = w.translate(LYCIAN)
            if re.fullmatch("[abdeghiklmnopqrstuwxyz]+", letters):
                r = tuple(c + v for c, v in spell(letters))
                if len(r) > 2:
                    found[r].add(w)
        return found
    ours = rows(names)
    return ours, sorted(set(rows(on)) - set(ours))


def entries():
    found = {}
    for w, x in importlib.import_module("name-slot").tablet_words().items():
        if w != ("PO", "TO", "KU", "RO"):
            row = tuple(value(s) for s in w)
            found[row] = found.get(row, False) or x["entry"]
    return sorted(w for w, listed in found.items() if listed and len(w) > 2 and all(map(known, w)))


def pairs(words):
    return {p for w in words for p in zip(w, w[1:])}


def counter(names):
    """What counts (whole, stem, stretches) of a set of words against a list."""
    held, stems, runs = set(names), {n[:-1] for n in names}, pairs(names)

    def counts(words, own=None):
        own = own or pairs(words)
        return sum(map(held.__contains__, words)), sum(map(stems.__contains__, map(operator.itemgetter(slice(None, -1)), words))), len(own & runs) / len(own)
    return counts


def test(words, names, rnd, shuffles):
    counts, deal = counter(names), wl.dealer(words)
    here = counts(words)
    dealt = [counts(wl.dealt_words(d), wl.dealt_pairs(d)) for d in (deal(rnd) for _ in range(shuffles))]
    out = {}
    for i, label in enumerate(("whole", "stem", "stretches")):
        trials = [d[i] for d in dealt]
        out[label] = {"observed": round(here[i], 4), "chance_mean": round(sum(trials) / shuffles, 4),
                      "p": round((sum(t >= here[i] - 1e-12 for t in trials) + 1) / (shuffles + 1), 4)}
    return out


def main():
    named, ordinary = lycian()
    names, ours, size = sorted(named), entries(), len(named)
    everything = set().union(*tlhdig())
    rows = lambda ws: sorted(r for r in {tuple(c + v for c, v in spell(w)) for w in ws} if len(r) > 2)
    lists = {"persons": rows(w for _, w, m in everything if KINDS.get(m) == "persons"), "other_lycian_words": ordinary}
    lists.update({n: rows(w for l, w, m in everything if l == n and not m) for n in ("hittite", "luwian", "hurrian", "hattic", "akkadian")})
    report = {"names": size, "entries": len(ours), "main": test(ours, names, random.Random(1), SHUFFLES)}

    # how far stretches stand above chance, for the names and for other lists of as many words
    rnd, own = random.Random(2), pairs(ours)
    dealt = [pairs(redealt_signs(ours, rnd)) for _ in range(300)]
    odds = collections.Counter(p for d in dealt for p in d)
    mean_size = sum(map(len, dealt)) / len(dealt)

    def above(names):
        runs = pairs(names)
        return len(own & runs) / len(own) - sum(odds[p] for p in runs) / len(dealt) / mean_size
    here = above(names)
    report["others"] = {"lycian_names_above_chance": round(here, 4)}
    for label, ws in lists.items():
        gaps = [above(wl.sample(ws, size, rnd)) for _ in range(DRAWS)]
        report["others"][label] = {"words": len(ws), "mean_above_chance": round(sum(gaps) / DRAWS, 4), "as_far_above": round(sum(g >= here for g in gaps) / DRAWS, 3)}
    for label in ("whole", "stem", "stretches"):
        ok = report["main"][label]["p"] < MARK
        if label == "stretches":
            ok = ok and all(report["others"][n]["as_far_above"] < 0.05 for n in ("hurrian", "hattic", "akkadian"))
        report["main"][label]["passes"] = ok

    report["power"] = {}
    for label, share in (("all", 1.0), ("half", 0.5), ("quarter", 0.25), ("none", 0.0)):
        rnd, passed, n = random.Random(label), collections.Counter(), round(share * len(ours))
        for _ in range(RUNS):
            drawn = wl.sample(lists["persons"], n + size, rnd)
            words = sorted({*drawn[:n], *wl.sample(lists["hittite"], len(ours) - n, rnd)})
            for k, r in test(words, drawn[n:], rnd, RUN_SHUFFLES).items():
                passed[k] += r["p"] < MARK
        report["power"][label] = {k: passed[k] / RUNS for k in ("whole", "stem", "stretches")}

    pn = importlib.import_module("personal-names")
    groups = {"names": names, "other_lycian_words": ordinary, "entries": ours}
    report["elements"] = {}
    for n, ps in {**pn.ELEMENTS, "any": [p for ps in pn.ELEMENTS.values() for p in ps]}.items():
        chosen = {pn.pair(p) for p in ps}
        report["elements"][n] = {g: f"{sum(bool(pairs([w]) & chosen) for w in ws)} of {len(ws)}" for g, ws in groups.items()}
    held, stems = set(names), collections.defaultdict(list)
    for n in names:
        stems[n[:-1]].append(n)
    text = lambda w: "-".join(w)
    report["matches"] = [f"{text(w)}: {', '.join(sorted(x for n in stems[w[:-1]] for x in named[n]))}{' (whole)' if w in held else ''}" for w in ours if w[:-1] in stems]
    report["names_used"] = [f"{', '.join(sorted(named[n]))}: {text(n)}" for n in names]
    wl.write(".yidam/computed/lycian-names.yml", ["Written by .yidam/capabilities/lycian-names.py, which states the rules. Do not edit.",
                                                  "Syllables are written with d as T, e as i, o as u and l as R."], report)


if __name__ == "__main__":
    main()
