"""Do more Linear A words match Linear B words than chance allows?

If the Linear B sound values were wrong for Linear A, a Linear A word written in them would match
a Linear B word only by accident. Three kinds of shuffle say how often accidents happen:
  similar_values  the values are traded among signs of similar frequency, in groups of eight
  any_values      the values are traded among all signs
  redealt         the signs are dealt out again among the Linear A words, first signs among first
                  places, middle among middle and last among last
Run with `yidam run shared-words`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import random
import sys

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from printed_words import linear_a_in_agreed_signs


def redeal(words, rnd):
    first = [w[0] for w in words]
    middle = [s for w in words for s in w[1:-1]]
    last = [w[-1] for w in words]
    for signs in (first, middle, last):
        wl.shuffle(signs, rnd)
    pool = iter(middle)
    return [(first[i],) + tuple(next(pool) for _ in w[1:-1]) + (last[i],) for i, w in enumerate(words)]


def compare(a_words, b_words, trials):
    rnd = random.Random(1)
    a_words, b_words = sorted(a_words), set(b_words)
    stems = {(w[:-1], wl.consonant(w[-1])) for w in b_words}

    kind = {s: wl.consonant(s) for w in b_words | set(a_words) for s in w} | {s: wl.consonant(s) for s in wl.VALUES}

    def score(columns):
        """(the same, the same but for the last vowel) for words given as columns, one row of signs for each place."""
        exact = sum(sum(map(b_words.__contains__, zip(*signs))) for signs in columns)
        # every word of b_words has its own stem, so the words that are the same are counted here too
        near = sum(sum(map(stems.__contains__, zip(zip(*signs[:-1]), map(kind.__getitem__, signs[-1])))) for signs in columns)
        return exact, near - exact
    by_length = collections.defaultdict(list)
    for w in a_words:
        by_length[len(w)].append(w)
    own = [list(zip(*ws)) for ws in by_length.values()]

    freq = collections.Counter(s for w in a_words for s in w)
    signs = sorted(wl.VALUES, key=lambda v: (-freq[v], v))

    def trade(size):
        swap, offset = {}, rnd.randrange(size) if size < len(signs) else 0
        for i in range(-offset, len(signs), size):
            group = signs[max(i, 0):i + size]
            mixed = group[:]
            wl.shuffle(mixed, rnd)
            swap.update(zip(group, mixed))
        return [[tuple(map(swap.__getitem__, row)) for row in signs] for signs in own]

    deal = wl.dealer(a_words)
    shuffles = {
        "similar_values": [score(trade(8)) for _ in range(trials)],
        "any_values": [score(trade(len(signs))) for _ in range(trials // 5)],
        "redealt": [score(deal(rnd)) for _ in range(trials)],
    }
    seen, report = score(own), {"linear_a_words": len(a_words), "linear_b_words": len(b_words)}
    for i, label in enumerate(("spelled_the_same", "same_but_last_vowel")):
        report[label] = {k: wl.summary(seen[i], [t[i] for t in v]) for k, v in shuffles.items()}
    return report


def sign_fits(a_words, b_words):
    """sign -> (words with it, matches under its own value, most matches under another value)."""
    values = sorted({s for w in b_words for s in w})
    fits = {}
    for sign in sorted({s for w in a_words for s in w}):
        having = [w for w in a_words if sign in w]
        hits = {v: sum(tuple(v if s == sign else s for s in w) in b_words for w in having) for v in values}
        fits[sign] = (len(having), hits.pop(sign, 0), max(hits.values()))
    return fits


def sign_report(a_words, b_words):
    fits = sign_fits(a_words, b_words)
    row = lambda s: "{}: {} words, {} match as {}, {} at most as another".format(s.upper(), *fits[s][:2], s, fits[s][2])
    return {
        "signs": len(fits),
        "best_with_own_value": [row(s) for s in fits if fits[s][1] > fits[s][2]],
        "matched_but_no_better_than_another": [row(s) for s in fits if 0 < fits[s][1] <= fits[s][2]],
        "three_or_more_matches_only_as_another": [row(s) for s in fits if not fits[s][1] and fits[s][2] > 2],
    }


def best_by_chance(a_words, b_words, trials=400):
    """How many signs would fit best with their own value if the words were redealt."""
    rnd, a_words = random.Random(5), sorted(a_words)
    # (place of a sign, the rest of the word) -> the values that make a Linear B word there
    fitting = collections.defaultdict(list)
    for w in b_words:
        for i, v in enumerate(w):
            fitting[i, w[:i] + w[i + 1:]].append(v)
    values, counts = sorted({s for w in b_words for s in w}), []
    for _ in range(trials):
        fits = collections.defaultdict(collections.Counter)
        for w in redeal(a_words, rnd):
            for i, sign in enumerate(w):
                if w.count(sign) == 1:
                    fits[sign].update(fitting.get((i, w[:i] + w[i + 1:]), ()))
                elif w.index(sign) == i:
                    fits[sign].update(v for v in values if tuple(v if s == sign else s for s in w) in b_words)
        counts.append(sum(hits[s] > max((n for v, n in hits.items() if v != s), default=0) for s, hits in fits.items()))
    return counts


a, b = linear_a_in_agreed_signs(), wl.linear_b()
long_a, long_b = [w for w in a if len(w) > 2], [w for w in b if len(w) > 2]
sure_a, sure_b = [w for w in long_a if a[w]["undoubted"]], [w for w in long_b if b[w]["undoubted"]]
places = {("pa", "i", "to"), ("se", "to", "i", "ja"), ("su", "ki", "ri", "ta")}
no_places = [w for w in long_a if w not in places]
knossos = [w for w in long_b if "Knossos" in b[w]["sites"]]
elsewhere = [w for w in long_b if "Knossos" not in b[w]["sites"]]

shared = sorted(set(long_a) & set(long_b))
own = sign_fits(long_a, set(long_b))
wl.write(".yidam/computed/shared-words.yml", [
    "Linear A words spelled like Linear B words, against chance. Written by `yidam run shared-words`.",
    "The method is in .yidam/capabilities/shared-words.py and the word rules in word_lists.py and printed_words.py there.",
], {
    "shared_words": [
        "{}: Linear A {}; Linear B {} whole, {}".format(
            wl.name(w).upper(), "undoubted" if a[w]["undoubted"] else "doubtful", b[w]["count"], ", ".join(sorted(b[w]["sites"])))
        for w in shared],
    "tests": {
        "three_or_more_signs": compare(long_a, long_b, 10000),
        "without_doubtful_signs": compare(sure_a, sure_b, 4000),
        "without_place_names": compare(no_places, long_b, 4000),
        "linear_b_words_written_more_than_once_without_place_names": compare(no_places, [w for w in long_b if b[w]["count"] > 1], 4000),
        "linear_b_words_at_knossos": compare(long_a, knossos, 4000),
        "linear_b_words_not_at_knossos": compare(long_a, elsewhere, 4000),
        "two_signs": compare([w for w in a if len(w) == 2], [w for w in b if len(w) == 2], 4000),
    },
    "signs": {
        "all_words": sign_report(long_a, set(long_b)),
        "without_doubtful_signs": sign_report(sure_a, set(sure_b)),
        "best_with_own_value_by_chance": wl.summary(sum(o > other for _, o, other in own.values()), best_by_chance(long_a, set(long_b))),
    },
})
