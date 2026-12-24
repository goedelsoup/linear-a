"""Run with yidam run position-controls. Each spelling counts once, including doubtful signs.

Compare position dependence with the same signs shuffled within each word.
The second statistic compares equally sized initial and final samples. Its
two-sided test uses the absolute gap. Matched draws separately check selection
of curated nodes against random whole words with the same length profile.
"""
import random
import sys
from collections import Counter
from math import fsum

sys.dont_write_bytecode = True
sys.path.insert(0, ".yidam/.vendor/domains/information-theory/python")
from yidam_domain_information_theory import entropy
from printed_words import linear_a
from sign_sequences import load_sequences
import word_lists as wl

TRIALS = 5000
POSITIONS = ("initial", "medial", "final")


def bits(counts):
    total = sum(counts.values())
    return entropy([n / total for n in counts.values() if n]) if total else 0.0


def measure(words):
    pooled = Counter(s for w in words for s in w)
    first = Counter(w[0] for w in words)
    last = Counter(w[-1] for w in words if len(w) > 1)
    middle = pooled - first - last
    groups = (first, middle, last)
    hs = [bits(g) for g in groups]
    info = bits(pooled) - fsum(sum(g.values()) * h for g, h in zip(groups, hs)) / sum(pooled.values())
    return groups, hs, info, hs[0] - hs[-1]


def compare(words, draws):
    groups, hs, info, gap = measure(words)
    trials = [measure(draw)[2:] for draw in draws]

    def result(actual, values, absolute=False):
        transform = abs if absolute else float
        return {"observed_bits": round(actual, 6), "mean_control_bits": round(fsum(values) / len(values), 6),
                "at_least_as_extreme": sum(transform(v) >= transform(actual) - 1e-12 for v in values)}

    return {
        "words": len(words),
        "positions": {name: {"tokens": sum(g.values()), "distinct": len(g), "bits": round(h, 6)}
                      for name, g, h in zip(POSITIONS, groups, hs)},
        "sign_position_information": result(info, [x for x, _ in trials]),
        "initial_minus_final": result(gap, [x for _, x in trials], True),
    }


def shuffled(words):
    rnd = random.Random(19)
    draw = list(map(list, words))
    for _ in range(TRIALS):
        for w in draw:
            rnd.shuffle(w)
        yield draw


def matched(curated, stock):
    rnd = random.Random(23)
    sizes = sorted(Counter(map(len, curated)).items())
    buckets = {n: [w for w in stock if len(w) == n] for n, _ in sizes}
    for _ in range(TRIALS):
        yield [w for n, k in sizes for w in rnd.sample(buckets[n], k)]


if __name__ == "__main__":
    curated = [row["signs"] for row in load_sequences()]
    stock = sorted(linear_a())
    long_words = [w for w in stock if len(w) >= 3]
    without_a = [w for w in stock if "A" not in w]
    groups = measure(stock)[0]
    wl.write(".yidam/computed/position-controls.yml", [
        "Written by yidam run position-controls. Distinct spellings, not inscription frequencies.",
        "Shuffles keep each word's signs and length. Matched samples keep the curated length counts.",
        "Information is pooled entropy minus weighted positional entropy. Gap comparisons use absolute values.",
        "Control counts include ties. The final table counts each sign by position in whole spellings.",
    ], {
        "trials_per_control": TRIALS,
        "curated_shuffled": compare(curated, shuffled(curated)),
        "curated_against_matched_words": compare(curated, matched(curated, stock)),
        "whole_shuffled": compare(stock, shuffled(stock)),
        "three_or_more_shuffled": compare(long_words, shuffled(long_words)),
        "excluding_words_with_A_post_hoc": compare(without_a, shuffled(without_a)),
        "whole_by_sign": {f'"{s}"': {p: g[s] for p, g in zip(POSITIONS, groups)}
                          for s in sorted(set().union(*groups))},
    })
