"""What the tests against Akkadian share: the ORACC glossaries and the rules for matching consonants.

The rules follow the proposals. A Linear A word matches a dictionary word if its consonants are the
same, in order, none left over. Vowels are ignored, k and q (and g) are one sound, r and l are one,
p and b are one and all the s-like sounds are one. A final -n may be missing, and so may the -t of a
feminine word. Linear A cannot write h, so words with h never match.
"""
import collections
import functools
import hashlib
import io
import itertools
import json
import math
import os
import re
import unicodedata
import zipfile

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


def glossary(zipped, language):
    return json.loads(zipped.read(f"dcclt/gloss-{language}.json"))["entries"]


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


@functools.lru_cache(maxsize=None)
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
