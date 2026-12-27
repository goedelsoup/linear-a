"""How easily does a Linear A word fit a Cretan place name by accident?

DI-KI-TE-TE at Petsofas is read as Dikte, which Linear B writes di-ka-ta. The consonants agree and
the vowels do not, so the question is how much a fit as loose as that is worth.
The rules, fixed before any fit was counted, except that the DI-KI words and di-ka-ta were known:
  - a name is a Cretan place name of three or more signs of agreed value, in one of two lists;
  - bennet: every such name that Bennet 2011 gives in the Linear B spelling, as its catalog entry
    lists them;
  - marked_to: every word at Knossos with the ending -de, "to", taken off. It is made by rule and
    holds some words that are not places, such as wo-i-ko, "house";
  - a word fits a name if it begins with it, straight away or after one A- or JA-. What follows
    the name is free;
  - exact: every sign is the same;
  - like_dikte: every consonant is the same and at least one whole sign, which is what di-ka-ta
    and DI-KI-TE have;
  - consonants: every consonant is the same. A sign that is only a vowel counts as a consonant of
    its own;
  - the DI-KI words are left out of the counts, since they raised the question.
One count was added after the first run: loose_only, the words whose closest fit is like_dikte. The
exact fits had already been found by shared-words, and they hide how the loose ones do alone.
Chance is measured in two ways:
  made_up_words  words of the same lengths, whose first, middle and last signs are drawn as often as
                 Linear A words have them there
  other_names    the place names replaced by as many other Knossos words of the same lengths
Run with `yidam run place-names`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import glob
import math
import random
import re
import sys

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from printed_words import linear_a_in_agreed_signs

BENNET = [tuple(n.split("-")) for n in (
    "a-mi-ni-so a-pa-ta-wa da-da-re-jo di-ka-ta e-ko-so ka-ta-ra-i ko-no-so ku-do-ni-ja o-du-ru-wo pa-i-to "
    "pu-na-so ra-su-to ru-ki-to se-to-i-ja si-ra-ro su-ki-ri-ta su-ri-mo ti-ri-to tu-ri-so u-ta-no wi-na-to").split()]
DIKTE, PREFIXES = ("di", "ka", "ta"), ("a", "ja")
GRADES = ("exact", "like_dikte", "consonants")
bones = lambda word: tuple(map(wl.consonant, word))


def grade(piece, name):
    """The closest grade at which a piece as long as the name fits it, or None."""
    if bones(piece) != bones(name):
        return None
    same = sum(p == n for p, n in zip(piece, name))
    return 0 if same == len(name) else 1 if same else 2


def fits(word, by_bones, prefixes=PREFIXES):
    """name -> grade for every name the word begins with."""
    found, bare = {}, bones(word)
    for start in (0, 1) if word[0] in prefixes else (0,):
        for end in range(start + 3, len(word) + 1):
            for name in by_bones.get(bare[start:end], ()):
                found[name] = min(found.get(name, 2), grade(word[start:end], name))
    return found


def index(names):
    by_bones = collections.defaultdict(list)
    for name in names:
        by_bones[bones(name)].append(name)
    return by_bones


def counts(words, names, prefixes=PREFIXES):
    """How many words fit a name at each grade or closer, how many names are fitted, and loose_only."""
    by_bones, words_at, names_at, loose = index(names), [0] * 3, [set(), set(), set()], 0
    for w in words:
        found = fits(w, by_bones, prefixes)
        if not found:
            continue
        loose += min(found.values(), default=2) == 1
        for g in range(3):
            words_at[g] += any(f <= g for f in found.values())
            names_at[g] |= {n for n, f in found.items() if f <= g}
    return words_at + [len(s) for s in names_at] + [loose]


class Maker:
    """Draws words with the signs Linear A words have in first, middle and last place."""

    def __init__(self, words, seed):
        self.rnd = random.Random(seed)
        self.first = [w[0] for w in words]
        self.middle = [s for w in words for s in w[1:-1]]
        self.last = [w[-1] for w in words]

    def word(self, n):
        pick = self.rnd.choice
        return (pick(self.first),) + tuple(pick(self.middle) for _ in range(n - 2)) + (pick(self.last),)


def test(words, names, pool, prefixes=PREFIXES, trials=2000):
    maker, rnd, lengths = Maker(words, 1), random.Random(2), collections.Counter(map(len, names))
    others = {n: sorted(w for w in pool if len(w) == n and w not in names) for n in lengths}
    made = [counts([maker.word(len(w)) for w in words], names, prefixes) for _ in range(trials)]
    other = [counts(words, [w for n, k in lengths.items() for w in rnd.sample(others[n], k)], prefixes) for _ in range(trials)]
    seen, report = counts(words, names, prefixes), {"words": len(words), "names": len(names)}
    for i, label in enumerate([f"words_fitting_{g}" for g in GRADES] + [f"names_fitted_{g}" for g in GRADES] + ["words_fitting_loose_only"]):
        report[label] = {"made_up_words": wl.summary(seen[i], [t[i] for t in made]),
                         "other_names": wl.summary(seen[i], [t[i] for t in other])}
    by_bones = index(names)
    report["fits"] = sorted(f"{wl.name(n)}: {wl.name(w).upper()}, {GRADES[g]}" for w in words for n, g in fits(w, by_bones, prefixes).items())
    return report


def chance_of(name, words):
    """The chance that three or more signs after a prefix fit one given name, by grade, worked out exactly."""
    places = [collections.Counter(w[0] for w in words)] + [collections.Counter(s for w in words for s in w[1:-1])] * (len(name) - 1)
    share = lambda c, test: sum(k for s, k in c.items() if test(s)) / sum(c.values())
    same = [share(c, lambda s: s == n) for c, n in zip(places, name)]
    bone = [share(c, lambda s: wl.consonant(s) == wl.consonant(n)) for c, n in zip(places, name)]
    every = math.prod(bone)
    return {"exact": math.prod(same), "like_dikte": every - math.prod(b - s for b, s in zip(bone, same)), "consonants": every}


def palaikastro_words():
    """The different words on the stone vessels of Palaikastro and Petsofas with their first three signs left, A- or JA- taken off."""
    cores = set()
    for path in sorted(glob.glob(".yidam/corpus/inscription/pk-za-*.yml")):
        with open(path, encoding="utf-8") as f:
            text = re.search(r'^  content: "(.*?)\.? \[verified\]"$', f.read(), re.M)[1]
        text = re.sub(r"-\s*/\s*-", "-", text).replace("?", "")
        for token in re.split(r"[\s•/]+", text):
            signs = tuple(re.split(r"-?\[|\.", token)[0].strip("-").lower().split("-"))
            core = signs[1:] if signs[0] in PREFIXES else signs
            if len(core) >= 3 and not token.startswith(("]", "-")):
                cores.add(core[:3])
    return sorted(cores)


a, b = linear_a_in_agreed_signs(), wl.linear_b()
knossos = {w for w in b if len(w) > 2 and "Knossos" in b[w]["sites"]}
marked_to = sorted({w[:-1] for w in b if w[-1] == "de" and len(w) > 3 and "Knossos" in b[w]["sites"]})
every_word = sorted(w for w in a if len(w) > 2)
words = [w for w in every_word if ("di", "ki") not in (w[:2], w[1:3])]

one, local = chance_of(DIKTE, words), palaikastro_words()
maker, draws = Maker(words, 3), 100000
any_name = {}
for label, names in (("bennet", BENNET), ("marked_to", marked_to)):
    by_bones, tally = index(names), [0] * 3
    for _ in range(draws):
        found = fits(maker.word(5)[:4], by_bones, prefixes=())
        for g in range(3):
            tally[g] += any(f <= g for f in found.values())
    any_name[label] = {g: round(t / draws, 4) for g, t in zip(GRADES, tally)}

wl.write(".yidam/computed/place-names.yml", [
    "Linear A words that fit Cretan place names, against chance. Written by `yidam run place-names`.",
    "The method is in .yidam/capabilities/place-names.py and the word rules in word_lists.py and printed_words.py there.",
], {
    "left_out": [wl.name(w).upper() for w in every_word if w not in words],
    "bennet": test(words, BENNET, knossos),
    "bennet_without_doubtful_signs": test([w for w in words if a[w]["undoubted"]], BENNET, knossos),
    "bennet_without_a_prefix_allowed": test(words, BENNET, knossos, prefixes=()),
    "marked_to": {"list": [wl.name(n) for n in marked_to], **test(words, marked_to, knossos)},
    "one_made_up_word_after_a_prefix": {
        "fits_dikte": {k: round(v, 5) for k, v in one.items()},
        "fits_any_of_bennet": any_name["bennet"],
        "fits_any_of_marked_to": any_name["marked_to"],
    },
    "palaikastro_and_petsofas": {
        "different_words": [wl.name(w).upper() for w in local],
        "chance_that_one_or_more_fits_dikte": {k: round(1 - (1 - v) ** len(local), 4) for k, v in one.items()},
        "chance_that_one_or_more_fits_any_of_bennet": {k: round(1 - (1 - v) ** len(local), 4) for k, v in any_name["bennet"].items()},
    },
})
