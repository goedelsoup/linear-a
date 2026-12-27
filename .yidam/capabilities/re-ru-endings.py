"""Do Linear A words in -RE and -RU answer to Linear B words in -ro beyond chance, and why?

The shuffle deals the last signs out again among the Linear A words of the same length. That keeps
how common each ending is in Linear A and how common -ro is in Linear B.
Run with `yidam run re-ru-endings`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import random
import re
import sys

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from printed_words import linear_a, linear_a_in_agreed_signs


def shuffled_endings(words, rnd, trials):
    """Yield the last signs of `words`, dealt out again within each word length."""
    last, places = [w[-1] for w in words], collections.defaultdict(list)
    for i, w in enumerate(words):
        places[len(w)].append(i)
    for _ in range(trials):
        dealt = last[:]
        for where in places.values():
            signs = [last[i] for i in where]
            wl.shuffle(signs, rnd)
            for i, s in zip(where, signs):
                dealt[i] = s
        yield dealt


def pairing(a_words, b_words):
    """A function from last signs to (Linear A ending, Linear B ending) -> words that show it."""
    ends = collections.defaultdict(set)
    for w in b_words:
        ends[w[:-1]].add(w[-1])
    partners = [ends.get(w[:-1], ()) for w in a_words]

    def pairs(last):
        return collections.Counter((x, y) for ys, x in zip(partners, last) for y in ys)
    return pairs


def endings(a_words, b_words, trials):
    a_words = sorted(a_words)
    pairs = pairing(a_words, b_words)

    def to_o(p, vowels):
        """Endings in consonant + vowel, r apart, that answer to the same consonant + o."""
        return sum(n for (x, y), n in p.items() if wl.consonant(x) not in ("r", "vowel")
                   and re.fullmatch(r"[a-z]+[aeiou]", x) and x[-1] in vowels and y == x[:-1] + "o")

    counts = {
        "re_and_ru_to_ro": lambda p: p["re", "ro"] + p["ru", "ro"],
        "re_to_ro": lambda p: p["re", "ro"],
        "ru_to_ro": lambda p: p["ru", "ro"],
        "other_consonants_e_or_u_to_o": lambda p: to_o(p, "eu"),
        "other_consonants_any_vowel_to_o": lambda p: to_o(p, "aeiu"),
    }
    seen = pairs([w[-1] for w in a_words])
    trials = [pairs(last) for last in shuffled_endings(a_words, random.Random(11), trials)]
    return {k: wl.summary(f(seen), [f(t) for t in trials]) for k, f in counts.items()}


def corrected(a_words, b_words, trials=6000):
    """The same matches, allowing that these endings were picked after they were seen to match."""
    a_words = sorted(a_words)
    pairs = pairing(a_words, b_words)
    unlike = lambda last: {k: n for k, n in pairs(last).items() if k[0] != k[1]}
    seen = unlike([w[-1] for w in a_words])
    shuffles = [unlike(last) for last in shuffled_endings(a_words, random.Random(3), trials)]
    rates = collections.defaultdict(collections.Counter)
    for s in shuffles:
        for k, n in s.items():
            rates[k][n] += 1

    def rate(k, n):
        return (sum(c for m, c in rates[k].items() if m >= n) + 1) / (trials + 1)

    def best_two(p):
        """The most matches any two endings together have with one Linear B sign."""
        to = collections.defaultdict(list)
        for (_, y), n in p.items():
            to[y].append(n)
        return max((sum(sorted(v)[-2:]) for v in to.values()), default=0)

    rarest = [min((rate(k, n) for k, n in s.items()), default=1) for s in shuffles]
    any_pair = lambda k: round((sum(r <= rate(k, seen[k]) for r in rarest) + 1) / (trials + 1), 4)
    return {
        "best_two_endings_for_one_linear_b_sign": wl.summary(best_two(seen), [best_two(s) for s in shuffles]),
        "p_that_some_pair_is_as_rare_as_ru_to_ro": any_pair(("ru", "ro")),
        "p_that_some_pair_is_as_rare_as_re_to_ro": any_pair(("re", "ro")),
    }


def changing_vowels(words, trials=4000):
    """Stems that end in one consonant with more than one vowel, for r and for the rest."""
    words = sorted(words)

    def stems(last):
        seen = collections.defaultdict(set)
        for w, s in zip(words, last):
            seen[w[:-1], wl.consonant(s)].add(s)
        groups = collections.Counter(c for (_, c), v in seen.items() if len(v) > 1)
        return groups["r"], sum(n for c, n in groups.items() if c not in ("r", "vowel"))

    seen = stems([w[-1] for w in words])
    shuffles = [stems(last) for last in shuffled_endings(words, random.Random(4), trials)]
    return {k: wl.summary(seen[i], [s[i] for s in shuffles]) for i, k in enumerate(("r", "other_consonants"))}


a, b = linear_a_in_agreed_signs(), wl.linear_b()
long_a, long_b = [w for w in a if len(w) > 2], {w for w in b if len(w) > 2}
sure_a, sure_b = [w for w in long_a if a[w]["undoubted"]], {w for w in long_b if b[w]["undoubted"]}
matched = sorted(w for w in long_a if w[-1] in ("re", "ru") and w[:-1] + ("ro",) in long_b)
others = [w for w in long_a if re.fullmatch(r"[a-z][eu]", w[-1]) and w[-1][0] != "r"]
inside = sorted(w for w in long_a if {"re", "ru"} & set(w[:-1]))
as_ro = [w for w in inside if any(
    tuple("ro" if s == sign and i < len(w) - 1 else s for i, s in enumerate(w)) in long_b
    for sign in ("re", "ru") if sign in w[:-1])]
# Signs written in both scripts whose value is not agreed. DAMOS numbers them; two have a name in Linear A.
UNAGREED = {"pa3", "pi2", "zu", "ju", "swa", "*18", "*19", "*22", "*34", "*35", "*47", "*49", "*56", "*64", "*65", "*79", "*82", "*83", "*86"}
lowered = [tuple(s.lower() for s in w) for w in linear_a()]
left_out = [w for w in lowered if len(w) > 2 and set(w) <= wl.VALUES | UNAGREED and set(w) & (UNAGREED - wl.VALUES)]

wl.write(".yidam/computed/re-ru-endings.yml", [
    "Linear A -RE and -RU against Linear B -ro. Written by `yidam run re-ru-endings`.",
    "The method is in .yidam/capabilities/re-ru-endings.py and the word rules in word_lists.py and printed_words.py there.",
], {
    "matched_words": [f"{wl.name(w).upper()}: Linear B {wl.name(w[:-1])}-ro, {', '.join(sorted(b[w[:-1] + ('ro',)]['sites']))}" for w in matched],
    "tests": {
        "all_words": endings(long_a, long_b, 10000),
        "without_doubtful_signs": endings(sure_a, sure_b, 4000),
        "linear_b_words_at_knossos": endings(long_a, {w for w in long_b if "Knossos" in b[w]["sites"]}, 4000),
        "linear_b_words_not_at_knossos": endings(long_a, {w for w in long_b if "Knossos" not in b[w]["sites"]}, 4000),
        "allowing_for_the_choice": corrected(long_a, long_b),
    },
    "a_name_ending_in_o": {
        "words_in_re_or_ru": sum(w[-1] in ("re", "ru") for w in long_a),
        "that_match": len(matched),
        "words_in_e_or_u_after_another_consonant": len(others),
        "that_match_there": [wl.name(w).upper() for w in sorted(others) if w[:-1] + (w[-1][0] + "o",) in long_b],
    },
    "a_different_sound": {
        "words_with_re_or_ru_before_the_end": len(inside),
        "that_match_if_read_ro": [wl.name(w).upper() for w in as_ro],
        "words_in_ro": sum(w[-1] == "ro" for w in long_a),
    },
    "stems_that_change_their_last_vowel": changing_vowels(a),
    "words_left_out_of_the_count": {
        "with_a_shared_sign_of_no_agreed_value": len(left_out),
        "in_re_or_ru": [wl.name(w).upper() for w in sorted(left_out) if w[-1] in ("re", "ru")],
    },
})
