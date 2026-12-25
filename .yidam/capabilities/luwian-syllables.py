"""Do the words listed on Linear A tablets run like Luwian, when words not yet used are asked?

personal-names.py, as it first stood, found by accident that neighbouring syllables of 125 list entries are found in ordinary
Luwian words more than chance allows. A likeness found in that way has to be shown again on other words, by
rules made first. These were fixed before any fit was counted, with only the sizes known.
The fresh words are list entries that the first test left out:
  two_signs   whole words of two signs, which were too short for it
  zakros      whole words of three signs or more on the tablets of Zakros. The file of texts calls these
              tablets stone vessels, and so the first test had passed them over
  one_unread  whole words with a sign of no agreed value, taken in pieces of two agreed signs or more
A word is whole if Younger's tables have it so. Totals, KU-RO and KI-RO, are left out. No word of the first
test is among them, though single pairs of syllables recur.
The first test's words are 126 here and were 125 there, where one was lost because an unlisted word is spelled
alike. That script has since taken in Zakros and the lost word. This one keeps the two sets apart as they were.
The measure is that of the first test: the share of the different pairs of neighbouring syllables that are
found in 800 Luwian words, less the mean share when the signs are dealt out again by their place.
  repeat        that measure for the fresh words. The hint has repeated if p is under 0.05 and the measure is
                also above 95 in 100 samples of languages that are not Anatolian. Otherwise it has not
  samples       as many words of the same lengths from other languages, 200 times each: how often they pass both
                marks, and how often they stand as far above chance as the fresh words do. Luwian samples,
                tried against the Luwian words not drawn, say how often a true likeness would be seen
  new_pairs     the same measure with every pair of the first test left out, on both sides
  relatives     the first test's words against Lycian and Palaic, which it did not try. A kinship with
                Anatolian should show there too
What made the hint is asked of the first test's words. Each line is the measure again, with one thing changed:
  vowels_kept      signs are only traded for signs with the same vowel, so chance keeps the run of vowels
  consonants_kept  signs are only traded for signs with the same consonant
  no_glides        pairs with a bare vowel, J or W are left out. Cuneiform spells these in ways of its own
  stems_once       only one Luwian word for every opening pair of syllables, since a word stands there in
                   many forms. 100 such lists are drawn
  luwian_dealt     the Luwian list is dealt out again and not the entries
  one_tablet_out   the lowest and highest measure when the words of any one tablet are left out
Run with `yidam run luwian-syllables`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import importlib
import json
import math
import random
import re
import sys
from multiprocessing import Pool

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from anatolian import known, redealt_signs, value
from printed_words import SIGN, TABLETS, printed_whole, signs
from syllables import languages, spell, tlhdig

names = importlib.import_module("personal-names")
SIZE, SHUFFLES, DRAWS = names.SIZE, 2000, 200
UNRELATED = ("hurrian", "hattic", "akkadian", "linear_b")
TOTALS = {("KU", "RO"), ("KI", "RO"), ("PO", "TO", "KU", "RO")}


def listed():
    """The first test's entries as word -> tablets, and the fresh words by kind."""
    whole, first, fresh, dropped = printed_whole(tables_only=True), collections.defaultdict(set), collections.defaultdict(set), set()
    for record in json.loads(wl.source("pyaegean-linear-a-inscriptions")):
        zakros = record["site"] == "Zakros" and not re.search(r"[WZ][a-z]", record["name"])
        tablet = record["support"] in TABLETS and not re.search(r"W[a-z]\d", record["name"])
        line = record["words"]
        for i, token in enumerate(line):
            w = signs(token)
            if len(w) < 2 or w not in whole or w in TOTALS or not all(re.fullmatch(SIGN, s) for s in w):
                continue
            if tablet and len(w) > 2:
                dropped.add(w)  # it was there for the first test to see, as an entry or as another word
            if not (tablet or zakros) or i + 1 >= len(line) or not re.match(r"[\d¹²³⁴⁵⁶⁷⁸⁹]", line[i + 1]):
                continue
            row = tuple(value(s) for s in w)
            if not all(map(known, row)):
                runs, run = [], []
                for s in (*row, None):
                    if s and known(s):
                        run.append(s)
                    else:
                        runs, run = runs + [tuple(run)], []
                fresh["one_unread"].update(r for r in runs if len(r) > 1)
            elif len(w) == 2:
                fresh["two_signs"].add(row)
            elif tablet:
                first[row].add(re.sub("[a-z]$", "", record["name"]))
            else:
                fresh["zakros"].add((w, row))
    fresh["zakros"] = {row for w, row in fresh["zakros"] if w not in dropped and row not in first}
    return first, {k: sorted(v) for k, v in sorted(fresh.items())}


