"""Whole Linear A words in every sign, agreed value or not, as Younger's two text pages print them."""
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
