"""What the chance tests share: the sources, the Linear B words and the way a report is written.

The Linear A words are in printed_words.py, by the same rules.

Every source is found through its catalog entry: the entry records the sha256 of the bytes that
were read, and those bytes are taken from the local yidam cache and checked against it. If one is
missing, `yidam catalog fetch <entry>` brings it back.

A word is a tuple of sign values in lower case, such as ("pa", "i", "to"). The rules:
  - only whole words, with no break in the clay at either end or inside;
  - only signs whose Linear B value is agreed (VALUES below), in both scripts;
  - each different word counts once, however often it is written;
  - a word is free of doubt if at least one whole occurrence has no sign marked doubtful.

The chance tests shuffle and deal some hundred thousand times. shuffle, sample and front give what
the random module gives, number for number, and only take less time over it.
"""
import collections
import functools
import hashlib
import html
import itertools
import json
import math
import operator
import os
import re
import unicodedata

CONSONANTS = "d j k m n p q r s t w z".split()
VALUES = (
    set("aeiou")
    | {c + v for c in CONSONANTS for v in "aeiou"}
    | {"a2", "a3", "au", "dwe", "dwo", "nwa", "pte", "pu2", "ra2", "ra3", "ro2", "ta2", "twe", "two"}
) - {"ji", "wu"}
SUBSCRIPTS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
DOT = "\u0323"  # the dot under a doubtful sign in DAMOS


def source(entry):
    """The bytes a catalog entry records, checked against its sha256."""
    with open(f".yidam/catalog/{entry}.md", encoding="utf-8") as f:
        digest = re.search(r"sha256: ([0-9a-f]{64})", f.read())[1]
    path = os.path.expanduser(f"~/.cache/yidam/vault/sha256/{digest[:2]}/{digest}")
    if not os.path.isfile(path):
        raise SystemExit(f"{entry} is not in the local cache; run `yidam catalog fetch {entry}` first")
    with open(path, "rb") as f:
        data = f.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit(f"{entry}: the cached bytes are not the ones the catalog records")
    return data.decode("utf-8", "replace")


def linear_b():
    """word -> {"count", "sites", "undoubted"} from the DAMOS texts."""
    words = {}
    for doc in json.loads(source("damos-linear-b-corpus"))["documents"]:
        text = unicodedata.normalize("NFD", doc["content"])
        text = re.sub("[⌞⌟⌜⌝'\"?±~]", "", text).replace("\xa0", " ")
        for token in re.split(r"[\s,/;|•↓→]+", text):
            plain = token.replace(DOT, "").strip(".:")
            signs = tuple(plain.split("-"))
            # A bracket, an empty end or an unagreed sign all fail this test.
            if len(signs) < 2 or not all(s in VALUES for s in signs):
                continue
            w = words.setdefault(signs, {"count": 0, "sites": set(), "undoubted": False})
            w["count"] += 1
            w["sites"].add(doc["site"])
            w["undoubted"] |= DOT not in token
    return words


def _younger_texts():
    """Younger's two text pages as (table cells, running prose), underlines kept as {u}…{/u}."""
    def plain(t):
        t = re.sub(r"<(/?)u\b[^>]*>", r"{\1u}", t, flags=re.I)
        return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", t)))

    cells, prose = [], []
    for entry in ("younger-ht-texts", "younger-other-texts"):
        page = source(entry).replace("&nbsp;", " ")
        cell = r"<TD\b[^>]*>(.*?)(?=<TD\b|</TR|<TR\b|</TABLE)"
        cells += [plain(m[1]) for m in re.finditer(cell, page, re.S | re.I)]
        prose.append(plain(re.sub(r"<TABLE.*?</TABLE>", " ", page, flags=re.S | re.I)))
    return cells, prose


def _occurrences(texts):
    """word -> [(broken, doubtful)], one pair for each time Younger prints it."""
    found = collections.defaultdict(list)
    for text in texts:
        for token in re.split(r"[\s,;•()]+", text):
            if "-" not in token:
                continue
            doubtful = "{u}" in token or "{/u}" in token
            bare = re.sub(r"\{/?u\}", "", token)
            broken = bool(re.search(r"[\[\]?]", bare))
            bare = re.sub(r"[\[\]?.:=]", "", bare)
            if re.fullmatch(r"[A-Z]{1,3}\d?(?:-[A-Z]{1,3}\d?)+", bare):
                found[tuple(bare.lower().split("-"))].append((broken, doubtful))
    return found


_TOP = {k: bytes(b >> (8 - k) for b in range(256)) for k in range(1, 9)}  # a byte -> its top k bits