def odds_of(words, rnd, size=SIZE):
    if len(words) <= size:
        return {p: 1.0 for p in names.stretches(words)}
    count = collections.Counter(p for _ in range(200) for p in names.stretches(rnd.sample(words, size)))
    return {p: c / 200 for p, c in count.items()}


def traded(words, rnd, same):
    """The words with each sign traded for one in the same place that has the same vowel (1) or consonant (0)."""
    part = lambda s: s[-1] if same else s[:-1]
    place = lambda i, n: "first" if i == 0 else "last" if i == n - 1 else "middle"
    pools = collections.defaultdict(list)
    for w in words:
        for i, s in enumerate(w):
            pools[place(i, len(w)), part(s)].append(s)
    for p in pools.values():
        rnd.shuffle(p)
    return {tuple(pools[place(i, len(w)), part(s)].pop() for i, s in enumerate(w)) for w in words}


def measure(job):
    """[label, share, chance, p] for words against the odds that a pair is in the list."""
    label, words, odds, n, deal, skip = job
    rnd = random.Random(label)

    def share(ws):
        own = [p for p in names.stretches(ws) if not skip or not skip(p)]
        return math.fsum(odds.get(p, 0) for p in own) / len(own)  # exact, whatever order the set comes in
    again = {"signs": redealt_signs, "vowels_kept": lambda w, r: traded(w, r, 1), "consonants_kept": lambda w, r: traded(w, r, 0)}[deal]
    here, dealt = share(words), [share(again(words, rnd)) for _ in range(n)]
    return label, here, sum(dealt) / n, (sum(d >= here - 1e-12 for d in dealt) + 1) / (n + 1)


class Skip:
    """Pairs to leave out: those given, or those with a bare vowel or a glide."""
    def __init__(self, pairs=None):
        self.pairs = pairs

    def __call__(self, p):
        return p in self.pairs if self.pairs is not None else any(s[0] in "aiuJW" for s in p)


def shown(row):
    _, share, chance, p = row
    return {"share": round(share, 3), "chance": round(chance, 3), "above": round(share - chance, 3), "p": round(p, 4)}


