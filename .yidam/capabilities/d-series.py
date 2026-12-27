"""Run with yidam run d-series. Test conventional readings without the Dikte comparison.

Each Linear A type counts once per test. Substitutions are consistent across
tokens of a sign, leaving other signs fixed even if the readings then coincide.
Alternative scores are descriptive comparisons, not independent trials.
"""
import random
import sys
from collections import Counter, defaultdict
from itertools import permutations

sys.dont_write_bytecode = True
import word_lists as wl
from printed_words import linear_a_in_agreed_signs, linear_a

VOWELS = "aeiou"
D = tuple("d" + v for v in VOWELS)
T = tuple("t" + v for v in VOWELS)


def contains(w, pair):
    return any(w[i:i+len(pair)] == pair for i in range(len(w) - len(pair) + 1))


def read(w, mapping):
    return tuple(mapping.get(s, s) for s in w)


def score(words, target, mapping):
    return sum(read(w, mapping) in target for w in words)


def chance(words, target, sign, trials=10000):
    """Keep d positions fixed. Redeal other signs by position across the whole A list.
    Index B completions to score every candidate, including repeated target signs.
    """
    rnd = random.Random(7)
    having = [w for w in words if set(w).intersection(D) == {sign}]
    patterns = {(len(w), tuple(i for i, s in enumerate(w) if s == sign)) for w in having}
    completions = defaultdict(set)
    for n, positions in patterns:
        for w in target:
            if len(w) == n and len({w[i] for i in positions}) == 1:
                key = tuple(None if i in positions else s for i, s in enumerate(w))
                completions[key].add(w[positions[0]])

    def bucket(w, i):
        return 0 if i == 0 else 2 if i == len(w) - 1 else 1

    pools = [[], [], []]
    for w in words:
        for i, s in enumerate(w):
            if s not in D:
                pools[bucket(w, i)].append(s)
    own, dental_t, best = [], [], []
    for _ in range(trials):
        for pool in pools:
            wl.shuffle(pool, rnd)
        draws = list(map(iter, pools))
        # A random prefix of each shuffled pool suffices for the tested slots.
        keys = {tuple(None if s == sign else next(draws[bucket(w, i)])
                      for i, s in enumerate(w)) for w in having}
        hits = Counter(v for key in keys for v in completions.get(key, ()))
        own.append(hits[sign])
        dental_t.append(hits["t" + sign[1]])
        best.append(max(hits.values(), default=0))
    return {"trials": trials, "own_at_least_one": sum(n >= 1 for n in own),
            "t_at_least_one": sum(n >= 1 for n in dental_t),
            "t_at_least_three": sum(n >= 3 for n in dental_t),
            "any_at_least_one": sum(n >= 1 for n in best),
            "own_at_least_three": sum(n >= 3 for n in own),
            "any_at_least_three": sum(n >= 3 for n in best)}


def individual(words, target, sign):
    # Isolate each sign from assumptions about the rest of the d row.
    alone = [w for w in words if set(w).intersection(D) == {sign}]
    scores = {v: score(alone, target, {sign: v}) for v in sorted(wl.VALUES)}
    return {
        "types_including_mixed": sum(sign in w for w in words),
        "isolated_types": len(alone),
        "exact": sorted(wl.name(w) for w in alone if w in target),
        "same_vowel_t": scores["t" + sign[1]],
        "nonzero_scores": [f"{v} {n}" for v, n in scores.items() if n],
    }


def series(words, target):
    rows = {c: score(words, target, dict(zip(D, (c + v for v in VOWELS))))
            for c in wl.CONSONANTS if all(c + v in wl.VALUES for v in VOWELS)}
    swaps = [score(words, target, dict(zip(D, order))) for order in permutations(D)]
    return {
        "types": len(words),
        "exact": sorted(wl.name(w) for w in words if w in target),
        "same_vowels_by_row": rows,
        "vowel_assignments": {"tried": len(swaps), "tied": swaps.count(rows["d"]),
                              "better": sum(n > rows["d"] for n in swaps)},
    }


def compare(a, b):
    pool = sorted(w for w in a if len(w) >= 3 and not contains(w, ("di", "ki")))
    words = [w for w in pool if set(w).intersection(D)]
    dental = [w for w in pool if set(w).intersection(D + T)]
    merge, swap = dict(zip(D, T)), dict(zip(D + T, T + D))
    target = {w for w in b if len(w) >= 3 and not contains(w, ("di", "ka", "ta"))}
    # Secondary only. Do not let the relaxed ending supply any d sign.
    by_stem = defaultdict(list)
    for w in sorted(target):
        by_stem[w[:-1], wl.consonant(w[-1])].append(w)
    near = [f"{wl.name(w)} / {wl.name(v)}" for w in words if w[-1] not in D and w not in target
            for v in by_stem[w[:-1], wl.consonant(w[-1])]]
    return {
        "linear_b_types": len(target),
        "values_tried": len(wl.VALUES),
        "linear_a_types": len(pool),
        "shuffle": {s: chance(pool, target, s) for s in ("da", "di")},
        "d_as_t": [f"{wl.name(w)} / {wl.name(read(w, merge))}" for w in words if read(w, merge) in target],
        "either_row": {"types": len(dental), "unchanged": score(dental, target, {}),
                       "swapped": score(dental, target, swap)},
        "by_sign": {s: individual(words, target, s) for s in D},
        "all": series(words, target),
        "without_da": series([w for w in words if "da" not in w], target),
        "di_inventory": [wl.name(w) for w in words if "di" in w],
        "last_vowel_only": near,
    }


def internal(stock):
    # Use all signs here, including ones without an agreed value in Linear B.
    pairs = defaultdict(list)
    for w in sorted(stock):
        for i, s in enumerate(w):
            if s in D:
                for t in T:
                    other = w[:i] + (t,) + w[i+1:]
                    if other in stock:
                        pairs[s, t].append(f"{wl.name(w)} / {wl.name(other)}")
    counts = [sum(len(pairs[s, t]) for s, t in zip(D, order)) for order in permutations(T)]
    return {"types": len(stock), "same_vowel": counts[0],
            "assignments_at_least_as_many_of_120": sum(n >= counts[0] for n in counts),
            "all_pairs_any_vowel": sorted(p for group in pairs.values() for p in group)}


if __name__ == "__main__":
    a, b = linear_a_in_agreed_signs(), wl.linear_b()
    stock = {tuple(s.lower() for s in w) for w in linear_a()}
    stock = {w for w in stock if not contains(w, ("di", "ki"))}
    wl.write(".yidam/computed/d-series.yml", [
        "Written by yidam run d-series. Excludes A di-ki and B di-ka-ta anywhere.",
        "Distinct types of 3+ signs. Secondary last-vowel pairs exclude final d signs.",
        "Individual scores try every value in word_lists.VALUES, keeping other signs fixed.",
        "Series scores preserve vowels across complete rows or permute vowels within d.",
        "Internal pairs differ in one sign only. The short-word check includes two-sign words.",
    ], {
        "whole": compare(a, b),
        "undoubted": compare([w for w in a if a[w]["undoubted"]], [w for w in b if b[w]["undoubted"]]),
        "internal": internal({w for w in stock if len(w) >= 3}),
        "including_short": internal(stock),
    })
