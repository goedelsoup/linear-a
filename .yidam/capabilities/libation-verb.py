"""How easily does the libation word match an Akkadian verb by accident?

Gordon (1957) reads JA-SA-SA-RA-ME and A-SA-SA-RA-ME as "he sets aright" and "I set aright". The Babylonian form he
gives is useser (s for the sound sh), one form for both persons, and he supposes "perhaps (y)asassar" in the Akkadian
of Linear A. So he takes a prefix, any vowels, the causative stem of the verb, and leaves ME out without a word.
The rules, fixed and committed before the script was first run, give every word and every verb the same freedom:
  words      Linear A words that begin with a vowel sign or a sign of the J- row, which stands for the prefix. The
             consonants of the signs after it are compared. All signs must have an agreed value
  verbs      every verb of the Akkadian glossary of the scribes' lists. The consonant rules are those of akkadian.py: k,
             q and g are one, r and l, p and b, and all the s-like sounds; verbs with h never match
  forms      the plain stem has the consonants of the verb, and the causative an s-like sound before them. A first n
             or w may be missing, as it is in such forms. A doubled consonant counts once
  strict     the consonants of the word are those of a form, with none left over but a last m, which can be the
             Akkadian ending -am or -ma
  gordon     the same, or the last sign of the word is left out, as he leaves out ME
  loose      the same as gordon, and a t may stand after the first consonant, as in the perfect
  any_verb, fitting   whether any verb will do, or only one whose meaning suits a gift to a god. Those are chosen by their English
             guide words alone, listed in FITTING; Gordon's own verb, eseru, is added to them
  made_up    the chance that a made-up word of as many signs matches: the prefix, then inner and last signs as often
             as Linear A words have them there
  real       how many real words of four signs and more match, the libation word and its forms left out
Pass mark: the likeness is more than chance if a made-up word of five signs matches some fitting verb, by the
rules of `gordon`, less than 1 time in 20. Consonants are all that is tested. The vowels are against the reading as it
stands, and `attested` lists the forms of the verb that the glossary has.
  reach      how many of the finite forms in the glossary the rules can find under their own verb, to show that the rules
             would know a real Akkadian verb
What was known before: that the glossary has 943 verbs, their guide words, and three entries for eseru. No match had been counted.
Run with `yidam run libation-verb`. Nothing is random, so the same sources give the same figures.
"""
import collections
import re
import sys
import unicodedata

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import akkadian as ak
import word_lists as wl
from printed_words import linear_a

FITTING = {"give", "grant", "present", "provide", "entrust", "(en)trust", "assign", "put", "put (down)", "set", "place in order", "put, keep in order",
           "pour", "pour (a libation)", "pour (out)", "pour out", "sprinkle", "sprinkle (with)", "anoint", "slaughter", "pray", "praise", "supplicate", "request",
           "ask", "appeal", "appeal to", "wish", "wish (for)", "swear", "devote oneself", "bow", "bow down", "bow o.s. down", "kneel", "prostrate", "prostrate oneself",
           "sing (of)", "raise", "lift", "bring", "name", "to name", "do a favour", "help", "guard", "take pity"}
OWN = "ešēru"
LIBATION = re.compile(r"^(?:A|JA)-SA-SA-RA")


def plain(word):
    """The word in short vowels, or None if it has an h or a sound Linear A cannot show."""
    w = unicodedata.normalize("NFC", re.sub("[\u0304\u0302]", "", unicodedata.normalize("NFD", word.lower())))
    w = re.sub("[ʾʿʔ'’]", "", w)
    return w if re.fullmatch(f"[{''.join(ak.SOUNDS)}aeiou]+", w) else None


def bones(w):
    return "".join(ak.SOUNDS[c] for c in re.sub(r"([^aeiou])\1", r"\1", w) if c in ak.SOUNDS)


def stems(verb, loose=False):
    """The consonants a form of the verb may have after its prefix."""
    w = plain(verb)
    if not w:
        return set()
    root = bones(re.sub("m$", "", w))
    roots = {root} | ({root[1:]} if root[:1] in ("N", "W") else set())
    out = roots | {"S" + r for r in roots}
    if loose:
        out |= {r[0] + "T" + r[1:] for r in out if r}
    return {s for s in out if len(s) > 1}


