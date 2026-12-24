"""How easily does a word written beside the grain sign match an Akkadian word for a cereal by accident?

KU-NI-SU stands beside the grain sign on HT 86 and is held to be Akkadian kunashu, "emmer". Unlike the
vessel names it was picked out from many words, so the question has two parts: how often one made-up
word matches as well, and how many of the words beside the grain sign would.
The rules, fixed before any match was counted, except that kunashu was known:
  - the words are all the different whole words that Younger's tables print in the same entry as a
    grain sign, plain or with another sign added to it;
  - cereals: the Akkadian words of the scribes' lists whose guide word is a cereal crop or grain itself;
  - with_products: also flours, groats and other things made of it;
  - consonants, first_vowel: as in vessel-names, by the rules in akkadian.py;
  - every_vowel: the word is written as Linear A would write the whole Akkadian noun, ending included.
    Where two consonants meet or one ends the word, any vowel may follow the first, as RO does
    in KA-RO-PA3 for karpu.
Two things were changed after the first run, when the Chicago dictionary was seen to give kunishu as
another form of kunashu. every_vowel took the place of a rule that forgave the middle vowel, and
  - with_kunishu: the cereals and that form. It is unfair in favour of the match, since no other
    word was given its other forms.
Chance is that of made-up words, whose first, middle and last signs are drawn as often as Linear A
words have them there, worked out exactly.
Run with `yidam run grain-word`. No random numbers are used.
"""
import collections
import html
import itertools
import math
import re
import sys
import unicodedata

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from akkadian import SOUNDS, VOWELS, archive, at_least, forms, glossary, index, matches, of_sign
from printed_words import SIGN, linear_a, signs

CEREAL = re.compile(r"(?i)^\(?(a |a kind of |a type of |a kind of good quality |a term for )*(emmer|barley|wheat|millet|grain|cereals?)\)?$")
PRODUCT = re.compile(r"(?i)flour\b|parched|roasted (grain|barley)|groat")
KU_NI_SU = ("KU", "NI", "SU")
GRADES = ("consonants", "first_vowel", "every_vowel")


def beside_grain():
    """The different whole words in entries with a grain sign, from Younger's tables."""
    found = set()
    for entry in ("younger-ht-texts", "younger-other-texts"):
        for row in re.split(r"(?i)</?tr[^>]*>", wl.source(entry)):
            row = re.sub(r"(?i)</?(sub|u)>", "", row)
            cells = [re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", c))).strip() for c in re.split(r"(?i)<td[^>]*>", row)[1:]]
            if len(cells) >= 4 and any(re.search(r"(?<![A-Z*-])GRA(?![A-Z-])", c) for c in cells[2:3]):
                for token in re.split(r"[\s•]+", cells[1]):
                    if re.fullmatch(rf"{SIGN}(?:-{SIGN})+", token):
                        found.add(signs(token))
    return sorted(found)


def pattern(word):
    """An Akkadian noun as (consonant class, vowel or "any") for each sign, or None if it has an h."""
    w = unicodedata.normalize("NFC", re.sub("[\u0304\u0302ʾʿ]", "", unicodedata.normalize("NFD", word.lower())))
    w = re.sub(r"([^aeiou])\1", r"\1", w)
    parts = re.findall(r"([^aeiou]?)([aeiou]|(?=[^aeiou])|$)", w)
    if any(c and c not in SOUNDS for c, _ in parts):
        return None
    return tuple((SOUNDS.get(c, ""), VOWELS.get(v, "any")) for c, v in parts if c or v)


def written(word, patterns):
    """The nouns this word would be a full spelling of."""
    sounds = [of_sign(s) for s in word]
    return {n for n, p in patterns.items() if p and len(p) == len(word)
            and all(c == d and v in (u, "any") for (d, u), (c, v) in zip(sounds, p))}


def odds(length, stock, found, patterns):
    """grade -> the exact chance that a made-up word of this length matches."""
    places = [collections.Counter(of_sign(w[0]) for w in stock)]
    places += [collections.Counter(of_sign(s) for w in stock for s in w[1:-1])] * (length - 2)
    places += [collections.Counter(of_sign(w[-1]) for w in stock)]
    sizes, total = [sum(c.values()) for c in places], dict.fromkeys(GRADES, 0.0)
    for p in {p for p in patterns.values() if p and len(p) == length}:  # a sum, so at most this where two overlap
        total["every_vowel"] += math.prod(sum(n for (d, u), n in place.items() if c == d and v in (u, "any")) / size
                                          for (c, v), place, size in zip(p, places, sizes))
    longest = max(len(k) for k in found if isinstance(k, str))
    # Built up sign by sign, so that beginnings which no word has can be dropped.
    starts = {("", None): 1.0}
    for i, (place, size) in enumerate(zip(places, sizes)):
        nexts = collections.Counter()
        for ((bones, vowel), p), ((c, v), n) in itertools.product(starts.items(), place.items()):
            now = bones + c
            if len(now) <= longest:
                nexts[now, vowel if bones else (v if c else None)] += p * n / size
        starts = nexts
    for (bones, vowel), p in starts.items():
        total["consonants"] += p * (bones in found)
        total["first_vowel"] += p * ((bones, vowel) in found)
    return total


def main():
    akk = glossary(archive(), "akk")
    cereals = sorted({e["cf"] for e in akk if CEREAL.search(e["gw"])})
    products = sorted(set(cereals) | {e["cf"] for e in akk if PRODUCT.search(e["gw"])})
    stock = [w for w in linear_a() if all(map(of_sign, w))]
    beside = beside_grain()
    usable = [w for w in beside if all(map(of_sign, w))]
    report = {"words_beside_the_grain_sign": len(beside), "of_those_with_known_sounds": len(usable)}
    for label, pool in (("cereals", cereals), ("with_products", products), ("with_kunishu", cereals + ["kunīšu"])):
        found, section = index(pool), {"words": len(pool), "words_that_can_be_written": sum(bool(forms(w)) for w in pool)}
        patterns = {w: pattern(w) for w in pool}
        by_length = {n: odds(n, stock, found, patterns) for n in {len(w) for w in usable} | {3}}
        for grade in GRADES:
            fits = (lambda w: written(w, patterns)) if grade == "every_vowel" else (lambda w: matches(w, found, grade))
            hits = {w: sorted(fits(w)) for w in usable if fits(w)}
            chances = [by_length[len(w)][grade] for w in usable]
            others = [w for w in stock if len(w) == 3 and w != KU_NI_SU]
            real = sum(bool(fits(w)) for w in others)
            section[grade] = {
                "ku_ni_su": ", ".join(hits.get(KU_NI_SU, [])) or "none",
                "one_made_up_word_of_three_signs": round(by_length[3][grade], 5),
                "other_real_words_of_three_signs": f"{real} of {len(others)}",
                "beside_the_grain_sign": {"matching": len(hits), "expected_by_chance": round(sum(chances), 3),
                                          "p_one_or_more": round(at_least(1, chances), 3), "p_as_many": round(at_least(len(hits), chances), 3)},
                "matches": [f"{wl.name(w)}: {', '.join(h)}" for w, h in sorted(hits.items())],
            }
        report[label] = section
    report["the_words"] = [wl.name(w) for w in beside]
    report["the_cereals"] = cereals
    report["the_products"] = sorted(set(products) - set(cereals))
    wl.write(".yidam/computed/grain-word.yml", ["Written by .yidam/capabilities/grain-word.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
