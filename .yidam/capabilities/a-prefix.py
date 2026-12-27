"""Is A- added to Linear A words more often than chance allows, in words not counted before?

Among whole words of three signs or more A- makes three pairs, as A-PA-RA-NE beside PA-RA-NE. They are what raised
the question, and their chance is already in i-prefix.yml, so counting them again would show nothing. Two things had
not been counted. The rules were fixed before either was, when only the number of the pieces was known:
  fresh     the words Younger prints with their beginning whole and their end lost. A piece is what stands before the
            break, doubtful signs allowed. It is left out if it begins a whole word of the list or a longer piece, since
            it may be that very word. A pair is a word or piece with one sign more at the start than another, where the
            other has three signs or more and begins with a consonant, and where at least one of the two is a piece.
            Two agree if they are the same as far as the shorter piece goes. Each longer word counts once.
            The shuffle is that of i-prefix: first signs are dealt out again among words of the same length.
            Mark: A- is borne out by fresh words if fewer than 1 in 20 shuffles give it as many pairs.
  ordinary  how often some first sign makes three pairs or more in lists of whole words as large as this one and with
            the same lengths. They are drawn from Linear B, which mostly changes its endings, and from Hattic, which has
            prefixes and is spelled out in open syllables by syllables.py.
            Mark: three pairs are out of the ordinary if fewer than 1 in 20 lists of Linear B have a sign with as many.
            `a_alone` is the same for the sign a, which is the smaller question, since A- was not chosen beforehand.
The fresh words are few, so `reach` says what the first count could have found. If A- were added in them as often as
in the whole words, the three pairs would be matched by `pairs_expected`, in proportion to how many comparisons there
are of each kind. `found` is how often as many as the mark needs would then turn up, by Poisson.
Run with `yidam run a-prefix`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import math
import random
import re
import sys

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from printed_words import SIGN, linear_a, signs
from syllables import spell, tlhdig

VOWELS = {"A", "E", "I", "O", "U", "AU"}
SHUFFLES, DRAWS = 10000, 2000


def pieces(words):
    """The beginnings of words whose end is lost, without those that a longer word here may complete."""
    cells, prose = wl._younger_texts()
    found = set()
    for text in cells + prose:
        for token in re.split(r"[\s,;•()]+", re.sub(r"\{/?u\}", "", text)):
            m = re.match(rf"({SIGN}(?:-{SIGN})+)-?\[", token)
            if m:
                found.add(signs(m[1]))
    begun = {w[:n] for w in words for n in range(1, len(w) + 1)} | {p[:n] for p in found for n in range(1, len(p))}
    return sorted(found - begun)


def agree(a, a_is_piece, b, b_is_piece):
    if a_is_piece and b_is_piece:
        n = min(len(a), len(b))
        return a[:n] == b[:n]
    return b[:len(a)] == a if a_is_piece else a[:len(b)] == b


def fresh(words, broken):
    group = [(w, False) for w in words if len(w) > 3] + [(p, True) for p in broken if len(p) > 3]
    bases = [(w, False) for w in words if len(w) > 2 and w[0].upper() not in VOWELS] + [(p, True) for p in broken if len(p) > 2 and p[0] not in VOWELS]
    met = [[b for b, cut in bases if (is_piece or cut) and agree(w[1:], is_piece, b, cut)] for w, is_piece in group]
    hits = [i for i, m in enumerate(met) if m]
    first, where = [w[0] for w, _ in group], collections.defaultdict(list)
    for i, (w, _) in enumerate(group):
        where[len(w)].append(i)
    rnd, counts = random.Random(14), []
    for _ in range(SHUFFLES):
        dealt = first[:]
        for places in where.values():
            pool = [first[i] for i in places]
            wl.shuffle(pool, rnd)
            for i, s in zip(places, pool):
                dealt[i] = s
        counts.append(sum(dealt[i] == "A" for i in hits))
    needed = next(n for n in range(len(hits) + 2) if sum(c >= n for c in counts) < SHUFFLES / 20)
    a_words = [cut for w, cut in group if w[0] == "A"]
    cut_bases = sum(cut for _, cut in bases)
    old = a_words.count(False) * (len(bases) - cut_bases)
    new = a_words.count(False) * cut_bases + a_words.count(True) * len(bases)
    expected = 3 * new / old
    show = lambda w, cut: "-".join(w) + ("[" if cut else "")
    cut_of = dict(bases)
    return {
        "pieces": len(broken), "longer_words": len(group), "of_them_in_a": len(a_words), "pieces_among_these": a_words.count(True),
        "words_to_match": len(bases), "pieces_to_match": cut_bases,
        "words_that_add_a_sign_to_another": len(hits),
        "a_pairs": wl.summary(sum(first[i] == "A" for i in hits), counts),
        "pairs_needed": needed,
        "borne_out": sum(first[i] == "A" for i in hits) >= needed,
        "reach": {"pairs_expected": round(expected, 2), "found": round(1 - sum(math.exp(-expected) * expected ** k / math.factorial(k) for k in range(needed)), 3)},
        "all_pairs": sorted(f"{show(*group[i])} / {', '.join(show(b, cut_of[b]) for b in met[i])}" for i in hits),
    }


def added(words):
    """first sign -> how many whole words it makes out of others of three signs or more that begin with a consonant."""
    base = {w for w in words if len(w) > 2 and w[0].upper() not in VOWELS}
    return collections.Counter(w[0] for w in words if w[1:] in base)


def ordinary(words):
    here, profile = added(words), collections.Counter(min(len(w), 6) for w in words if len(w) > 2)
    most = max(here.values())
    lists = {"linear_b": wl.linear_b(), "hattic": {tuple(c + v for c, v in spell(w)) for lot in tlhdig() for language, w, _ in lot if language == "hattic"}}
    out = {"words": sum(profile.values()), "a_pairs": here["A"], "most_pairs_of_one_sign": most}
    for name, held in lists.items():
        groups = collections.defaultdict(list)
        for w in sorted(held):
            if len(w) > 2:
                groups[min(len(w), 6)].append(w)
        rnd, seen = random.Random(name), []
        for _ in range(DRAWS):
            seen.append(added([w for n, k in sorted(profile.items()) for w in wl.front(groups[n], k, rnd)]))
        signs_with = collections.Counter(s for c in seen for s, n in c.items() if n >= most)
        out[name] = {
            "words_in_all": sum(map(len, groups.values())), "enough_of_every_length": all(len(groups[n]) >= k for n, k in profile.items()),
            "lists_with_a_sign_as_often": round(sum(max(c.values(), default=0) >= most for c in seen) / DRAWS, 4),
            "a_alone": round(sum(c["a"] >= here["A"] for c in seen) / DRAWS, 4),
            "pairs_of_a_on_average": round(sum(c["a"] for c in seen) / DRAWS, 2),
            "pairs_of_all_signs_on_average": round(sum(sum(c.values()) for c in seen) / DRAWS, 2),
            "signs_that_did_it_most": ", ".join(f"{s}- {n}" for s, n in signs_with.most_common(4)),
        }
    out["out_of_the_ordinary"] = out["linear_b"]["lists_with_a_sign_as_often"] < 0.05
    return out


def main():
    words = linear_a()
    wl.write(".yidam/computed/a-prefix.yml", ["Written by .yidam/capabilities/a-prefix.py, which states the rules. Do not edit."],
             {"fresh": fresh(words, pieces(words)), "ordinary": ordinary(words)})


if __name__ == "__main__":
    main()
