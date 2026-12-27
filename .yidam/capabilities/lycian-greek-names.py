"""Do the words listed on Linear A tablets look like the names of Lycia as Greek inscriptions write them?

lycian-names.py had 40 names from epitaphs in Lycian script, too few to tell. The Lexicon of Greek Personal Names has
many more, from texts written in Greek between about 500 BC and AD 500, and prints a name that is not Greek with no accent.
The rules, fixed and committed before any of these names was compared with a Linear A word:
  names      every name without accent or breathing whose region is Lycia. Laodikeia on Lykos is left out, since the table
             files it under Lycia and it lay in Phrygia, and so are names with a sign of doubt. The Greek is put into plain
             letters (th as t, ph as p, ch as k, ou as u or w, ei as i) and spelled by the rule of syllables.py, as all the
             lists here are. Names of three syllables or more are used, each spelling once
  entries    those of lycian-names.py: whole words of three signs or more directly before a number, all of agreed value
  whole      entries spelled as a name is
  stem       entries that are the same as a name but for the last syllable, whatever it is
  chance     deals the signs of the entries out again, first with first, middle with middle, last with last
             There are two tests, so each passes at p < 0.025
  others     the same two counts for lists of as many words of other kinds, 200 lists of each. If a test passes, the
             names must also do better than 95 in 100 lists of Hurrian, of Hattic, of Akkadian and of the Greek names of
             Lycia, each of them
  reach      how often each test passes when the entries are swapped for as many words of a known kind: names without
             accent from three neighbours of Lycia, which are kin and are written in Greek too; names of the Hittite archives,
             over a thousand years older; Luwian words; and words with no tie to Lycia. The 40 names in Lycian
             script, sure kin, are tried once, as they are few
  mixed      how often each test passes if only a half, a quarter or a tenth of the entries are names of Cilicia Tracheia,
             the neighbour with most names, and the rest are Hittite words
  elements   the six elements Finkelberg lists, in these names, in the Greek names of Lycia and in the entries
Two checks are fixed with the rules:
  neighbours   the two tests against the names of Caria, Pisidia, Pamphylia and Cilicia Tracheia without accent
  each_twice   the two tests against the names that two people or more of Lycia bear, so that misreadings count less
How the test was chosen: four ways of comparing the sound pattern of whole lists, and counts of shared runs of three
syllables, were tried on the lists of `reach` alone, with no Linear A word. The sound pattern knew the names of the neighbours
and none of the others, not even the 40 names in Lycian script. Runs of three syllables gave false alarms with
unrelated words. The two counts here gave almost none.
What was known before: most of the names had been read once, to see what the table holds, and the entries were known from
earlier tests. No name had been set beside an entry.
Run with `yidam run lycian-greek-names`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import csv
import importlib
import itertools
import random
import re
import sys
import unicodedata

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from syllables import KINDS, spell, tlhdig

SHUFFLES, DRAWS, SETS, SET_SHUFFLES, MARK = 20000, 200, 100, 400, 0.025
NEIGHBOURS = ("Caria", "Pisidia", "Pamphylia", "Cilicia Tracheia")
BREATHINGS = "῾᾿῞῎῝῍῟῏'’"
LETTERS = {**dict(zip("αβγδζικλμνπρστυφχως", "abgdziklmnprstupkus")), "ε": "e", "η": "e", "ο": "o", "θ": "t", "ϝ": "w"}


def greek(name):
    """A Greek name in the plain letters that syllables.spell takes."""
    s = "".join(c for c in unicodedata.normalize("NFD", name) if unicodedata.category(c) != "Mn" and c not in BREATHINGS).lower()
    s = s.replace("ξ", "κσ").replace("ψ", "πσ")
    s = re.sub("ου(?=[αεηιουω])", "ϝ", s).replace("ου", "υ").replace("ει", "ι")
    s = re.sub("γ(?=[γκχ])", "ν", s)
    s = re.sub("(?<=[αεοωυη])ι(?=[αεηοωυ])", "y", s)
    return "".join(LETTERS.get(c, c) for c in s)


def accented(name):
    return any(unicodedata.category(c) == "Mn" for c in unicodedata.normalize("NFD", name)) or any(c in BREATHINGS for c in name)


def row(word):
    return tuple(c + v for c, v in spell(word))


def rows(words):
    return sorted(r for r in {row(w) for w in words} if len(r) > 2)


def lexicon():
    """(region, accented) -> name -> number of people, for Lycia and its neighbours."""
    found = collections.defaultdict(collections.Counter)
    for line in wl.source("lgpn-persons-drouet").replace("\0", "").splitlines():
        r = next(csv.reader([line]), [])
        if len(r) == 5:
            name, place = r[0].strip(), [p.strip() for p in r[4].split(" < ")]
            if place[-1] in ("Lycia", *NEIGHBOURS) and "Laodikeia on Lykos" not in place and re.fullmatch("[a-z]+", greek(name)):
                found[place[-1], accented(name)][name] += 1
    return found


def dealer(words):
    firsts, middles, lasts = [w[0] for w in words], [s for w in words for s in w[1:-1]], [w[-1] for w in words]

    def deal(rnd):
        for part in (firsts, middles, lasts):
            rnd.shuffle(part)
        rest = iter(middles)
        return [(a, *itertools.islice(rest, len(w) - 2), z) for w, a, z in zip(words, firsts, lasts)]
    return deal


def counter(names):
    held, stems = set(names), {n[:-1] for n in names}
    return lambda words: (sum(w in held for w in words), sum(w[:-1] in stems for w in words))


def test(words, names, rnd, shuffles):
    count, deal = counter(names), dealer(words)
    here, trials = count(words), [count(deal(rnd)) for _ in range(shuffles)]
    return {k: {"observed": here[i], "chance_mean": round(sum(t[i] for t in trials) / shuffles, 2),
                "p": round((sum(t[i] >= here[i] for t in trials) + 1) / (shuffles + 1), 4)} for i, k in enumerate(("whole", "stem"))}


def rate(draw, names, rnd):
    passed = collections.Counter()
    for _ in range(SETS):
        for k, r in test(draw(), names, rnd, SET_SHUFFLES).items():
            passed[k] += r["p"] < MARK
    return {k: passed[k] / SETS for k in ("whole", "stem")}


def main():
    older = importlib.import_module("lycian-names")
    lexical, ours = lexicon(), older.entries()
    plain, accents = lexical["Lycia", False], lexical["Lycia", True]
    names, size = rows(map(greek, plain)), len(ours)
    kin = {n: rows(map(greek, lexical[n, False])) for n in NEIGHBOURS}
    everything = set().union(*tlhdig())
    lists = {n: rows(w for l, w, m in everything if l == n and not m) for n in ("hittite", "luwian", "hurrian", "hattic", "akkadian")}
    lists["greek_names_of_lycia"] = rows(map(greek, accents))
    persons = rows(w for _, w, m in everything if KINDS.get(m) == "persons")
    script = sorted(older.lycian()[0])

    report = {"names_without_accent": len(plain), "people": sum(plain.values()), "names": len(names), "entries": size,
              "main": test(ours, names, random.Random(1), SHUFFLES)}
    rnd, report["others"] = random.Random(2), {}
    here = counter(names)(ours)
    for label, ws in {**lists, "persons": persons}.items():
        got = [counter(rnd.sample(ws, min(len(names), len(ws))))(ours) for _ in range(DRAWS)]
        report["others"][label] = {"words": len(ws), "whole_mean": round(sum(g[0] for g in got) / DRAWS, 2), "whole_as_many": round(sum(g[0] >= here[0] for g in got) / DRAWS, 3),
                                   "stem_mean": round(sum(g[1] for g in got) / DRAWS, 2), "stem_as_many": round(sum(g[1] >= here[1] for g in got) / DRAWS, 3)}
    for k in ("whole", "stem"):
        rivals = [report["others"][n][f"{k}_as_many"] for n in ("hurrian", "hattic", "akkadian", "greek_names_of_lycia")]
        report["main"][k]["passes"] = report["main"][k]["p"] < MARK and max(rivals) < 0.05

    report["reach"] = {}
    stock = {**{n.lower().replace(" ", "_"): kin[n] for n in NEIGHBOURS if len(kin[n]) >= size}, "persons_of_the_hittite_archives": persons, **lists}
    for label, ws in stock.items():
        rnd = random.Random(label)
        report["reach"][label] = {"words": len(ws), **rate(lambda: rnd.sample(ws, size), names, rnd)}
    report["names_in_lycian_script"] = {"names": len(script), **test(script, names, random.Random(3), SHUFFLES)}
    report["mixed"] = {}
    for label, share in (("half", 0.5), ("quarter", 0.25), ("tenth", 0.1)):
        rnd, n = random.Random(label), round(share * size)
        report["mixed"][label] = rate(lambda: rnd.sample(kin["Cilicia Tracheia"], n) + rnd.sample(lists["hittite"], size - n), names, rnd)
    around = sorted(set().union(*kin.values()))
    often = rows(greek(n) for n, k in plain.items() if k > 1)
    report["checks"] = {"neighbours": {"names": len(around), **test(ours, around, random.Random(4), SHUFFLES)}, "each_twice": {"names": len(often), **test(ours, often, random.Random(5), SHUFFLES)}}

    pn = importlib.import_module("personal-names")
    groups = {"names": names, "greek_names_of_lycia": lists["greek_names_of_lycia"], "entries": ours}
    report["elements"] = {}
    for n, ps in {**pn.ELEMENTS, "any": [p for ps in pn.ELEMENTS.values() for p in ps]}.items():
        chosen = {pn.pair(p) for p in ps}
        report["elements"][n] = {g: f"{sum(any(p in chosen for p in zip(w, w[1:])) for w in ws)} of {len(ws)}" for g, ws in groups.items()}
    written, stems = collections.defaultdict(list), collections.defaultdict(set)
    for n in sorted(plain):
        written[row(greek(n))].append(n)
    for n in names:
        stems[n[:-1]].add(n)
    text = "-".join
    report["whole_matches"] = [f"{text(w)}: {', '.join(written[w])}" for w in ours if w in written]
    report["stem_matches"] = [f"{text(w)}: {', '.join(x for n in sorted(stems[w[:-1]]) for x in written[n])}" for w in ours if w[:-1] in stems and w not in written]
    wl.write(".yidam/computed/lycian-greek-names.yml", ["Written by .yidam/capabilities/lycian-greek-names.py, which states the rules. Do not edit.",
                                                        "Syllables are written with d as T, e as i, o as u and l as R."], report)


if __name__ == "__main__":
    main()
