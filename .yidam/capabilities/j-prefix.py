"""Do Linear A words come in pairs with and without an initial J- more than chance allows?

The rules, fixed before anything was counted:
  - a word is whole in Younger's reading; doubtful signs are allowed, and each word counts once;
  - a pair is two words alike but for the first sign, which is a bare vowel in one and J- with the
    same vowel in the other (A-/JA-, E-/JE-, U-/JU-, O-/JO-);
  - the main count takes words of three or more signs;
  - the libation word raised the question, so every count is also made without it;
  - a looser pair needs only the three signs after the first to be the same, whatever follows, and
    each start of a word counts once.
Two rules were added after a trial run. A word on a text held here is judged by its transcription,
where a break may not touch it, and a word on a tablet has to be whole in Younger's tables, because his notes name broken words
without their break: that had made a second pair of A-SA-SA-RA and JA-SA-SA-RA. And the looser
count had dealt out every word, so that words of one family were split by the shuffle.
The shuffle deals the first signs out again among the words of the same length. That keeps how
common A- and JA- are, and how often two words share everything after the first sign.
Run with `yidam run j-prefix`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import glob
import json
import random
import re
import sys

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from printed_words import SIGN, printed_whole, signs

J = {"A": "JA", "E": "JE", "U": "JU", "O": "JO"}
LIBATION = ("SA", "SA", "RA")
TABLETS = {"Tablet", "Lames (short thin tablet)", "3-sided bar", "4-sided bar"}


def linear_a():
    """Every whole word, from the word-split file as far as Younger's texts bear it out."""
    here, held = set(), set()
    for path in glob.glob(".yidam/corpus/inscription/*-z?-*.yml"):
        with open(path, encoding="utf-8") as f:
            node = f.read()
        content = re.search(r'^  content: "(.*)"$', node, re.M)
        if content:
            held.add(re.search(r"^label: (.*)$", node, re.M)[1].replace(" ", ""))
            text = re.sub(r"-\s*/\s*-", "-", re.sub(r"\.? \[verified\]$", "", content[1])).replace("?", "")
            here |= {signs(w) for w in re.split(r"[\s•/;]+", text) if re.fullmatch(rf"{SIGN}(?:-{SIGN})+", w)}
    in_tables, anywhere, found = printed_whole(tables_only=True), printed_whole(), set()
    for record in json.loads(wl.source("pyaegean-linear-a-inscriptions")):
        if re.sub("[a-d]$", "", record["name"]) in held:
            continue
        whole = in_tables if record["support"] in TABLETS else anywhere
        found |= {signs(t) for t in record["words"]} & whole
    return sorted(w for w in found | here if len(w) > 1)


def shuffled_at(group, place, rnd, trials):
    """Yield the signs at one place, dealt out again among the words of the same length."""
    at, where = [w[place] for w in group], collections.defaultdict(list)
    for i, w in enumerate(group):
        where[len(w)].append(i)
    for _ in range(trials):
        dealt = at[:]
        for places in where.values():
            pool = [at[i] for i in places]
            rnd.shuffle(pool)
            for i, s in zip(places, pool):
                dealt[i] = s
        yield dealt


def swaps(rests, first):
    """(sign, sign) -> how many remainders are found after both."""
    seen = collections.defaultdict(set)
    for r, s in zip(rests, first):
        seen[r].add(s)
    out = collections.Counter()
    for found in seen.values():
        for x in found:
            for y in found:
                if x < y:
                    out[x, y] += 1
    return out


def j_pairs(counts):
    return sum(counts[min(v, j), max(v, j)] for v, j in J.items())


def test(group, rest, trials=10000):
    rests = [rest(w) for w in group]
    seen = swaps(rests, [w[0] for w in group])
    shuffles = [swaps(rests, first) for first in shuffled_at(group, 0, random.Random(5), trials)]
    j = [j_pairs(s) for s in shuffles]
    needed = next(n for n in range(1, 50) if sum(t >= n for t in j) / trials < 0.05)
    others = []
    for pair, n in seen.items():
        if n > 1:
            r = wl.summary(n, [s[pair] for s in shuffles])
            others.append((r["p"], f"{pair[0]}-/{pair[1]}-: {n}, by chance {r['chance_mean']}, p {r['p']}"))
    return {
        "words": len(group),
        "words_in_a_bare_vowel": sum(w[0] in J for w in group),
        "words_in_j": sum(w[0] in J.values() for w in group),
        "j_pairs": wl.summary(j_pairs(seen), j),
        "pairs_needed_for_p_below_0.05": needed,
        "all_pairs_of_first_signs": wl.summary(sum(seen.values()), [sum(s.values()) for s in shuffles]),
        "first_signs_that_swap_more_than_once": [line for _, line in sorted(others)],
    }


def inside(group, trials=4000):
    """The same swap of a bare vowel and J- at any place after the first."""
    longest, totals, seen = max(map(len, group)), [0] * trials, 0
    for place in range(1, longest):
        part = [w for w in group if len(w) > place]
        rests = [w[:place] + ("",) + w[place + 1:] for w in part]
        seen += j_pairs(swaps(rests, [w[place] for w in part]))
        for i, dealt in enumerate(shuffled_at(part, place, random.Random(6 + place), trials)):
            totals[i] += j_pairs(swaps(rests, dealt))
    return wl.summary(seen, totals)


def listed(group, rest):
    by = collections.defaultdict(list)
    for w in group:
        by[rest(w), w[0]].append("-".join(w))
    return sorted(f"{', '.join(by[r, v])} / {', '.join(by[r, J[v]])}" for r, v in by if v in J and (r, J[v]) in by)


every = linear_a()
long_words = [w for w in every if len(w) > 2]
starts = sorted({w[:4] for w in every if len(w) > 3})
without = lambda group: [w for w in group if w[1:4] != LIBATION]
whole, start = lambda w: w[1:], lambda w: w[1:4]

wl.write(".yidam/computed/j-prefix.yml", [
    "Linear A words with and without an initial J-. Written by `yidam run j-prefix`.",
    "The rules are in .yidam/capabilities/j-prefix.py.",
], {
    "pairs": listed(long_words, whole),
    "pairs_of_two_signs": listed([w for w in every if len(w) == 2], whole),
    "looser_pairs": listed([w for w in every if len(w) > 3], start),
    "tests": {
        "three_or_more_signs": test(long_words, whole),
        "without_the_libation_word": test(without(long_words), whole),
        "every_length": test(every, whole),
        "same_start": test(starts, start),
        "same_start_without_the_libation_word": test(without(starts), start),
    },
    "inside_the_word": inside(long_words),
})
