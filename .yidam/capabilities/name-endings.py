"""Do the words of Linear A lists begin and end as the names of people at Knossos do?

knossos-words.py found that the listed words which recur at Knossos are mostly people there, on 16 words. This
leaves those words out and asks the same of the others by their first and last syllables. The kinds of Knossos words
and the Linear A entries are those of knossos-words.py: people, places, and as ordinary words its `vocabulary`, the
words found at other sites too, which is mostly Greek and has some names in it.
The rules, fixed before any syllable of these groups was counted, with only their sizes known:
  words      whole, of three signs or more, spelled by the rule of syllables.py. A Linear A word that is spelled as a
             Knossos word of any kind is left out, listed or not, and so is the Knossos word
  score      for a first syllable, the logarithm of its share among people over its share among ordinary words, with
             half a word added to each syllable in each group. The same for a last syllable
  main       the mean score of the listed words less that of the Linear A words that stand before no number. Any
             Linear A word may look more like a Cretan name than like a Greek word, so a listed word must do so more
             than its own language does. Chance deals the label `listed` out again among the Linear A words. First
             and last syllables are two tests, so each passes at p < 0.025
  scale      where the means stand between ordinary words, 0, and people, 1. The Knossos words are scored with
             themselves left out of the shares. The range holds 95 in 100 of the draws of the Linear A words
  places     the same as main and scale with places for ordinary words. There are few places, so it can say little
  power      how often the main test would pass if the listed words were Knossos people and the others ordinary
             Knossos words, in part: 1 in 1, 1 in 2 or 1 in 4 of the listed words more than of the others. Shares are
             learned from one half of the Knossos words and the samples drawn from the other. Linear A names
             need not be made like the names at Knossos, so this is the most the test could do
Three checks are fixed with the rules:
  tablets_only     the other words are only those of tablets, since the words of offerings are a kind of their own
  no_near_matches  the words that match a Knossos word but for the last vowel are left out too
  no_greek_ends    Knossos words in -jo, -ja, -u and -wo are left out, since many are Greek in form
What was known before: the 16 matches and their kinds; that -RU and -RE answer to -ro in words that match but for the
end; and that nine of the eleven matching people end in -RO, -RU or -JU. So the last syllables are not blind. The
first syllables had not been looked at, and they are the fairer half.
Three sections came after the first run, in which neither half of the main test passed. They ask why, and none
of them can pass it:
  last_consonants  the last syllables without their vowels. Linear B may have given a Cretan name a new last vowel,
                   as -ro for -RU, and then only the consonant would be left to compare
  listed_or_not    whether listed words differ from the other Linear A words in their first or last syllables
                   at all: the chi-square of the two mixes, against the label dealt out again. If they do not, no
                   list of names from elsewhere could part them by these syllables
  matches_put_back the main test with the words that match Knossos left in on both sides, to see whether the words
                   left out would have changed it
Run with `yidam run name-endings`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import functools
import importlib
import math
import random
import sys

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import anatolian
import word_lists as wl
from anatolian import known
from printed_words import linear_a

value = functools.lru_cache(None)(anatolian.value)
SHUFFLES, DRAWS, RUNS = 10000, 2000, 400
ENDS = {"first": 0, "last": -1}


def loose(w):
    return tuple(value(s.upper()) for s in w)


def near(row):
    return (*row[:-1], row[-1][:-1])


def shares(rows, at, syllables):
    count = collections.Counter(r[at] for r in rows)
    return count, len(rows) + len(syllables) / 2


def scorer(people, against, at, syllables):
    """A function from a word to its score; `own` names the group it belongs to, so that it is left out of it."""
    (p, n), (q, m) = shares(people, at, syllables), shares(against, at, syllables)

    def score(row, own=None):
        s = row[at]
        a, b = (own == "people"), (own == "against")
        return math.log((p[s] + 0.5 - a) / (n - a)) - math.log((q[s] + 0.5 - b) / (m - b))
    return score


def mean(xs):
    return sum(xs) / len(xs)


def compare(listed, others, people, against, rnd):
    syllables = {r[at] for g in (listed, others, people, against) for r in g for at in (0, -1)}
    report = {}
    for label, at in ENDS.items():
        score = scorer(people, against, at, syllables)
        a, b = [score(r) for r in listed], [score(r) for r in others]
        gap, pool, hits = mean(a) - mean(b), a + b, 0
        for _ in range(SHUFFLES):
            wl.shuffle(pool, rnd)
            hits += mean(pool[:len(a)]) - mean(pool[len(a):]) >= gap - 1e-12
        zero = mean([score(r, "against") for r in against])
        one = mean([score(r, "people") for r in people])
        place = lambda x: round((x - zero) / (one - zero), 2)
        spread = lambda xs: sorted(mean(rnd.choices(xs, k=len(xs))) for _ in range(DRAWS))
        edges = lambda xs: sorted((place(xs[int(DRAWS * 0.025)]), place(xs[int(DRAWS * 0.975)])))
        p = (hits + 1) / (SHUFFLES + 1)
        report[label] = {"gap": round(gap, 3), "p": round(p, 4), "passes": p < 0.025,
                         "scale": {"people_less_the_other_kind": round(one - zero, 3), "listed": place(mean(a)), "listed_range": edges(spread(a)),
                                   "others": place(mean(b)), "others_range": edges(spread(b))}}
    return report


def power(size_listed, size_others, people, against, rnd):
    """How often the main test passes on Knossos words; the normal curve stands in for the shuffles here."""
    syllables = {r[at] for g in (people, against) for r in g for at in (0, -1)}
    report = {}
    for name, extra in (("all", 1.0), ("half", 0.5), ("quarter", 0.25), ("none", 0.0)):
        passed = collections.Counter()
        for _ in range(RUNS):
            p, q = rnd.sample(people, len(people)), rnd.sample(against, len(against))
            (p1, p2), (q1, q2) = ((g[::2], g[1::2]) for g in (p, q))
            base = (1 - extra) / 2
            draw = lambda n, share: [rnd.choice(p2 if rnd.random() < share else q2) for _ in range(n)]
            listed, others = draw(size_listed, base + extra), draw(size_others, base)
            for label, at in ENDS.items():
                score = scorer(p1, q1, at, syllables)
                a, b = [score(r) for r in listed], [score(r) for r in others]
                pool = a + b
                m = mean(pool)
                var = sum((x - m) ** 2 for x in pool) / (len(pool) - 1)
                z = (mean(a) - mean(b)) / math.sqrt(var * (1 / len(a) + 1 / len(b))) if var else 0
                passed[label] += z > 1.96
        report[name] = {label: round(passed[label] / RUNS, 3) for label in ENDS}
    return report


def differ(listed, others, at, rnd):
    """The chance that two mixes of syllables as unlike as these come of one stock."""
    pool, n = [r[at] for r in listed + others], len(listed)
    total = collections.Counter(pool)

    def chi(first):
        got = collections.Counter(first)
        return sum((got[s] - c * n / len(pool)) ** 2 / (c * n / len(pool) * (1 - n / len(pool))) for s, c in total.items())
    seen, hits = chi(pool[:n]), 0
    gaps = {s: pool[:n].count(s) / n - pool[n:].count(s) / (len(pool) - n) for s in total}
    for _ in range(SHUFFLES):
        wl.shuffle(pool, rnd)
        hits += chi(pool[:n]) >= seen - 1e-9
    widest = sorted(gaps, key=lambda s: (-abs(gaps[s]), s))[:4]
    return {"p": round((hits + 1) / (SHUFFLES + 1), 4), "widest_gaps_in_100_words": ", ".join(f"{s} {round(100 * gaps[s]):+d}" for s in widest)}


def common(rows, at, n=8):
    count = collections.Counter(r[at] for r in rows)
    return ", ".join(f"{s} {round(100 * c / len(rows))}" for s, c in sorted(count.items(), key=lambda x: (-x[1], x[0]))[:n])


def main():
    kw = importlib.import_module("knossos-words")
    kinds = kw.kinds_of(wl.linear_b(), kw.positions())
    tablets = importlib.import_module("name-slot").tablet_words()
    fit = lambda w: len(w) > 2 and w != ("PO", "TO", "KU", "RO") and all(known(value(s)) for s in w)
    entries = sorted(w for w, x in tablets.items() if x["entry"] and fit(w))
    rest = sorted(w for w in linear_a() if fit(w) and w not in set(entries))
    at_knossos = {loose(w) for w in kinds}
    ours = {loose(w) for w in entries + rest}
    nears = {near(r) for r in at_knossos}
    group = lambda kind: sorted(w for w, k in kinds.items() if k == kind and loose(w) not in ours)
    keep = lambda words: [loose(w) for w in words if loose(w) not in at_knossos]
    listed, others = keep(entries), keep(rest)
    people, places, plain = ([loose(w) for w in group(k)] for k in ("people", "places", "vocabulary"))
    greek = lambda w: w[-1] in ("jo", "ja", "u", "wo")
    people_g, plain_g = ([loose(w) for w in group(k) if not greek(w)] for k in ("people", "vocabulary"))
    far = lambda rows: [r for r in rows if near(r) not in nears]
    on_tablets = keep(w for w in rest if w in tablets)
    rnd = random.Random
    bare = lambda rows: [(*r[:-1], r[-1][:-1] or "none") for r in rows]
    size = lambda **g: {k: len(v) for k, v in g.items()}
    report = {"words": size(listed=listed, others=others, people=people, places=places, ordinary=plain),
              "main": compare(listed, others, people, plain, rnd(1)),
              "places": compare(listed, others, people, places, rnd(2)),
              "power": power(len(listed), len(others), people, plain, rnd(3)),
              "tablets_only": {"words": size(listed=listed, others=on_tablets), **compare(listed, on_tablets, people, plain, rnd(4))},
              "no_near_matches": {"words": size(listed=far(listed), others=far(others)), **compare(far(listed), far(others), people, plain, rnd(5))},
              "no_greek_ends": {"words": size(people=people_g, ordinary=plain_g), **compare(listed, others, people_g, plain_g, rnd(6))},
              "last_consonants": compare(bare(listed), bare(others), bare(people), bare(plain), rnd(7))["last"],
              "listed_or_not": {label: differ(listed, others, at, rnd(8)) for label, at in ENDS.items()},
              "listed_or_not_on_tablets": {label: differ(listed, on_tablets, at, rnd(9)) for label, at in ENDS.items()},
              "matches_put_back": compare([loose(w) for w in entries], [loose(w) for w in rest], *([loose(w) for w, k in sorted(kinds.items()) if k == kind] for kind in ("people", "vocabulary")), rnd(10)),
              "commonest_syllables_in_100_words": {label: {name: common(g, at) for name, g in (("listed", listed), ("others", others), ("people", people), ("places", places), ("ordinary", plain))}
                                                   for label, at in ENDS.items()}}
    wl.write(".yidam/computed/name-endings.yml", ["Written by .yidam/capabilities/name-endings.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
