"""The words of Linear A lists that recur at Knossos in Linear B: are they people, places or neither?

More of the words listed on Linear A tablets recur at Knossos than chance allows. The words before a number are
mostly taken for names, and nothing here has shown it. The Knossos tablets can be read, so they can say what kind
of word it is that recurs. The kind is told by where a word stands there and by nothing else:
  places      the 21 names Bennet gives, and any word that stands first after the slash on two or more lines
              of the sheep tablets, series D, whose lines run "man / place, sheep"
  people      a word that stands last before that slash; the first word of an item that ends in MAN 1; and the first
              word of a tablet of Sc or Vc, which have one man each. A word that is also a place is a place
  vocabulary  any other word that is found at another site as well. Greek words are, and most names are not
  unplaced    all the rest. Many will be names that no tablet shows to be so
The rules, fixed before the matches were sorted, with the sizes of the groups known and the layout tried on Bennet's
names: they are 6 of 313 words before the slash and 140 of 395 after it. The matches had been listed before without
their kinds, so this is not blind: the lines of the words spelled exactly alike were read when Linear B was first
brought in, and the node on -RE and -RU says that four words in -RU have partners in lists of men or of sheep.
Words are whole, of three signs or more, and spelled by the rule of syllables.py, which takes o for u, e for i
and d for t. The entries are those of personal-names.py.
  matches     for each kind, how many entries are spelled as a word of that kind; chance deals the signs of the
              entries out again by their place
  kinds       the main test. Of the entries that match, the share that are people, beside the share among the matches
              chance makes, and beside the share among Knossos words of the same lengths. The words are shown to be
              people if both are passed at p < 0.05. Places are asked in the same way
  power       how often the main test would pass if every match beyond chance were a person, or half of them
  last_vowel  the same with the last vowel left out, since -RU in Linear A often answers to -ro in Linear B
  exact       the same with every sign as it is written
  others      whole Linear A words that stand before no number, against the same kinds. If the lists are lists
              of people, these should have fewer people among their matches
Five checks came after the first run, which had passed the main test, to see whether they would undo it:
  only_people      a match counts as people only if every Knossos word so spelled is one. The first run had let a
                   person go before a word of unknown kind, for the entries and for chance alike
  no_ro_or_jo      the entries whose last sign is RO, RU, JO or JU are left out, since many men's names at
                   Knossos end in -ro or -jo
  fullest_tablet_out  the entries that stand only on the tablet with the most matches to people are left out
  not_seen_before  the eight matches whose lines at Knossos had been read earlier are left out, for the reason above
  listed_or_not    the chance that so many of the matches with people fall among the entries and not among the other
                   words, if being listed had nothing to do with it (Fisher's exact test), and the same for places
Run with `yidam run knossos-words`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import functools
import importlib
import json
import math
import random
import re
import sys
import unicodedata

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
import anatolian
from anatolian import known
from printed_words import linear_a

value = functools.lru_cache(None)(anatolian.value)  # it is asked for the same few signs millions of times
SHUFFLES, KINDS = 5000, ("places", "people", "vocabulary", "unplaced")
BENNET = {tuple(n.split("-")) for n in (
    "a-mi-ni-so a-pa-ta-wa da-da-re-jo di-ka-ta e-ko-so ka-ta-ra-i ko-no-so ku-do-ni-ja o-du-ru-wo pa-i-to "
    "pu-na-so ra-su-to ru-ki-to se-to-i-ja si-ra-ro su-ki-ri-ta su-ri-mo ti-ri-to tu-ri-so u-ta-no wi-na-to").split()}

SEEN = {"PA-I-TO", "DA-I-PI-TA", "KI-DA-RO", "PA-RA-NE", "A-TI-RU", "DI-DE-RU", "KA-SA-RU", "QA-QA-RU"}


def word(token):
    """The signs of a whole word, or None for anything else."""
    w = tuple(token.strip(".:").split("-"))
    return w if len(w) > 1 and all(s in wl.VALUES for s in w) else None


def positions():
    """Where words stand on the Knossos tablets: {"before", "after", "man", "first"} -> word -> lines."""
    found = {k: collections.Counter() for k in ("before", "after", "man", "first")}
    for doc in json.loads(wl.source("damos-linear-b-corpus"))["documents"]:
        if doc["site"] != "Knossos":
            continue
        text = unicodedata.normalize("NFD", doc["content"]).replace(wl.DOT, "").replace("\xa0", " ")
        lines = [re.sub(r"^\.\w+\s", "", l) for l in re.sub("[⌞⌟⌜⌝'\"?±~⟦⟧]", "", text).split("\n")]
        for line in lines:
            if doc["series"] == "D" and "/" in line:
                before, after = (re.split(r"[\s,]+", part.strip(" ,")) for part in line.split("/")[:2])
                found["before"][word(before[-1])] += 1
                found["after"][word(after[0])] += 1
            for item in re.findall(r"([^0-9]*?)VIR\s+1(?![\d\[])", line):
                tokens = [t for t in re.split(r"[\s,/]+", item) if t]
                if tokens:
                    found["man"][word(tokens[0])] += 1
        if (doc["series"], doc["subseries"]) in {("S", "c"), ("V", "c")}:
            tokens = [t for t in re.split(r"[\s,/:]+", " ".join(lines)) if t]
            if tokens:
                found["first"][word(tokens[0])] += 1
    for c in found.values():
        c.pop(None, None)
    return found


def kinds_of(stock, found):
    """word -> kind for every Knossos word of three signs or more."""
    places = BENNET | {w for w, n in found["after"].items() if n > 1}
    people = set(found["before"]) | set(found["man"]) | set(found["first"])
    return {w: "places" if w in places else "people" if w in people else "vocabulary" if len(x["sites"]) > 1 else "unplaced"
            for w, x in stock.items() if "Knossos" in x["sites"] and len(w) > 2}


def tail(count, trials):
    return round((sum(t >= count for t in trials) + 1) / (len(trials) + 1), 4)


def sort_matches(ours, knossos, spell, rnd, order=KINDS):
    """The matches by kind, against chance; `spell` turns a word into what has to agree."""
    by = {}
    for w, kind in knossos.items():
        row = spell(w)
        if row not in by or order.index(kind) < order.index(by[row][0]):
            by[row] = (kind, w)
    own = {w: spell(w) for w in ours}
    hits = {w: by[r] for w, r in own.items() if r in by}
    met = {spell(w): by[spell(w)][0] for w in hits}
    n, seen = len(met), collections.Counter(met.values())
    trials, luck, deal = [], collections.Counter(), wl.dealer(ours)
    for _ in range(SHUFFLES):
        got = collections.Counter(by[r][0] for r in {spell(w) for w in wl.dealt_words(deal(rnd))} if r in by)
        trials.append(got)
        luck.update(got)
    size = collections.Counter(k for k, _ in by.values())
    report = {"entries": len(ours), "matches": {"all": wl.summary(n, [sum(t.values()) for t in trials]),
                                              **{k: {"knossos_words": size[k], **wl.summary(seen[k], [t[k] for t in trials])} for k in KINDS}}}
    pools = collections.defaultdict(list)
    for row, (kind, _) in by.items():
        pools[min(len(row), 5)].append(kind)
    chance_mean = sum(luck.values()) / SHUFFLES
    section = {}
    for kind in ("people", "places"):
        q = luck[kind] / sum(luck.values())
        by_luck = [sum(rnd.random() < q for _ in range(n)) for _ in range(20000)]
        by_length = [sum(rnd.choice(pools[min(len(r), 5)]) == kind for r in met) for _ in range(20000)]
        ps = tail(seen[kind], by_luck), tail(seen[kind], by_length)
        section[kind] = {"matches": n, "of_the_kind": seen[kind], "share": round(seen[kind] / n, 3) if n else None, "share_among_chance_matches": round(q, 3), "p_chance_matches": ps[0],
                         "share_among_words_of_the_lengths": round(sum(by_length) / 20000 / n, 3) if n else None, "p_words_of_the_lengths": ps[1], "shown": max(ps) < 0.05}
        if kind == "people":
            needed = next((k for k in range(n + 1) if max(tail(k, by_luck), tail(k, by_length)) < 0.05), None)
            real = max(0, n - round(chance_mean))
            power = {"people_needed_to_pass": needed, "matches_beyond_chance": real}
            for label, share in (("all_of_them_people", 1), ("half_of_them_people", 0.5), ("three_in_four_people", 0.75)):
                runs = [sum(rnd.random() < share for _ in range(real)) + sum(rnd.random() < q for _ in range(n - real)) for _ in range(5000)]
                power[label] = round(sum(r >= needed for r in runs) / 5000, 3) if needed is not None else 0.0
    report["kinds"], report["power"] = section, power
    report["the_matches"] = [f"{'-'.join(w)}: {'-'.join(b).lower()}, {k}" for w, (k, b) in sorted(hits.items(), key=lambda x: (KINDS.index(x[1][0]), x[0]))]
    return report


def fisher(a, n, b, m):
    """The chance of `a` or more of the a + b hits among the first n of n + m words."""
    return round(sum(math.comb(n, k) * math.comb(m, a + b - k) for k in range(a, min(n, a + b) + 1)) / math.comb(n + m, a + b), 5)


def main():
    stock = {w: x for w, x in wl.linear_b().items()}
    found = positions()
    knossos = {tuple(s.upper() for s in w): k for w, k in kinds_of(stock, found).items()}
    tablets = importlib.import_module("name-slot").tablet_words()
    fit = lambda w: len(w) > 2 and w != ("PO", "TO", "KU", "RO") and all(known(value(s)) for s in w)
    entries = sorted(w for w, x in tablets.items() if x["entry"] and fit(w))
    others = sorted(w for w in linear_a() if fit(w) and w not in set(entries))
    loose = lambda w: tuple(value(s) for s in w)
    tablets_of = lambda w: tablets[w]["on"]
    last = lambda w: (*loose(w)[:-1], loose(w)[-1][:-1])
    report = {"layout": {k: {"different_words": len(c), "lines": sum(c.values()), "lines_with_a_name_of_bennet": sum(n for w, n in c.items() if w in BENNET)} for k, c in found.items()},
              "knossos_words": {k: sum(v == k for v in knossos.values()) for k in KINDS}}
    for i, (label, ours, spell) in enumerate((("main", entries, loose), ("last_vowel", entries, last), ("exact", entries, tuple), ("others", others, loose), ("others_last_vowel", others, last))):
        report[label] = sort_matches(ours, knossos, spell, random.Random(i))
    kind = {}
    for w, k in knossos.items():
        kind.setdefault(loose(w), set()).add(k)
    people = [w for w in entries if "people" in kind.get(loose(w), ())]
    count = collections.Counter(on for w in people for on in {re.sub("[a-z]$", "", o) for o in tablets_of(w)})
    fullest = min(count, key=lambda o: (-count[o], o))
    checks = {"only_people": sort_matches(entries, knossos, loose, random.Random(5), ("places", "unplaced", "vocabulary", "people")),
              "no_ro_or_jo": sort_matches([w for w in entries if w[-1] not in ("RO", "RU", "JO", "JU")], knossos, loose, random.Random(6)),
              "not_seen_before": sort_matches([w for w in entries if "-".join(w) not in SEEN], knossos, loose, random.Random(8)),
              "fullest_tablet_out": sort_matches([w for w in entries if {re.sub("[a-z]$", "", o) for o in tablets_of(w)} != {fullest}], knossos, loose, random.Random(7))}
    report["checks"] = {n: {"entries": c["entries"], "matches": c["matches"]["all"]["observed"], "people": c["matches"]["people"]["observed"], "people_by_chance": c["matches"]["people"]["chance_mean"],
                            "share_among_chance_matches": c["kinds"]["people"]["share_among_chance_matches"], "p_chance_matches": c["kinds"]["people"]["p_chance_matches"],
                            "p_words_of_the_lengths": c["kinds"]["people"]["p_words_of_the_lengths"], "shown": c["kinds"]["people"]["shown"]} for n, c in checks.items()}
    report["checks"]["fullest_tablet"] = f"{fullest}, {count[fullest]} of the entries matching people"
    seen = lambda label, k: report[label]["matches"][k]["observed"]
    report["checks"]["listed_or_not"] = {"people_listed": seen("main", "people"), "of_entries": len(entries), "people_not_listed": seen("others", "people"), "of_others": len(others),
                                         "p_people": fisher(seen("main", "people"), len(entries), seen("others", "people"), len(others)),
                                         "p_places_not_listed": fisher(seen("others", "places"), len(others), seen("main", "places"), len(entries))}
    report["where_they_stand"] = [f"{'-'.join(w)}: {', '.join(sorted(tablets_of(w)))}" for w in people]
    wl.write(".yidam/computed/knossos-words.yml", ["Written by .yidam/capabilities/knossos-words.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
