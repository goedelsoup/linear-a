"""How easily do the vessel names on HT 31 match Akkadian vessel words by accident?

HT 31 writes words over pictures of vessels, so their meaning is roughly known. Gordon, and Pope and
Davis after, match some of them with Semitic vessel words. The question is how many of any five words
would match as well.
The rules, fixed before any match was counted, except that the proposed matches were known:
  - the names are the five Gordon calls legible: QA-PA3, SU-PU, KA-RO-PA3, SU-PA3-RA, PA-TA-QE;
  - the vessel words are the Akkadian words of the scribes' own lists whose guide word is a vessel,
    chosen by the pattern VESSEL less the few in NOT_VESSELS, looked over by hand;
  - wide: also words with a vessel among their other senses;
  - with_theirs: the first list and the two words the proposals use that it lacks, saplu and kappu.
    It is unfair in favour of the proposals, since words were added because they match;
  - consonants: a name matches if its consonants are those of the word, in order, none left over.
    As Gordon does, vowels are ignored, k and q (and g) are one sound, r and l are one, p and b are
    one and all the s-like sounds are one. A final -n may be missing, and so may the -t of a
    feminine word, which karpu needs from karpatu. Linear A cannot write h, so words with h never match;
  - first_vowel: the vowel after the first consonant agrees as well, with e as i and o as u.
Chance is measured in four ways:
  made_up_words   words of the same lengths, whose first, middle and last signs are drawn as often as
                  Linear A words have them there, worked out exactly from the odds of each length
  other_words     the other real Linear A words of the same lengths, none of them known to be a vessel
  other_akkadian  as many Akkadian nouns, drawn at random, in place of the vessel words
  sumerian        the Sumerian vessel words of the same project. Sumerian is related to neither
One check was added after the first run: if_twice_as_many_vessel_words adds as many random Akkadian
nouns to the list, to stand for vessel words the scribes' lists lack, as they lack saplu.
Run with `yidam run vessel-names`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import hashlib
import io
import itertools
import json
import math
import os
import random
import re
import sys
import unicodedata
import zipfile

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from printed_words import linear_a

NAMES = [tuple(n.split("-")) for n in "QA-PA3 SU-PU KA-RO-PA3 SU-PA3-RA PA-TA-QE".split()]
VESSEL = re.compile(r"(?i)\bvessel\b|\bpot\b|\bjar\b|\bbowl\b|\bcup\b|\bjug\b|goblet|\bvat\b|\btub\b|bucket|flask|cauldron|basin|\bdish\b"
                    r"|container|beer vase|tray|drinking-vessel|offering-vessel|mash-tub")
NOT_VESSELS = re.compile(r"(?i)going downstream|holder|stand\b|leather|cistern|cosmetics|cup-?bearer|office")
# Linear A consonant -> class. A vowel sign has none.
SIGNS = {"k": "K", "q": "K", "p": "P", "t": "T", "d": "D", "s": "S", "z": "S", "r": "R", "m": "M", "n": "N", "j": "J", "w": "W"}
SOUNDS = {"k": "K", "q": "K", "g": "K", "p": "P", "b": "P", "t": "T", "ṭ": "T", "d": "D", "s": "S", "š": "S", "ṣ": "S", "z": "S",
          "r": "R", "l": "R", "m": "M", "n": "N", "y": "J", "w": "W"}
VOWELS = {"a": "a", "e": "i", "i": "i", "o": "u", "u": "u"}


def archive():
    """The ORACC archive its catalog entry records, checked against its sha256."""
    with open(".yidam/catalog/oracc-dcclt.md", encoding="utf-8") as f:
        digest = re.search(r"sha256: ([0-9a-f]{64})", f.read())[1]
    path = os.path.expanduser(f"~/.cache/yidam/vault/sha256/{digest[:2]}/{digest}")
    if not os.path.isfile(path):
        raise SystemExit("oracc-dcclt is not in the local cache; see its catalog entry")
    with open(path, "rb") as f:
        data = f.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit("oracc-dcclt: the cached bytes are not the ones the catalog records")
    return zipfile.ZipFile(io.BytesIO(data))


def of_sign(sign):
    """(class or "", vowel) of a sign with a known value, or None."""
    m = re.fullmatch(r"([A-Z]?)([AEIOU])\d?", sign)
    if not m or (m[1] and m[1].lower() not in SIGNS):
        return None
    return SIGNS.get(m[1].lower(), ""), VOWELS[m[2].lower()]


def of_name(word):
    """(consonants, first vowel) of a Linear A word."""
    parts = [of_sign(s) for s in word]
    return "".join(c for c, _ in parts), next((v for c, v in parts if c), None)


def forms(word, akkadian=True):
    """The (consonants, first vowel) a dictionary word may be written with, or none if it has an h."""
    w = unicodedata.normalize("NFC", re.sub("[\u0304\u0302]", "", unicodedata.normalize("NFD", word.lower())))
    w = re.sub("[ʾʿʔ'’]", "", w)
    if not re.fullmatch(f"[{''.join(SOUNDS)}aeiou]+", w):
        return set()
    stem = re.sub("[aeiou]+$", "", w) if akkadian else w
    stem = re.sub(r"([^aeiou])\1", r"\1", stem)
    stems = {stem}
    if stem.endswith("n"):
        stems.add(stem[:-1])
    if akkadian and stem.endswith("t"):
        stems.add(re.sub("[aeiou]?t$", "", stem))
    out = set()
    for s in stems:
        bones = "".join(SOUNDS[c] for c in s if c in SOUNDS)
        vowel = re.search(f"[{''.join(SOUNDS)}]([aeiou])", s)
        if bones:
            out.add((bones, VOWELS[vowel[1]] if vowel else None))
    return out


def index(words, akkadian=True):
    """consonants -> the words so written, and (consonants, first vowel) -> the same."""
    found = collections.defaultdict(set)
    for w in words:
        for bones, vowel in forms(w, akkadian):
            found[bones].add(w)
            found[bones, vowel].add(w)
    return found


def matches(name, found, grade):
    bones, vowel = of_name(name)
    return found.get(bones if grade == "consonants" else (bones, vowel), set())


def spread(length, stock):
    """(consonants, first vowel) -> the exact chance that a made-up word of this length is written so."""
    places = [collections.Counter(of_sign(w[0]) for w in stock)]
    places += [collections.Counter(of_sign(s) for w in stock for s in w[1:-1])] * (length - 2)
    places += [collections.Counter(of_sign(w[-1]) for w in stock)]
    sizes, chances = [sum(c.values()) for c in places], collections.Counter()
    for parts in itertools.product(*places):
        p = math.prod(c[part] / size for part, c, size in zip(parts, places, sizes))
        chances["".join(c for c, _ in parts), next((v for c, v in parts if c), None)] += p
    return chances


def share(chances, found, grade):
    """The chance that a made-up word matches a word in the index."""
    return sum(p for (bones, vowel), p in chances.items() if (bones if grade == "consonants" else (bones, vowel)) in found)


def at_least(k, odds):
    """The chance of k or more successes among independent tries with these odds."""
    dist = [1.0]
    for p in odds:
        dist = [(dist[i] if i < len(dist) else 0) * (1 - p) + (dist[i - 1] * p if i else 0) for i in range(len(dist) + 1)]
    return sum(dist[k:])


def main():
    zipped = archive()
    gloss = lambda lang: json.loads(zipped.read(f"dcclt/gloss-{lang}.json"))["entries"]
    is_vessel = lambda text: bool(VESSEL.search(text)) and not NOT_VESSELS.search(text)
    akk, sux = gloss("akk"), gloss("sux")
    strict = sorted({e["cf"] for e in akk if is_vessel(e["gw"])})
    wide = sorted(set(strict) | {e["cf"] for e in akk if any(is_vessel(s.get("mng", "")) for s in e["senses"])})
    pools = {"vessel_words": strict, "wide": wide, "with_theirs": sorted(set(strict) | {"saplu", "kappu"})}
    nouns = sorted({e["cf"] for e in akk if e["pos"] == "N"} - set(wide))
    sumerian = sorted({e["cf"] for e in sux if is_vessel(e["gw"])})
    stock = [w for w in linear_a() if all(map(of_sign, w))]
    lengths = [len(n) for n in NAMES]
    others = {n: [w for w in stock if len(w) == n and w not in NAMES] for n in set(lengths)}
    chances = {n: spread(n, stock) for n in others}
    report = {"linear_a_words": len(stock), "akkadian_nouns": len(nouns)}
    for label, pool in pools.items():
        found, section = index(pool), {"words": len(pool), "words_that_can_be_written": sum(bool(forms(w)) for w in pool)}
        for grade in ("consonants", "first_vowel"):
            hits = {wl.name(n): sorted(matches(n, found, grade)) for n in NAMES}
            k = sum(map(bool, hits.values()))
            made = {n: share(chances[n], found, grade) for n in others}
            real = {n: sum(bool(matches(w, found, grade)) for w in ws) / len(ws) for n, ws in others.items()}
            rnd, trials = random.Random(1), []
            for _ in range(2000):
                fake = index(rnd.sample(nouns, len(pool)))
                trials.append(sum(bool(matches(n, fake, grade)) for n in NAMES))
            section[grade] = {
                "names_matching": k,
                "matches": [f"{n}: {', '.join(h) or 'none'}" for n, h in hits.items()],
                "odds_for_a_made_up_word": {f"signs_{n}": round(p, 3) for n, p in sorted(made.items())},
                "odds_for_another_real_word": {f"signs_{n}": round(p, 3) for n, p in sorted(real.items())},
                "made_up_words": {"expected": round(sum(made[n] for n in lengths), 2), "p": round(at_least(k, [made[n] for n in lengths]), 3)},
                "other_words": {"expected": round(sum(real[n] for n in lengths), 2), "p": round(at_least(k, [real[n] for n in lengths]), 3)},
                "other_akkadian": wl.summary(k, trials),
            }
        report[label] = section
    # What four matches are worth if the scribes' list holds only half of the vessel words there were.
    rnd, twice = random.Random(2), collections.defaultdict(list)
    for _ in range(500):
        found = index(strict + rnd.sample(nouns, len(strict)))
        odds = [share(chances[n], found, "consonants") for n in lengths]
        for k in (3, 4):
            twice[k].append(at_least(k, odds))
        twice["expected"].append(sum(odds))
    report["if_twice_as_many_vessel_words"] = {
        "words": 2 * len(strict), "expected": round(sum(twice["expected"]) / 500, 2),
        "p_three_or_more": round(sum(twice[3]) / 500, 3), "p_four_or_more": round(sum(twice[4]) / 500, 3)}
    found, section = index(sumerian, False), {"words": len(sumerian), "words_that_can_be_written": sum(bool(forms(w, False)) for w in sumerian)}
    for grade in ("consonants", "first_vowel"):
        hits = {wl.name(n): sorted(matches(n, found, grade)) for n in NAMES}
        section[grade] = {"names_matching": sum(map(bool, hits.values())),
                          "expected_of_made_up_words": round(sum(share(chances[n], found, grade) for n in lengths), 2), "matches": [f"{n}: {', '.join(h) or 'none'}" for n, h in hits.items()]}
    report["sumerian"] = section
    report["the_vessel_words"] = strict
    wl.write(".yidam/computed/vessel-names.yml", ["Written by .yidam/capabilities/vessel-names.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
