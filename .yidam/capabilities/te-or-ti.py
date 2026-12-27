"""Do Linear A words swap -TE for -TI at the end, as they should if the two are one ending written two ways?

Valerio (2007), as Younger cites him, takes -TI as a variant of -TE. If it is, some words should be found with both.
One pair is known, TA-NA-TI and TA-NA-TE. It was noticed before this count, so `swap` is given with and without it.
No meaning is tested here. The rules were fixed before the script was first run:
  words   of three signs or more, whole, each once, by the rules of printed_words.linear_a. Two words swap their last
          signs if all the signs before the last are the same, which are two at the least
  swap    how many pairs of words swap TE and TI
  vowel   how many swap any sign in -E for the sign with the same consonant in -I, TE and TI among them. If scribes
          were unsure between E and I, or an ending had both, this would be high
          Chance for both: last signs dealt out again among words of the same length. One way only
  place   whether TI is commoner at Haghia Triada than elsewhere among the words of tablets in TE and TI, or rarer, as it
          should be if the two are one ending in the spelling of two places. A word counts once for each side. The
          chance is that of the two endings dealt out again among those words
          These three are the tests, and each passes at p < 1 in 60, which keeps 1 in 20 over all
Beside them, and unable to pass a test:
  fresh   `swap` and `vowel` where at least one of the two is a word whose beginning is lost and whose end is whole. It
          must keep two signs before the last, and must not end a whole word here or a longer piece
  every_vowel   the count of `vowel` for each pair of vowels, to see whether E and I are special
  together      the tablets that have words in TE and words in TI. One scribe who writes both in one text does not
                spell one ending by the habit of a place
  reach   how often `swap` would pass if 1 in 20, 1 in 10 or 1 in 5 of the words in TE and TI had a twin with the other,
          beside what chance gives. And how often `vowel` passes on lists from Linear B, where some case endings do have
          both -e and -i. Those are drawn by whole tablets until they hold as many words as Linear A
Known when the rules were made: the pair of TA-NA, that no words with three signs or more before the last swap TE and
TI, the lists of entries in TE and TI in headings.yml, and that one tablet from Palaikastro has both endings. So
`swap` and `place` are not blind. `vowel`, `fresh` and the count for Linear B are.
Added after the first run, which found the pair of TA-NA and no other, and passed none of the three tests:
  free    what `reach` left out: a word written once cannot show two spellings. If the ending were written TE or TI freely,
          as often as the list has each, a word in n texts would show both by 1 - te^n - ti^n. `pairs_expected` is the sum
          over the words in TE and TI, `none_or_one` how often no more than one would show both. TA-NA-TE and
          TA-NA-TI are one word here
  several  how many tablets have two words or more in TE or TI, to go with `together`
Run with `yidam run te-or-ti`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import itertools
import json
import random
import re
import sys
import unicodedata

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from printed_words import SIGN, linear_a, on_tablet, printed_whole, signs

SHUFFLES, MARK, DRAWS = 20000, 1 / 60, 400
KNOWN = {("TA", "NA", "TE"), ("TA", "NA", "TI")}


def split(sign):
    """(consonant, vowel) of a plain sign, or None for a numbered one."""
    m = re.fullmatch(r"([a-z]*)([aeiou])", sign.lower())
    return m and m.groups()


def swapped(x, y, vowels="ei"):
    """Whether two signs have one consonant and these two vowels."""
    a, b = split(x), split(y)
    return bool(a and b and a[0] == b[0] and {a[1], b[1]} == set(vowels))


def te_ti(x, y):
    return {x, y} == {"TE", "TI"}


def twins(words):
    """The places of every two whole words that are alike but for the last sign."""
    same = collections.defaultdict(list)
    for i, w in enumerate(words):
        same[w[:-1]].append(i)
    return [pair for at in same.values() for pair in itertools.combinations(at, 2)]


def dealt(words, near, rnd, times, groups=None):
    """What the last signs of every two words in `near` are, when all last signs are dealt out again within a group."""
    last, where = [w[-1] for w in words], collections.defaultdict(list)
    for i, w in enumerate(words):
        where[groups[i] if groups else len(w)].append(i)
    used = {i for pair in near for i in pair}
    where = [at for at in where.values() if used & set(at)]
    for _ in range(times):
        new = last[:]
        for at in where:
            pool = [last[i] for i in at]
            wl.shuffle(pool, rnd)
            for i, s in zip(at, pool):
                new[i] = s
        yield [(words[i][:-1], frozenset((new[i], new[j]))) for i, j in near]


def number(pairs, test):
    """Different pairs that pass a test. The same two spellings met twice count once."""
    return sum(len(ends) == 2 and test(*ends) for _, ends in set(pairs))


def count(words, tests, seed, times=SHUFFLES, groups=None, near=None):
    near = twins(words) if near is None else near
    here = [(words[i][:-1], frozenset((words[i][-1], words[j][-1]))) for i, j in near]
    memo = {}

    def fast(test):
        def look(x, y):
            key = (test, x, y)
            if key not in memo:
                memo[key] = test(x, y)
            return memo[key]
        return look
    quick = {k: fast(t) for k, t in tests.items()}
    seen = {k: [] for k in tests}
    for d in dealt(words, near, random.Random(seed), times, groups):
        for k, t in quick.items():
            seen[k].append(number(d, t))
    return {k: (number(here, t), seen[k]) for k, t in quick.items()}


def shown(words, near, test):
    name = lambda w: "-".join(w)
    return sorted(" / ".join(sorted((name(words[i]), name(words[j])))) for i, j in near if test(words[i][-1], words[j][-1]))


def told(result):
    out = wl.summary(*result)
    out["passes"] = out["p"] < MARK
    return out


def tails(words):
    """The ends of words whose beginning is lost, without those that a longer word here may complete."""
    cells, prose = wl._younger_texts()
    found = set()
    for text in cells + prose:
        for token in re.split(r"[\s,;•()]+", re.sub(r"\{/?u\}", "", text)):
            m = re.fullmatch(rf"[^\[\]]*\]-?({SIGN}(?:-{SIGN})+)[.:=]?", token)
            if m:
                found.add(signs(m[1]))
    ends = {w[n:] for w in words for n in range(len(w))} | {t[n:] for t in found for n in range(1, len(t))}
    return sorted(t for t in found - ends if len(t) > 2)


def fresh(words):
    lost = tails(words)
    both = [*words, *lost]
    n = len(words)
    near = []
    for i, j in itertools.combinations(range(len(both)), 2):
        if j < n:
            continue
        a, b = both[i][:-1], both[j][:-1]
        k = min(len(a), len(b))
        # a whole word may not be shorter than what is left of the other
        if a[-k:] == b[-k:] and (i >= n or len(a) >= len(b)):
            near.append((i, j))
    groups = [(i >= n, len(w)) for i, w in enumerate(both)]
    got = count(both, {"swap": te_ti, "vowel": swapped}, 3, groups=groups, near=near)
    return {"pieces": len(lost), "pieces_in_te_or_ti": sum(t[-1] in ("TE", "TI") for t in lost), "alike_but_for_the_last_sign": len(near),
            "swap": wl.summary(*got["swap"]), "vowel": wl.summary(*got["vowel"]), "pairs": shown(both, near, swapped)}


def place():
    """Words of tablets in TE and TI, by site."""
    whole, at, texts = printed_whole(tables_only=True), collections.defaultdict(set), collections.defaultdict(set)
    for record in json.loads(wl.source("pyaegean-linear-a-inscriptions")):
        if not on_tablet(record):
            continue
        for token in record["words"]:
            w = signs(token)
            if len(w) > 2 and w in whole and w[-1] in ("TE", "TI"):
                name = re.sub("[a-d]$", "", record["name"])
                at[w].add(re.match("[A-Z]+", name)[0])
                texts[name].add(w)
    rows = [(w[-1], side) for w, sites in sorted(at.items()) for side in sorted({s == "HT" for s in sites})]
    ends, sides = [e for e, _ in rows], [s for _, s in rows]

    def gap(ends):
        ti = [e == "TI" for e in ends]
        n = sum(sides)
        return sum(t for t, s in zip(ti, sides) if s) / n - sum(t for t, s in zip(ti, sides) if not s) / (len(sides) - n)
    here, rnd, more = gap(ends), random.Random(4), 0
    for _ in range(SHUFFLES):
        pool = ends[:]
        wl.shuffle(pool, rnd)
        more += abs(gap(pool)) >= abs(here) - 1e-9
    p = (more + 1) / (SHUFFLES + 1)
    tally = collections.Counter(rows)
    return {
        "haghia_triada": {"te": tally["TE", True], "ti": tally["TI", True]}, "elsewhere": {"te": tally["TE", False], "ti": tally["TI", False]},
        "p": round(p, 4), "passes": p < MARK,
        "words": sorted(f"{'-'.join(w)}: {', '.join(sorted(s))}" for w, s in at.items()),
        "several": sum(len(ws) > 1 for ws in texts.values()),
        "together": sorted(f"{name}: {', '.join(sorted('-'.join(w) for w in ws))}" for name, ws in texts.items() if len({w[-1] for w in ws}) == 2),
    }


def free(words):
    """How many words would show both endings if each writing had either by luck."""
    mine = {w for w in words if w[-1] in ("TE", "TI")}
    texts = collections.defaultdict(set)
    for record in json.loads(wl.source("pyaegean-linear-a-inscriptions")):
        for token in record["words"]:
            if signs(token) in mine:
                texts[signs(token)[:-1]].add(re.sub("[a-d]$", "", record["name"]))
    te = sum(w[-1] == "TE" for w in mine) / len(mine)
    times = {base: max(1, len(texts[base])) for base in {w[:-1] for w in mine}}
    chances = [1 - te ** n - (1 - te) ** n for n in times.values()]
    spread = [1.0]  # the chance of 0, 1, 2 ... words with both
    for c in chances:
        spread = [a * (1 - c) + b * c for a, b in zip(spread + [0], [0] + spread)]
    return {"words": len(times), "in_two_texts_or_more": sum(n > 1 for n in times.values()), "pairs_expected": round(sum(chances), 2),
            "none_or_one": round(sum(spread[:2]), 3), "which": ", ".join(f"{'-'.join(b)} {n}" for b, n in sorted(times.items()) if n > 1)}


def linear_b_lists(size):
    """Lists of different words of three signs or more, drawn by whole tablets of Linear B."""
    held, texts = wl.linear_b(), []
    for doc in json.loads(wl.source("damos-linear-b-corpus"))["documents"]:
        text = re.sub("[⌞⌟⌜⌝'\"?±~]", "", unicodedata.normalize("NFD", doc["content"])).replace("\xa0", " ").replace(wl.DOT, "")
        here = {tuple(token.strip(".:").split("-")) for token in re.split(r"[\s,/;|•↓→]+", text)}
        texts.append(sorted(w for w in here if len(w) > 2 and w in held))
    texts, rnd = [t for t in texts if t], random.Random(6)
    for _ in range(DRAWS):
        words = set()
        for t in rnd.sample(texts, len(texts)):
            words.update(t)
            if len(words) >= size:
                break
        yield sorted(words)


def main():
    words = [w for w in linear_a() if len(w) > 2]
    near = twins(words)
    got = count(words, {"swap": te_ti, "vowel": swapped}, 1)
    without = [w for w in words if w not in KNOWN]
    rest = count(without, {"swap": te_ti, "vowel": swapped}, 2)
    pairs = ["ae", "ai", "ao", "au", "ei", "eo", "eu", "io", "iu", "ou"]
    each = count(words, {v: (lambda x, y, v=v: swapped(x, y, v)) for v in pairs}, 5)
    seen = got["swap"][1]
    needed = next(n for n in range(99) if (sum(c >= n for c in seen) + 1) / (SHUFFLES + 1) < MARK)
    may, rnd, reach = sum(w[-1] in ("TE", "TI") for w in words), random.Random(7), {}
    for name, share in (("1_in_20", 1 / 20), ("1_in_10", 1 / 10), ("1_in_5", 1 / 5)):
        reach[name] = round(sum(c + sum(rnd.random() < share for _ in range(may)) >= needed for c in seen) / SHUFFLES, 3)
    drawn = [count(ws, {"vowel": swapped}, i, times=500)["vowel"] for i, ws in enumerate(linear_b_lists(len(words)))]
    # 500 shuffles cannot reach far below 1 in 60, but they tell on which side of it a list falls
    passing = sum((sum(c >= o for c in cs) + 1) / 501 < MARK for o, cs in drawn)
    wl.write(".yidam/computed/te-or-ti.yml", ["Written by .yidam/capabilities/te-or-ti.py, which states the rules. Do not edit."], {
        "words": len(words), "in_te": sum(w[-1] == "TE" for w in words), "in_ti": sum(w[-1] == "TI" for w in words), "alike_but_for_the_last_sign": len(near),
        "swap": told(got["swap"]), "swap_without_ta_na": wl.summary(*rest["swap"]),
        "vowel": told(got["vowel"]), "vowel_without_ta_na": wl.summary(*rest["vowel"]),
        "vowel_pairs": shown(words, near, swapped),
        "place": place(), "fresh": fresh(words),
        "every_vowel": {v.upper(): wl.summary(*each[v]) for v in pairs},
        "free": free(words),
        "reach": {"swap_pairs_needed": needed, "swap": reach,
                  "vowel_in_linear_b": {"lists": DRAWS, "passes": round(passing / DRAWS, 3), "pairs_on_average": round(sum(o for o, _ in drawn) / DRAWS, 2),
                                        "chance_on_average": round(sum(sum(cs) / len(cs) for _, cs in drawn) / DRAWS, 2)}},
    })


if __name__ == "__main__":
    main()