def pool(verbs, grade):
    """Every string of consonants that counts as a match. Leaving a sign out is dealt with in `match`."""
    base = set().union(*(stems(v, grade == "loose") for v in verbs))
    return base | {s + "M" for s in base}


def match(parts, good, grade):
    """`parts`: the consonant class of each sign after the prefix, "" for a vowel sign."""
    if "".join(parts) in good:
        return True
    return grade != "strict" and len(parts) > 2 and "".join(parts[:-1]) in good


def made_up(signs, inner, last, good, grade):
    """The exact chance for a word of so many signs, the prefix among them."""
    a, b = sum(inner.values()), sum(last.values())
    heads = {(): 1.0}
    for _ in range(signs - 2):
        heads = {(*h, c): p * n / a for h, p in heads.items() for c, n in inner.items()}
    return sum(p * n / b for h, p in heads.items() for c, n in last.items() if match((*h, c), good, grade))


def main():
    entries = [e for e in ak.glossary(ak.archive(), "akk") if e["pos"] == "V"]
    verbs = {"any_verb": sorted({e["cf"] for e in entries})}
    verbs["fitting"] = sorted({e["cf"] for e in entries if e["gw"] in FITTING} | {OWN})
    stock = [w for w in linear_a() if all(map(ak.of_sign, w))]
    long_ones = [w for w in stock if len(w) > 2]
    inner = collections.Counter(ak.of_sign(s)[0] for w in long_ones for s in w[1:-1])
    last = collections.Counter(ak.of_sign(w[-1])[0] for w in long_ones)
    begins = lambda w: ak.of_sign(w[0])[0] in ("", "J")
    real = [w for w in stock if len(w) > 3 and begins(w) and not LIBATION.match("-".join(w))]
    after = lambda w: tuple(ak.of_sign(s)[0] for s in w[1:])
    word = ("JA", "SA", "SA", "RA", "ME")
    report = {"verbs": {k: len(v) for k, v in verbs.items()}, "real_words": len(real)}
    for grade in ("strict", "gordon", "loose"):
        section = {}
        for kind, vs in verbs.items():
            good = pool(vs, grade)
            hits = [w for w in real if match(after(w), good, grade)]
            section[kind] = {**{f"made_up_{n}_signs": round(made_up(n, inner, last, good, grade), 4) for n in (4, 5, 6)},
                             "real_matching": len(hits), "real_share": round(len(hits) / len(real), 3),
                             "libation_word_matches": match(after(word), good, grade)}
        report[grade] = section
    p = report["gordon"]["fitting"]["made_up_5_signs"]
    report["main"] = {"chance": p, "passes": bool(p < 0.05 and report["gordon"]["fitting"]["libation_word_matches"])}
    report["verbs_the_word_matches"] = [f"{v}: {', '.join(sorted({e['gw'] for e in entries if e['cf'] == v}))}" for v in verbs["any_verb"] if match(after(word), pool([v], "gordon"), "gordon")]
    good = pool(verbs["fitting"], "gordon")
    report["real_words_matching_a_fitting_verb"] = [f"{'-'.join(w)}: {', '.join(v for v in verbs['fitting'] if match(after(w), pool([v], 'gordon'), 'gordon'))}" for w in real if match(after(w), good, "gordon")]
    finite, known = 0, 0
    for e in entries:
        for n in e.get("norms", []):
            w = plain(n["n"])
            if w and re.match("[iu]", w) and w != plain(e["cf"]) and plain(e["cf"]) and not re.match("[iu]", plain(e["cf"])):
                finite += 1
                known += any(re.fullmatch(s + "M?", bones(w)) for s in stems(e["cf"], True))
    report["reach"] = {"finite_forms": finite, "found": known, "share": round(known / finite, 3)}
    report["attested"] = sorted({n["n"] for e in entries if e["cf"] == OWN for n in e.get("norms", [])})
    report["fitting_verbs"] = verbs["fitting"]
    wl.write(".yidam/computed/libation-verb.yml", ["Written by .yidam/capabilities/libation-verb.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