def _swaps(x, rnd, stop):
    """Shuffle x from its last place down to place `stop`, as random.Random does it.

    A random number of k bits is the top k bits of one 32-bit word. As many words are taken at once
    as are needed at the least, so none is taken that would not have been.
    """
    bits, i = rnd.getrandbits, len(x) - 1
    while i >= stop:
        k = (i + 1).bit_length()
        low = max(stop, (1 << (k - 1)) - 1)  # the last place whose number has k bits
        while i - low > 6:
            n = i - low + 1
            words = bits(32 * n).to_bytes(4 * n, "little")
            if k <= 8:
                for j in words[3::4].translate(_TOP[k]):
                    if j <= i:
                        x[i], x[j] = x[j], x[i]
                        i -= 1
            else:
                shift = 32 - k
                for j in memoryview(words).cast("I"):
                    j >>= shift
                    if j <= i:
                        x[i], x[j] = x[j], x[i]
                        i -= 1
        while i >= low:
            j = bits(k)
            while j > i:
                j = bits(k)
            x[i], x[j] = x[j], x[i]
            i -= 1


def shuffle(x, rnd):
    """rnd.shuffle(x), with the same outcome and rnd left in the same state, in less time."""
    _swaps(x, rnd, 1)


def sample(population, k, rnd):
    """rnd.sample(population, k), in the same way."""
    n = len(population)
    if n > 21 + (4 ** math.ceil(math.log(k * 3, 4)) if k > 5 else 0) or not 0 <= k <= n:
        return rnd.sample(population, k)
    pool = list(population)
    _swaps(pool, rnd, n - k)
    return pool[:n - k - 1 if k < n else None:-1]


def front(population, m, rnd):
    """The first m of rnd.sample(population, len(population)), with rnd left as that leaves it."""
    n, pool = len(population), list(population)
    m = min(m, n)
    _swaps(pool, rnd, n - m)
    bits, i = rnd.getrandbits, n - m - 1
    while i >= 0:  # the rest is only counted off
        k = (i + 1).bit_length()
        low = (1 << (k - 1)) - 1
        while i - low > 6:
            n = i - low + 1
            for j in memoryview(bits(32 * n).to_bytes(4 * n, "little")).cast("I"):
                if j >> (32 - k) <= i:
                    i -= 1
        while i >= low:
            if bits(k) <= i:
                i -= 1
    return pool[:-m - 1:-1]



def dealer(words, onward=False):
    """deal(rnd) -> the signs of the words dealt out again, first signs among first places, middle among middle, last among last.

    A deal comes as columns: for each length of word, one row of signs for every place in the word.
    Each deal starts from the words as they stand, or with `onward` from the deal before it.
    """
    firsts, middles, lasts = [w[0] for w in words], [s for w in words for s in w[1:-1]], [w[-1] for w in words]
    at, places = 0, collections.defaultdict(lambda: ([], []))
    for i, w in enumerate(words):
        places[len(w)][0].append(i)
        places[len(w)][1].append(at)
        at += len(w) - 2
    pick = lambda ix: operator.itemgetter(*ix) if len(ix) > 1 else lambda signs: (signs[ix[0]],)
    plan = [(pick(which), [pick([a + j for a in starts]) for j in range(n - 2)]) for n, (which, starts) in places.items()]

    def deal(rnd):
        a, b, c = (firsts, middles, lasts) if onward else (firsts[:], middles[:], lasts[:])
        for part in (a, b, c):
            shuffle(part, rnd)
        return [[end(a), *(m(b) for m in inner), end(c)] for end, inner in plan]
    return deal


def dealt_words(columns):
    """The different words of a deal."""
    return set(itertools.chain.from_iterable(zip(*signs) for signs in columns))


def dealt_pairs(columns):
    """The different pairs of signs that stand side by side in a deal."""
    return set(itertools.chain.from_iterable(zip(a, b) for signs in columns for a, b in zip(signs, signs[1:])))


@functools.lru_cache(maxsize=None)
def consonant(sign):
    return "".join(c for c in sign if c not in "aeiou") or "vowel"


def name(word):
    return "-".join(word)


def summary(observed, trials):
    """How a count compares with the same count over the shuffles."""
    n = len(trials)
    return {
        "observed": observed,
        "chance_mean": round(sum(trials) / n, 2),
        "chance_most": max(trials),
        "p": round((sum(t >= observed for t in trials) + 1) / (n + 1), 4),
        "shuffles": n,
    }


def write(path, header, report):
    """Write a report as YAML. JSON scalars and flow lists are YAML, so no library is needed."""
    def emit(value, depth):
        pad = "  " * depth
        for key, v in value.items():
            if isinstance(v, dict) and all(not isinstance(x, (dict, list)) for x in v.values()):
                yield f"{pad}{key}: {{{', '.join(f'{k}: {json.dumps(x)}' for k, x in v.items())}}}"
            elif isinstance(v, dict):
                yield f"{pad}{key}:"
                yield from emit(v, depth + 1)
            elif isinstance(v, list):
                yield f"{pad}{key}:" + ("" if v else " []")
                yield from (f"{pad}  - {json.dumps(x, ensure_ascii=False)}" for x in v)
            else:
                yield f"{pad}{key}: {json.dumps(v, ensure_ascii=False)}"

    # `yidam run` collects what is under $YIDAM_OUT; run by hand, the report lands in place.
    path = os.path.join(os.environ.get("YIDAM_OUT", "."), path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(f"# {line}\n" for line in header) + "\n".join(emit(report, 0)) + "\n")
