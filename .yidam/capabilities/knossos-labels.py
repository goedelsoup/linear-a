"""The words of Linear A lists that recur at Knossos: do scholars of Linear B take them for names of people?

knossos-words.py told the kind of a Knossos word by where it stands on a tablet. This asks the same of the same words by another
judge, the notes of a Linear B lexicon, which mostly give the glossary of Chadwick and Ventris 1973.
  people    the first label in the note is "anthroponym". A question mark after it is allowed
  places    the first label is "toponym", and the 21 names Bennet gives
  other     any other note: Greek words, gods, titles, people called after a place, and words of unknown meaning
A label run together with the word before it belongs to another word the note mentions, and is passed over. The note of Chadwick and
Ventris is used where there is one, and the whole note where there is not. A Knossos word that the lexicon does not have is left out,
since nobody here says what it is. Everything else is as in knossos-words.py: the entries, the spelling, the shuffles, the two
comparisons and the mark, p < 0.05 for both.
The rules were fixed before a label of any word that matches Linear A was seen, but they are not blind. The 16 matches were known,
and eleven are people by their place. Of the 300 such people of Knossos that the lexicon has, 297 have "anthroponym" in the note.
So the eleven will be people again, almost surely, and what is asked is in truth asked of the other five, of which PA-I-TO is a
place. It was also known that about six in ten of the labelled words are names, so that chance matches are often names too.
Chadwick and Ventris went by the place on the tablet as well, so this is a second opinion and no independent proof.
  main           the entries against the Knossos words that have a label
  every_site     the same against labelled words from any site, which brings in words never asked about here
  last_vowel     as main, with the last vowel left out
  only_people    as main, but a match is a person only if every Knossos word so spelled is one
  no_doubt       as main, but a label with a question mark, or with "or" after it, counts as other
  not_by_place   as main, without the Knossos words that knossos-words.py calls people. These are the matches it could not place
  others         whole Linear A words that stand before no number, against the same words as main
  listed_or_not  the chance that so many of the matches with people fall among the entries, if being listed made no difference
  agreement      how the two judges sort the same Knossos words
Only `main` can pass or fail. As the 38th question of this corpus it would have to reach about 1 in 750 to stand by itself.
Run with `yidam run knossos-labels`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import csv
import importlib
import io
import random
import re
import sys

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from printed_words import linear_a

kw = importlib.import_module("knossos-words")
KINDS = ("places", "people", "other")
kw.KINDS = KINDS  # sort_matches reports by these
LABEL = re.compile(r"(?<!\w)(anthroponym|toponym)(?!\w)(\s*\?|\s+or\b)?")


def labels():
    """word -> (kind, certain) for each word of agreed signs in the lexicon."""
    notes = collections.defaultdict(list)
    for _, spelled, note in list(csv.reader(io.StringIO(wl.source("linear-b-lexicon-kinezika"))))[1:]:
        w = tuple(spelled.strip().split("-"))
        if all(s in wl.VALUES for s in w):
            notes[w].append(note)
    found = {}
    for w, texts in notes.items():
        text = " ".join(texts)
        parts = re.findall(r"Chadwick & Vent\w+ 1973:(.*?)(?=Chadwick John|[A-Z][\w&. ]{2,40} \d{4}[a-z]?:|$)", text)
        m = LABEL.search(" ; ".join(parts) if parts else text)
        found[w] = ("other", True) if not m else ("people" if m[1] == "anthroponym" else "places", not m[2])
    return found


def main():
    stock, marked = wl.linear_b(), labels()
    kind = {w: ("places", True) if w in kw.BENNET else marked[w] for w in stock if len(w) > 2 and w in marked}
    up = lambda d: {tuple(s.upper() for s in w): k for w, k in d.items()}
    at = {w for w, x in stock.items() if "Knossos" in x["sites"]}
    knossos = up({w: k for w, (k, _) in kind.items() if w in at})
    by_place = kw.kinds_of(stock, kw.positions())
    tablets = importlib.import_module("name-slot").tablet_words()
    fit = lambda w: len(w) > 2 and w != ("PO", "TO", "KU", "RO") and all(kw.known(kw.value(s)) for s in w)
    entries = sorted(w for w, x in tablets.items() if x["entry"] and fit(w))
    others = sorted(w for w in linear_a() if fit(w) and w not in set(entries))
    loose = lambda w: tuple(kw.value(s) for s in w)
    last = lambda w: (*loose(w)[:-1], loose(w)[-1][:-1])
    tests = (("main", entries, knossos, loose, KINDS), ("every_site", entries, up({w: k for w, (k, _) in kind.items()}), loose, KINDS),
             ("last_vowel", entries, knossos, last, KINDS), ("only_people", entries, knossos, loose, ("places", "other", "people")),
             ("no_doubt", entries, up({w: k if sure or k != "people" else "other" for w, (k, sure) in kind.items() if w in at}), loose, KINDS),
             ("not_by_place", entries, up({w: k for w, (k, _) in kind.items() if w in at and by_place[w] != "people"}), loose, KINDS),
             ("others", others, knossos, loose, KINDS))
    seen = collections.Counter((by_place[w], kind[w][0] if w in kind else "not in the lexicon") for w in at if len(w) > 2)
    report = {"lexicon_words": len(marked), "knossos_words": {"all": sum(len(w) > 2 for w in at), "in_the_lexicon": len(knossos), **{k: sum(v == k for v in knossos.values()) for k in KINDS}},
              "agreement": {f"{p} by place": {k: seen[p, k] for k in (*KINDS, "not in the lexicon")} for p in ("people", "places", "vocabulary", "unplaced")}}
    for i, (label, ours, words, spell, order) in enumerate(tests):
        report[label] = kw.sort_matches(ours, words, spell, random.Random(100 + i), order)
    a, b = (report[x]["matches"]["people"]["observed"] for x in ("main", "others"))
    report["listed_or_not"] = {"people_listed": a, "of_entries": len(entries), "people_not_listed": b, "of_others": len(others), "p_people": kw.fisher(a, len(entries), b, len(others))}
    by = collections.defaultdict(set)
    for w in at:
        if len(w) > 2:
            by[loose(tuple(s.upper() for s in w))].add(w)
    report["matches_not_in_the_lexicon"] = [f"{'-'.join(w)}: {', '.join(sorted('-'.join(b) for b in by[loose(w)]))}" for w in entries if by[loose(w)] and not any(b in kind for b in by[loose(w)])]
    wl.write(".yidam/computed/knossos-labels.yml", ["Written by .yidam/capabilities/knossos-labels.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
