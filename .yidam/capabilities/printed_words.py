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


def linear_a():
    """Every whole word, from the word-split file as far as Younger's texts bear it out.

    A word the file finds on a text held here, whose transcription does not have it whole, is a
    piece of a word: SA-SA-RA-ME on PK Za 11 is A-SA-SA-RA-ME, carried over from one side to the
    next. It is then taken from another object only if Younger's tables print it whole.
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
    in_tables, anywhere, found = printed_whole(tables_only=True), printed_whole(), set()
    for record in json.loads(wl.source("pyaegean-linear-a-inscriptions")):
        if re.sub("[a-d]$", "", record["name"]) in held:
            pieces |= {signs(t) for t in record["words"]} - here
            continue
        whole = in_tables if record["support"] in TABLETS else anywhere
        found |= {signs(t) for t in record["words"]} & whole
    return sorted(w for w in (found - (pieces - in_tables)) | here if len(w) > 1)
