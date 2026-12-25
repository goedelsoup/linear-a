"""Whole Linear A words in every sign, agreed value or not, as Younger's two text pages print them."""
import glob
import json
import re

import word_lists as wl

SIGN = r"(?:[A-Z]{1,3}\d?|\*\d+)"
SAME = {"*56": "PA3", "*79": "ZU", "*29": "PU2", "*314": "PU3"}  # older and newer names for one sign


def signs(word):
    return tuple(SAME.get(s, s) for s in word.translate(wl.SUBSCRIPTS).split("-"))


def printed_whole(tables_only=False):
    """Every word Younger prints at least once with no break, doubtful signs allowed.

    His tables hold the tablets. The running text holds the other objects, and his notes too,
    which can name a broken word without its break.
    """
    cells, prose = wl._younger_texts()
    whole = set()
    for text in cells if tables_only else cells + prose:
        for token in re.split(r"[\s,;•()]+", re.sub(r"\{/?u\}", "", text)):
            if re.fullmatch(rf"{SIGN}(?:-{SIGN})+[.:=]?", token):
                whole.add(signs(token.rstrip(".:=")))
    return whole


TABLETS = {"Tablet", "Lames (short thin tablet)", "3-sided bar", "4-sided bar"}


def on_tablet(record):
    """The word-split file calls some sealings tablets, so the W in an object's name decides that.

    It calls all the tablets of Zakros stone vessels. Those are known by their numbers, ZA 1 and on;
    a real vessel from there has a Z and a small letter, as ZA Zb 3 has.
    """
    return (record["support"] in TABLETS or bool(re.match(r"ZA\d", record["name"]))) and not re.search(r"W[a-z]\d", record["name"])


def _entries():
    """object -> what Younger's running text says under its own heading, underlines dropped."""
    text = re.sub(r"\{/?u\}", "", " | ".join(wl._younger_texts()[1]))
    heads = list(re.finditer(r"\b([A-Z]{2,4}(?: ?\(\?\))? [WZ][a-z] \d+) ?\(", text))
    entries = {}
    for head, after in zip(heads, [m.start() for m in heads[1:]] + [len(text)]):
        name = head[1].replace(" ", "")
        entries[name] = entries.get(name, "") + text[head.start():after]
    return entries


def linear_a():
    """Every whole word, from the word-split file as far as Younger's texts bear it out.

    A word on a tablet must be whole in his tables. A word the file finds on a text held here, whose
    transcription does not have it whole, is a piece of a word: SA-SA-RA-ME on PK Za 11 is
    A-SA-SA-RA-ME, carried over from one side to the next. It is then taken from another object
    only if Younger prints it whole in his tables or under that object.
    """
    here, held, pieces = set(), set(), set()
    for path in glob.glob(".yidam/corpus/inscription/*-z?-*.yml"):
        with open(path, encoding="utf-8") as f:
            node = f.read()
        content = re.search(r'^  content: "(.*)"$', node, re.M)
        if content:
            held.add(re.search(r"^label: (.*)$", node, re.M)[1].replace(" ", ""))
            text = re.sub(r"-\s*/\s*-", "-", re.sub(r"\.? \[verified\]$", "", content[1])).replace("?", "")
            here |= {signs(w) for w in re.split(r"[\s•/;]+", text) if re.fullmatch(rf"{SIGN}(?:-{SIGN})+", w)}
    in_tables, anywhere, found, entries = printed_whole(tables_only=True), printed_whole(), {}, _entries()
    for record in json.loads(wl.source("pyaegean-linear-a-inscriptions")):
        name, words = re.sub("[a-d]$", "", record["name"]), {signs(t) for t in record["words"]}
        if name in held:
            pieces |= words - here
            continue
        for w in words & (in_tables if on_tablet(record) else anywhere):
            found.setdefault(w, set()).add(name)

    def under_its_object(w):
        whole = rf"(?<![A-Z0-9*\[\]-]){re.escape('-'.join(w))}(?![A-Z0-9\[\]?-])"
        return any(re.search(whole, entries.get(name, "")) for name in found[w])

    kept = {w for w in found if w not in pieces or w in in_tables or under_its_object(w)}
    return sorted(w for w in kept | here if len(w) > 1)


# Younger prints this one, on PH Wg 45, with no sign marked and says "the reading is very doubtful".
SAID_TO_BE_DOUBTFUL = {("e", "ta2", "qe")}


def linear_a_in_agreed_signs():
    """word -> {"undoubted"}: the words of linear_a whose signs all have an agreed Linear B value.

    Words of three or more signs that Younger's tables print whole and the word-split file misses
    are added. A word is free of doubt if a whole printing of it has no sign marked doubtful.
    """
    cells, prose = wl._younger_texts()
    in_cells, in_prose = wl._occurrences(cells), wl._occurrences(prose)
    whole = {w for w, seen in in_cells.items() if len(w) > 2 and not all(broken for broken, _ in seen)}
    words = {}
    for w in whole | {tuple(s.lower() for s in w) for w in linear_a()}:
        if all(s in wl.VALUES for s in w):
            doubts = [d for broken, d in in_cells.get(w) or in_prose.get(w) or [] if not broken]
            words[w] = {"undoubted": not all(doubts) and w not in SAID_TO_BE_DOUBTFUL}
    return words
