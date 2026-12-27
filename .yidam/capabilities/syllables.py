"""Words of other languages, spelled the way Linear A would have to spell them.

A word becomes a row of open syllables, each a (consonant class, vowel) pair, by one rule for every
language, so that no language is favoured:
  - d and t are one sound, so are k, g and q, p and b, r and l, and s, š, ṣ and z; e is i and o is u.
    Finkelberg needs the first two, and cuneiform does not keep most of them apart;
  - ḫ is K, as Woudhuizen says Anatolian h is written in the Cretan scripts. Lycian x is K, and
    Lycian h, which comes from s, is S. Both choices favour the Anatolian proposals;
  - double letters count once;
  - as in Linear B, a consonant with no vowel after it is left out if it is l, m, n, r, s, w or y or
    ends the word. A k, p or t before another consonant takes the vowel of the next syllable.
"""
import functools
import hashlib
import os
import re
import unicodedata
import zipfile
from multiprocessing import Pool

import word_lists as wl

CLASSES = {"k": "K", "g": "K", "q": "K", "ḫ": "K", "x": "K", "p": "P", "b": "P", "t": "T", "ṭ": "T", "d": "T", "s": "S", "š": "S", "ṣ": "S",
           "z": "S", "h": "S", "r": "R", "l": "R", "m": "M", "n": "N", "y": "J", "w": "W"}
VOWELS = {"a": "a", "e": "i", "i": "i", "o": "u", "u": "u"}
LANGUAGES = {"Luw": "luwian", "Pal": "palaic", "Hit": "hittite", "Hur": "hurrian", "Hat": "hattic", "Hattian": "hattic", "Akk": "akkadian"}
LYCIAN = str.maketrans({"A": "a", "E": "e", "N": "n", "M": "m", "B": "b", "K": "k", "Θ": "t"})
KINDS = {"m": "persons", "M": "persons", "f": "persons", "F": "persons", "URU": "towns", "D": "gods"}
PARTS = 6


def spell(word, drop=""):
    """The syllables of a word in plain letters, those in `drop` left out."""
    row = []
    for c in word:
        s = VOWELS.get(c) or CLASSES[c] if c not in drop else None
        if s and (not row or row[-1] != s):
            row.append(s)
    out = []
    for i, s in enumerate(row):
        if s.islower():
            out.append((row[i - 1] if i and row[i - 1].isupper() else "", s))
        elif s in "KPT" and i + 1 < len(row) and row[i + 1].isupper():
            after = next((v for v in row[i + 1:] if v.islower()), None)
            if after:
                out.append((s, after))
    return tuple(out)


def _path(entry):
    with open(f".yidam/catalog/{entry}.md", encoding="utf-8") as f:
        digest = re.search(r"sha256: ([0-9a-f]{64})", f.read())[1]
    path = os.path.expanduser(f"~/.cache/yidam/vault/sha256/{digest[:2]}/{digest}")
    if not os.path.isfile(path):
        raise SystemExit(f"{entry} is not in the local cache; run `yidam catalog fetch {entry}` first")
    return path, digest


@functools.lru_cache(maxsize=None)
def _word(body):
    """(word, sign of class before it, whether the text is lost after it) for one written word.

    The word is None where any of it is lost or it is not in syllables only. The last is None where
    the word does not say.
    """
    lost = None
    for d in re.findall(r"<del_(in|fin)/>", body):
        lost = d == "in"
    if "<del_" in body or "<gap" in body or re.search(r"<[sa]Gr", body):
        return None, None, lost
    before = re.match(r"(?:<[a-z_]+/>)*<d>([^<]*)</d>", body)
    body = re.sub(r"<note.*?(/>|</note>)|<[^>]+>", "", re.sub(r"<d>.*?</d>", "", body), flags=re.S).replace("𒀹", "").strip().lower()
    w = unicodedata.normalize("NFC", re.sub("[\u0300\u0301]", "", unicodedata.normalize("NFD", body)))
    w = re.sub("[₀-₉ₓ]", "", w)
    if not re.fullmatch(r"[abdegiklmnpqrstuwzšḫṣṭ]+(-[abdegiklmnpqrstuwzšḫṣṭ]+)*", w):
        return None, None, lost
    return "".join(re.sub(r"^i(?=[aeu])", "y", s) for s in w.split("-")), before and before[1], lost


def _words(raw):
    """(language, word, sign of class before it) for each word of one TLHdig text in syllables only, with nothing
    restored or in doubt."""
    lost, line = False, None
    for m in re.finditer(r"<lb [^>]*>|<w\b[^>]*(?<!/)>.*?</w>|<del_in/>|<del_fin/>", raw, re.S):
        t = m[0]
        if t.startswith("<lb"):
            mark = re.search(r'\blg="([^"]*)"', t)
            line = LANGUAGES.get(mark[1]) if mark else None
            continue
        if t.startswith("<del"):
            lost = t == "<del_in/>"
            continue
        head, body = re.match(r"(<w\b[^>]*>)(.*)</w>$", t, re.S).groups()
        word, before, after = _word(body)
        broken, lost = lost, lost if after is None else after
        mark = re.search(r'\blg="([^"]*)"', head)
        language = LANGUAGES.get(mark[1]) if mark and mark[1] else line
        if word is not None and language and not broken:
            yield language, word, before


def _part(k):
    found = set()
    with zipfile.ZipFile(_path("tlhdig")[0]) as z:
        for name in sorted(n for n in z.namelist() if n.endswith(".xml"))[k::PARTS]:
            found.update(_words(z.read(name).decode("utf-8", "replace")))
    return found


def tlhdig():
    """What the texts hold, in PARTS lots of files: a list of sets of (language, word, sign of class)."""
    path, digest = _path("tlhdig")
    with open(path, "rb") as f:
        if hashlib.sha256(f.read()).hexdigest() != digest:
            raise SystemExit("tlhdig: the cached bytes are not the ones the catalog records")
    with Pool(PARTS) as pool:
        return pool.map(_part, range(PARTS))


def languages():
    """language -> its different words in plain letters, sorted."""
    found = {(language, w) for lot in tlhdig() for language, w, _ in lot}
    for row in wl.source("descot21-lycian-concordance").splitlines():
        w = row.split("|")[0].translate(LYCIAN).replace("-", "") if not row.startswith("-") else ""
        if re.fullmatch("[abdeghiklmnopqrstuwxyz]+", w):
            found.add(("lycian", w))
    return {name: sorted(w for l, w in found if l == name) for name in ["luwian", "lycian", "palaic", "hittite", "hurrian", "hattic", "akkadian"]}
