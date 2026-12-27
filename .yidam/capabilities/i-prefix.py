"""Are Linear A words found with and without an added I- more than chance allows?

The rules, fixed before anything was counted:
  - words are whole and count once, as in the test of the J- prefix (printed_words.linear_a);
  - a pair is a word made of I- and another word of the list, which begins with a consonant;
  - the main count takes other words of three or more signs, a second one those of two or more;
  - I-DA-MA-TE beside DA-MA-TE raised the question, so every count is also made without it;
  - a looser pair needs only the three signs after the I- to begin another word, whatever follows,
    and each start of a word counts once.
The shuffle deals the first signs out again among the words of the same length and leaves the rest
of each word, and the list of words it may match, as they are. So it asks whether I- stands before
known words more often than its share of first signs explains.
The same count is made for every other first sign, and the best of them is compared with the best
in each shuffle, which allows for how many signs were tried.
Run with `yidam run i-prefix`. The seed is fixed, so the same sources give the same figures.
"""
import collections
import random
import sys

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from printed_words import linear_a

VOWELS = {"A", "E", "I", "O", "U", "AU"}
KNOWN = ("DA", "MA", "TE")


def test(group, known_rest, trials=10000):
    """`group` holds words, `known_rest` says whether what follows the first sign is a word."""
    first = [w[0] for w in group]
    hits = [i for i, w in enumerate(group) if known_rest(w[1:])]
    where = collections.defaultdict(list)
    for i, w in enumerate(group):
        where[len(w)].append(i)
    seen = collections.Counter(first[i] for i in hits)
    rnd, shuffles = random.Random(12), []
    for _ in range(trials):
        dealt = first[:]
        for places in where.values():
            pool = [first[i] for i in places]
            wl.shuffle(pool, rnd)
            for i, s in zip(places, pool):
                dealt[i] = s
        shuffles.append(collections.Counter(dealt[i] for i in hits))

    def rates(sign):
        """n -> the share of shuffles in which this sign has at least n."""
        counts = collections.Counter(s[sign] for s in shuffles)
        return [sum(c for m, c in counts.items() if m >= n) / trials for n in range(max(counts) + 2)]

    rate = {s: rates(s) for s in set(first)}
    at = lambda s, n: rate[s][min(n, len(rate[s]) - 1)]
    rarest = [min((at(s, n) for s, n in c.items()), default=1) for c in shuffles]
    some_sign = lambda s: round((sum(r <= at(s, seen[s]) for r in rarest) + 1) / (trials + 1), 4)
    ordered = sorted(seen, key=lambda s: (at(s, seen[s]), s))
    return {
        "words": len(group),
        "words_in_i": first.count("I"),
        "words_that_add_a_sign_to_another": len(hits),
        "i_pairs": wl.summary(seen["I"], [c["I"] for c in shuffles]),
        "pairs_needed_for_p_below_0.05": next((n for n, r in enumerate(rate.get("I", [0])) if r < 0.05), None),
        "p_that_some_sign_is_as_rare_as_i": some_sign("I"),
        "p_that_some_sign_is_as_rare_as_the_best": {"best": f"{ordered[0]}-", "p": some_sign(ordered[0])},
        "added_signs": [f"{s}-: {seen[s]}, by chance {sum(c[s] for c in shuffles) / trials:.2f}, p {max(at(s, seen[s]), 1 / trials):.4f}" for s in ordered],
    }


def listed(group, bases):
    out = []
    for w in group:
        if w[0] == "I" and w[1:] in bases:
            out.append(f"{'-'.join(w)} / {', '.join('-'.join(b) for b in bases[w[1:]])}")
    return sorted(out)


words = linear_a()
base = lambda n: {w: [w] for w in words if len(w) >= n and w[0] not in VOWELS}
three, two = base(3), base(2)
starts = collections.defaultdict(list)
for w in three:
    starts[w[:3]].append(w)
long_words = [w for w in words if len(w) > 3]
word_starts = sorted({w[:4] for w in long_words})
without = lambda group: [w for w in group if w[1:4] != KNOWN]

wl.write(".yidam/computed/i-prefix.yml", [
    "Linear A words with and without an added I-. Written by `yidam run i-prefix`.",
    "The rules are in .yidam/capabilities/i-prefix.py.",
], {
    "pairs": listed(long_words, three),
    "pairs_on_two_signs": listed([w for w in words if len(w) == 3], two),
    "pairs_with_other_signs": sorted(f"{'-'.join(w)} / {'-'.join(w[1:])}" for w in long_words if w[0] != "I" and w[1:] in three),
    "looser_pairs": [line for w in long_words for line in listed([w], {w[1:]: starts[w[1:4]]} if w[1:4] in starts else {})],
    "tests": {
        "on_three_or_more_signs": test(long_words, three.__contains__),
        "without_i_da_ma_te": test(without(long_words), three.__contains__),
        "on_two_or_more_signs": test([w for w in words if len(w) > 2], two.__contains__),
        "same_start": test(word_starts, starts.__contains__),
        "same_start_without_i_da_ma_te": test(without(word_starts), starts.__contains__),
    },
})
