"""The two word lists the chance tests compare, built from sources this corpus has catalogued.

Every source is found through its catalog entry: the entry records the sha256 of the bytes that
were read, and those bytes are taken from the local yidam cache and checked against it. If one is
missing, `yidam catalog fetch <entry>` brings it back.

A word is a tuple of sign values in lower case, such as ("pa", "i", "to"). The rules:
  - only whole words, with no break in the clay at either end or inside;
  - only signs whose Linear B value is agreed (VALUES below), in both scripts;
  - each different word counts once, however often it is written;
  - a word is free of doubt if at least one whole occurrence has no sign marked doubtful.
"""
import collections
import hashlib
import html
import json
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


def candidates():
    """word -> the inscriptions that have it, from the word-split file, every sign allowed.

    The file marks neither breaks nor doubt, so nothing here is trusted until Younger prints it.
    """
    words = collections.defaultdict(set)
    for record in json.loads(source("pyaegean-linear-a-inscriptions")):
        for token in record["words"]:
            signs = tuple(token.translate(SUBSCRIPTS).lower().split("-"))
            if len(signs) > 1 and all(re.fullmatch(r"[a-z]{1,3}\d?|\*\d+[a-z]*", s) for s in signs):
                words[signs].add(record["name"])
    return words


def linear_a():
    """word -> {"undoubted", "inscriptions"}: the words Younger prints whole.

    Candidates come from the word-split file. Words of three or more signs that Younger's tables
    print whole and that file misses are added.
    """
    split = {w: names for w, names in candidates().items() if all(s in VALUES for s in w)}
    cells, prose = _younger_texts()
    in_cells, in_prose = _occurrences(cells), _occurrences(prose)
    words = {}
    for w in split:
        doubts = [d for broken, d in in_cells.get(w) or in_prose.get(w) or [] if not broken]
        if doubts:
            words[w] = {"undoubted": not all(doubts), "inscriptions": sorted(split[w])}
    for w, seen in in_cells.items():
        doubts = [d for broken, d in seen if not broken]
        if w not in split and len(w) > 2 and all(s in VALUES for s in w) and doubts:
            words[w] = {"undoubted": not all(doubts), "inscriptions": []}
    return words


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