def main():
    first, kinds = listed()
    old, fresh = sorted(first), sorted(set().union(*kinds.values()) - set(first))
    everything = {(l, w) for lot in tlhdig() for l, w, m in lot if not m}
    text = lambda ws: sorted({tuple(c + v for c, v in spell(w)) for w in ws})
    lists = {n: [w for w in text(w for l, w in everything if l == n) if len(w) > 1] for n in ("luwian", "hittite", "hurrian", "hattic", "akkadian")}
    lists["linear_b"] = sorted({w for w in (tuple(value(s.upper()) for s in b) for b in wl.linear_b()) if all(map(known, w))})
    luwian, rnd = [w for w in lists["luwian"] if len(w) > 2], random.Random(1)
    odds = odds_of(luwian, rnd)
    profile = collections.Counter(min(len(w), 5) for w in fresh)

    def draw(words):
        by = collections.defaultdict(list)
        for w in words:
            by[min(len(w), 5)].append(w)
        return sorted(w for n, k in profile.items() for w in rnd.sample(by[n], min(k, len(by[n]))))

    jobs = [("fresh", fresh, odds, SHUFFLES, "signs", None), ("first", old, odds, SHUFFLES, "signs", None)]
    jobs += [(k, ws, odds, SHUFFLES, "signs", None) for k, ws in kinds.items()]
    jobs.append(("new_pairs", fresh, odds, SHUFFLES, "signs", Skip(names.stretches(old))))
    for n in ("hittite", *UNRELATED):
        jobs += [(f"{n} {i}", draw(lists[n]), odds, 200, "signs", None) for i in range(DRAWS)]
    for i in range(DRAWS):
        drawn = draw(lists["luwian"])
        jobs.append((f"luwian {i}", drawn, odds_of([w for w in luwian if w not in set(drawn)], rnd), 200, "signs", None))
    others = languages()
    for n in ("lycian", "palaic"):
        jobs.append((n, old, odds_of([w for w in text(others[n]) if len(w) > 2], rnd), SHUFFLES, "signs", None))
    jobs += [("vowels_kept", old, odds, SHUFFLES, "vowels_kept", None), ("consonants_kept", old, odds, SHUFFLES, "consonants_kept", None),
             ("no_glides", old, odds, SHUFFLES, "signs", Skip())]
    for i in range(100):
        once = {w[:2]: w for w in rnd.sample(luwian, len(luwian))}
        jobs.append((f"stems {i}", old, odds_of(sorted(once.values()), rnd), 200, "signs", None))
    tablets = sorted(set().union(*first.values()))
    jobs += [(f"without {t}", sorted(w for w, on in first.items() if on != {t}), odds, 200, "signs", None) for t in tablets]
    with Pool(6) as pool:
        got = {row[0]: row for row in pool.map(measure, jobs, chunksize=10)}

    above = lambda label: got[label][1] - got[label][2]
    group = lambda n, k=DRAWS: [f"{n} {i}" for i in range(k)]
    mark = sorted(above(x) for n in UNRELATED for x in group(n))[int(DRAWS * len(UNRELATED) * 0.95)]
    passes = lambda label: got[label][3] < 0.05 and above(label) > mark
    report = {"words": {"first_test": len(old), "fresh": len(fresh), **{k: len(v) for k, v in kinds.items()}},
              "different_pairs": {"first_test": len(names.stretches(old)), "fresh": len(names.stretches(fresh)), "new_in_fresh": len(names.stretches(fresh) - names.stretches(old))},
              "first_test": shown(got["first"]),
              "repeat": {**shown(got["fresh"]), "must_be_above": round(mark, 3), "repeated": passes("fresh")},
              "by_kind": {k: shown(got[k]) for k in kinds}, "new_pairs": shown(got["new_pairs"]),
              "samples": {n: {"mean_above": round(sum(map(above, group(n))) / DRAWS, 3), "p_under_0_05": round(sum(got[x][3] < 0.05 for x in group(n)) / DRAWS, 3),
                              "pass_both": round(sum(map(passes, group(n))) / DRAWS, 3), "as_far_above_as_fresh": round(sum(above(x) >= above("fresh") for x in group(n)) / DRAWS, 3)}
                          for n in ("luwian", "hittite", *UNRELATED)},
              "relatives": {n: shown(got[n]) for n in ("lycian", "palaic")}}
    dealt, own = [], names.stretches(old)
    for _ in range(500):
        there = names.stretches(rnd.sample(sorted(redealt_signs(luwian, rnd)), SIZE))
        dealt.append(sum(p in there for p in own) / len(own))
    stems, out = group("stems", 100), [above(f"without {t}") for t in tablets]
    report["what_made_the_hint"] = {
        **{k: shown(got[k]) for k in ("vowels_kept", "consonants_kept", "no_glides")},
        "stems_once": {"luwian_words": len({w[:2] for w in luwian}), "mean_above": round(sum(map(above, stems)) / 100, 3), "lists_with_p_under_0_05": round(sum(got[x][3] < 0.05 for x in stems) / 100, 2)},
        "luwian_dealt": shown((0, got["first"][1], sum(dealt) / 500, (sum(d >= got["first"][1] for d in dealt) + 1) / 501)),
        "one_tablet_out": {"tablets": len(tablets), "lowest": round(min(out), 3), "highest": round(max(out), 3), "lowest_without": tablets[out.index(min(out))]}}
    wl.write(".yidam/computed/luwian-syllables.yml", ["Written by .yidam/capabilities/luwian-syllables.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
