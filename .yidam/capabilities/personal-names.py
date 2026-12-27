"""Do the words listed on Linear A tablets look like the personal names of the Hittite archives?

Finkelberg finds elements of Lycian and other Anatolian names in the words of Haghia Triada, and the
suffixes of Hittite and Luwian names at their ends. Meriggi had begun it with -MI. Neither says how often
names, or words, of no such kind would fit as well.
The archives write a sign before a name: one for a person, one for a town, one for a god. Persons are the
list to test. Towns, gods and the ordinary words of each language, which have no such sign, stand beside
them as controls. The names are of every origin, Hittite, Luwian, Hurrian, Hattic and others, and the
archives do not say which. The spelling is that of syllables.py, and names keep their case endings.
The rules, fixed before any fit was counted, with only the sizes of the lists known:
  a list entry is a whole word that stands directly before a number on a Linear A tablet, as in name-slot.py,
  with three signs or more, all of agreed value, and is not a word for a total. Not every one need be a name.
  whole_names      entries spelled as a word of the list is. Chance deals the signs of the entries out
                   again, first with first, middle with middle, last with last. `per_800` is the count for
                   every 800 words of the list, since the lists differ in size. This is the main test, and it
                   counts for Anatolian names only if persons do better than chance and than the other lists
  held_out         the share of the names in one sixth of the files that the other files have too, and from
                   that how many of the Linear A entries would have to be names of the kind for the main
                   test to see them. The same people recur in the archives, so the share is an upper bound
  stretches        of the different pairs of neighbouring syllables in the entries, the share found in 800
                   words of the list, over 200 draws. Chance is as above
  elements         the six elements Finkelberg lists, in the entries and in each list, by the thousand words;
                   and how many sets of as many pairs, drawn from the entries, lean to persons as much
  suffixes         the four suffixes she names, -MI, -NA, -NU and -NI, in the same way, and among the
                   Linear A words of the tablets that are not list entries
  last_syllables   how alike the mix of last syllables is, 1 being the same. The entries are drawn again and
                   each list cut to 800, 500 times; `nearest` is how often a list comes first
  linear_b         the main test and the stretches for the words of three signs or more at Knossos, where
                   Billigmeier finds names like the Lycian ones, and with Knossos as a list for Linear A
  proposed         the words others have set beside Anatolian or Alalakh names, and the lists that have them
One section came after the first run, which had shown the entries to share more stretches with the ordinary
words of Luwian than chance gives, where nothing had been expected:
  luwian_stretches the same share and its chance for the entries, the other words of the tablets and both;
                   how often 125 words of another language, or of Linear B, stand as far above their own
                   chance; and how often the words of the tablets, parted at random into two lots of the
                   same sizes, leave the first as far above the second
Two faults were put right on 25 December 2026, after the results were known. The tablets of Zakros had been
left out, because the file of texts calls them stone vessels, and one entry was lost to an unlisted word
that is spelled alike here. The entries went from 125 to 155.
Run with `yidam run personal-names`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import importlib
import itertools
import math
import operator
import random
import re
import sys
from multiprocessing import Pool

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from anatolian import known, value
from syllables import KINDS, spell, tlhdig

SIZE, SHUFFLES = 800, 2000
ELEMENTS = {"ARA": ["A-RA"], "KUKA/U": ["KU-KA", "KU-KU"], "DARA/E/O": ["TA-RA", "TA-RI", "TA-RU"], "SEME": ["SI-MI"],
            "NARE/O": ["NA-RI", "NA-RU"], "NATU/O": ["NA-TU"]}
SUFFIXES = ["Mi", "Na", "Nu", "Ni"]
PROPOSED = ["TI-TI-KU", "TI-TI-KU-NI", "DA-KU-NA", "WA-DU-NI-MI", "DA-TA-RA", "A-RA-NA-RE", "KU-KU-DA-RA", "KU-PA3-NU", "TI-DU-NI", "DU-SU-NI"]


def pair(text):
    return tuple(s[:-1] + s[-1].lower() for s in text.split("-"))


def spelled(words):
    rows = {tuple(c + v for c, v in spell(w)) for w in words}
    return sorted(w for w in rows if len(w) > 2)


def stretches(words):
    return {p for w in words for p in zip(w, w[1:])}


def odds_of(words, rnd, size):
    """pair -> in how many of 200 samples of the words it stands."""
    each, count = [tuple(zip(w, w[1:])) for w in words], collections.Counter()
    for _ in range(200):
        count.update(set(itertools.chain.from_iterable(wl.sample(each, size, rnd))))
    return count


def mean_odds(own, odds):
    return math.fsum(map(odds.get, own, itertools.repeat(0))) / len(own)  # exact, whatever order the set comes in


def against(job):
    """The main test and the stretches for one set of words and one list."""
    ours, name, theirs = job
    rnd, held = random.Random(name), set(theirs)
    odds = odds_of(theirs, rnd, SIZE)

    def share(own):
        return sum(map(odds.get, own, itertools.repeat(0))) / 200 / len(own)
    deal = wl.dealer(ours)
    dealt = [deal(rnd) for _ in range(SHUFFLES)]
    hits = sorted(set(ours) & held)
    counts, shares = [len(wl.dealt_words(d) & held) for d in dealt], [share(wl.dealt_pairs(d)) for d in dealt]
    whole = {"words": len(held), **wl.summary(len(hits), counts), "per_800": round(len(hits) * SIZE / len(held), 2),
             "chance_per_800": round(sum(counts) / SHUFFLES * SIZE / len(held), 2)}
    here = share(stretches(ours))
    runs = {"share": round(here, 3), "chance": round(sum(shares) / SHUFFLES, 3), "p": round((sum(s >= here for s in shares) + 1) / (SHUFFLES + 1), 4)}
    return name, whole, runs, ["-".join(h) for h in hits], sorted(counts)[int(SHUFFLES * 0.95)]


def above_chance(job):
    """How far the share of a set of words with Luwian stands above the mean of its own redealt signs."""
    label, words, odds, n = job
    rnd, deal = random.Random(label), wl.dealer(words)
    here, dealt = mean_odds(stretches(words), odds), [mean_odds(wl.dealt_pairs(deal(rnd)), odds) for _ in range(n)]
    return label, here, sum(dealt) / n, (sum(d >= here - 1e-12 for d in dealt) + 1) / (n + 1)


def luwian_stretches(entries, rest, lists, linear_b):
    rnd = random.Random(2)
    odds = {p: c / 200 for p, c in odds_of(lists["luwian"], rnd, SIZE).items()}
    every, size = sorted({*entries, *rest}), len(entries)
    jobs = [(label, ws, odds, SHUFFLES) for label, ws in (("entries", entries), ("other_words_of_tablets", rest), ("both", every))]
    others = {**{n: lists[n] for n in ("persons", "hittite", "hurrian", "hattic", "akkadian")}, "linear_b": linear_b}
    jobs += [(f"{n} {i}", sorted(wl.sample(ws, size, rnd)), odds, 100) for n, ws in others.items() for i in range(200)]
    for i in range(500):
        dealt = wl.sample(every, len(every), rnd)
        jobs += [(f"first {i}", sorted(dealt[:size]), odds, 100), (f"second {i}", sorted(dealt[size:]), odds, 100)]
    with Pool(6) as pool:
        got = {label: x for label, *x in pool.map(above_chance, jobs, chunksize=10)}
    gap = lambda label: got[label][0] - got[label][1]
    own = gap("entries")
    section = {k: {"share": round(got[k][0], 3), "chance": round(got[k][1], 3), "p": round(got[k][2], 4)} for k in ("entries", "other_words_of_tablets", "both")}
    for n in others:
        gaps = [gap(f"{n} {i}") for i in range(200)]
        section[f"samples_of_{n}"] = {"mean_above_chance": round(sum(gaps) / 200, 3), "share_as_far_above": round(sum(g >= own for g in gaps) / 200, 3)}
    apart = own - gap("other_words_of_tablets")
    section["parted_at_random"] = {"entries_above_the_rest_by": round(apart, 3), "share_as_far_apart": round(sum(gap(f"first {i}") - gap(f"second {i}") >= apart for i in range(500)) / 500, 3)}
    return section


def rate(words, test):
    return round(1000 * sum(map(test, words)) / len(words), 1)


def main():
    lots = tlhdig()
    everything = set().union(*lots)
    lists = {k: spelled({w for _, w, m in everything if KINDS.get(m) == k}) for k in ("persons", "towns", "gods")}
    lists.update({n: spelled({w for l, w, m in everything if l == n and not m}) for n in ("hittite", "luwian", "hurrian", "hattic", "akkadian")})
    whole = lambda w: len(w) > 2 and all(map(known, w))
    found = {}
    for w, x in importlib.import_module("name-slot").tablet_words().items():
        if "-".join(w).upper() != "PO-TO-KU-RO":
            row = tuple(value(s) for s in w)
            found[row] = found.get(row, False) or x["entry"]
    entries = sorted(w for w, listed in found.items() if listed and whole(w))
    rest = sorted(w for w, listed in found.items() if not listed and whole(w))
    knossos = sorted({w for w in (tuple(value(s.upper()) for s in b) for b, x in wl.linear_b().items() if "Knossos" in x["sites"]) if whole(w)})
    report = {"entries": len(entries), "other_words_of_tablets": len(rest)}

    with Pool(6) as pool:
        ours = pool.map(against, [(entries, n, ws) for n, ws in {**lists, "knossos": knossos}.items()], chunksize=1)
        theirs = pool.map(against, [(knossos, n, ws) for n, ws in lists.items()], chunksize=1)
    report["whole_names"] = {n: w for n, w, *_ in ours if n != "knossos"}
    report["whole_names_found"] = {n: hits for n, _, _, hits, _ in ours if n != "hittite"}

    by_lot, shares = [set(spelled({w for _, w, m in lot if KINDS.get(m) == "persons"})) for lot in lots], []
    for i, lot in enumerate(by_lot):
        shares.append(len(lot & set().union(*(b for j, b in enumerate(by_lot) if j != i))) / len(lot))
    held = sum(shares) / len(shares)
    chance, _, _, _, limit = next((o[1]["chance_mean"], *o[1:]) for o in ours if o[0] == "persons")
    report["held_out"] = {"share_found_in_other_files": round(held, 3), "matches_needed": limit + 1,
                          "share_of_entries_needed": round((limit + 1 - chance) / (len(entries) * held - chance), 3)}
    report["stretches"] = {"different": len(stretches(entries)), **{n: r for n, _, r, *_ in ours}}

    sets, chosen = {n: {pair(p) for p in ps} for n, ps in ELEMENTS.items()}, {pair(p) for ps in ELEMENTS.values() for p in ps}
    has = lambda group: lambda w: any(p in group for p in zip(w, w[1:]))
    section = {n: {"in_entries": sum(map(has(g), entries)), **{l: rate(ws, has(g)) for l, ws in lists.items()}} for n, g in sets.items()}
    section["any"] = {"in_entries": sum(map(has(chosen), entries)), **{l: rate(ws, has(chosen)) for l, ws in lists.items()}}
    index = {l: collections.defaultdict(set) for l in ("persons", "hittite")}
    for l, at in index.items():
        for i, w in enumerate(lists[l]):
            for p in zip(w, w[1:]):
                at[p].add(i)

    def lean(group):
        r = {l: len(set().union(*(at[p] for p in group))) / len(lists[l]) for l, at in index.items()}
        return r["persons"], r["persons"] - r["hittite"]
    rnd, own, pool_of = random.Random(1), lean(chosen), sorted(stretches(entries))
    tries = [lean(rnd.sample(pool_of, len(chosen))) for _ in range(SHUFFLES)]
    section["other_sets"] = {"as_common_among_persons": round(sum(t[0] >= own[0] for t in tries) / SHUFFLES, 3),
                             "lean_from_hittite_words_to_persons_as_much": round(sum(t[1] >= own[1] for t in tries) / SHUFFLES, 3)}
    report["elements"] = section

    groups = {"entries": entries, "other_words_of_tablets": rest, **lists}
    section = {l: {**{"-" + s.upper(): rate(ws, lambda w: w[-1] == s) for s in SUFFIXES}, "any": rate(ws, lambda w: w[-1] in SUFFIXES)} for l, ws in groups.items()}
    signs = sorted({s for w in entries for s in w})
    mix = lambda words: {s: c / len(words) for s, c in collections.Counter(map(operator.itemgetter(-1), words)).items()}
    ends, person_ends = mix(entries), mix(lists["persons"])
    total = lambda m, group: sum(m.get(s, 0) for s in group)
    tries = [rnd.sample(signs, 4) for _ in range(SHUFFLES)]
    section["other_sets"] = {"as_common_among_entries": round(sum(total(ends, t) >= total(ends, SUFFIXES) for t in tries) / SHUFFLES, 3),
                             "as_common_among_persons": round(sum(total(person_ends, t) >= total(person_ends, SUFFIXES) for t in tries) / SHUFFLES, 3)}
    report["suffixes"] = section

    section = {}
    for label, words in (("entries", entries), ("other_words_of_tablets", rest)):
        scores, first = collections.defaultdict(list), collections.Counter()
        for _ in range(500):
            here = mix(rnd.choices(words, k=len(words)))
            now = {l: sum(min(v, m.get(s, 0)) for s, v in here.items()) for l, m in ((l, mix(wl.sample(ws, SIZE, rnd))) for l, ws in lists.items())}
            first[max(now, key=now.get)] += 1
            for l, v in now.items():
                scores[l].append(v)
        section[label] = {l: {"overlap": round(sum(v) / 500, 3), "low": round(sorted(v)[12], 3), "high": round(sorted(v)[487], 3), "nearest": round(first[l] / 500, 2)} for l, v in scores.items()}
    report["last_syllables"] = section

    report["linear_b"] = {"words_at_knossos": len(knossos), "linear_a_entries": next(w for n, w, *_ in ours if n == "knossos"),
                          "whole_names": {n: w for n, w, *_ in theirs}, "stretches": {n: r for n, _, r, *_ in theirs}}
    report["linear_b_names_found"] = next(h for n, _, _, h, _ in theirs if n == "persons")
    report["proposed"] = {p: ", ".join(l for l, ws in lists.items() if pair(re.sub(r"\d", "", p).replace("D", "T").replace("E", "I")) in set(ws)) or "none" for p in PROPOSED}
    linear_b = sorted({w for w in (tuple(value(s.upper()) for s in b) for b in wl.linear_b()) if whole(w)})
    report["luwian_stretches"] = luwian_stretches(entries, rest, lists, linear_b)
    wl.write(".yidam/computed/personal-names.yml", ["Written by .yidam/capabilities/personal-names.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
