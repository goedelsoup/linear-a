"""Do the words that head Linear A lists differ from the words inside them, and does -TE or -TI mark "from"?

A list often opens with a word that has no number, and then come words with numbers. If the two are different kinds
of word, as a place or an action and the people under it would be, they may be built differently. Younger takes the
sign TE, which often stands alone after a heading, as "from", and with Valerio (2007) takes -TE or -TI at the end of
a word the same way. No sound value is used here: a sign is only told from other signs.
The rules, fixed and committed before the script was first run:
  words      of two signs or more, whole in Younger's tables. KU-RO, PO-TO-KU-RO and KI-RO are left out
  opening    what stands before the first number of a side of a tablet. If anything in it is broken off, it is not used
  heading    a word of an opening that has another word after it in the opening, or the sign TE by itself
  entry      a word directly before a number, anywhere on a side. A word that has only commodity signs between itself
             and the number could be either, so it counts as neither there
  groups     `headings` are the words that head a list at least once, `entries` the words found only as entries.
             Each word counts once
  first, last  whether the two groups differ in their first or their last signs: the chi-square of the two mixes,
             against the label `heading` dealt out again among words of the same length (2, 3, or 4 signs and more)
  length     the difference in mean number of signs, either way, against the label dealt out again
  recur      how many headings are entries on another tablet. Chance takes as many of all the headings and entries,
             each word once for each tablet, and asks the same of them. Either way counts
             These are four main tests, so each passes at p < 0.0125
  te_headings  whether more headings than entries end in TE or TI, against the label dealt out within lengths
  te_pairs   how many words are found both without and with TE or TI added at the end, among all whole Linear A words,
             against the last signs dealt out again among words of the same length
             These two are the claim about "from", one way only, so each passes at p < 0.025
  control    the same rules on the tablets of Linear B, where headings and entries are known to differ in kind. Samples
             of the same sizes are drawn from its headings and entries, and the tests of first and last signs and of
             length are run on each. A commodity sign may stand between a Linear B entry and its number, as it nearly
             always does there, and a text needs three numbers to be a list
  verdict    if a main test fails and its control passes in fewer than half the samples, there are too few words to tell
  te_power   how often te_headings would pass if 1 in 10, 1 in 5 or 1 in 3 of the headings had TE or TI put at the end
Four checks are fixed with the rules, each a repeat of the tests of the two groups:
  haghia_triada  only words of tablets from Haghia Triada
  first_sides    headings only from the first side of a tablet
  one_role       headings that are also entries somewhere are left out
  with_te        only headings with the sign TE after them
What was known before: that there are about 49 headings and 326 entries; the opening words of some 60 tablets, read
while the rules were made, among them QA-TI-DA-TE, MA-KA-RI-TE and two in RA-...-TI, so te_headings is not blind; that
I-JA and SI-RU occur with and without TE, and Younger's pairs with -TI, so te_pairs is not either. How the endings of
entries fall was known only in part, from name-endings.py, which found no more than the commonest.
Changed after the first run, which had 45 headings and 248 entries, and in which only `recur` passed (9 seen, 17.6 by
chance, p 0.0061). Two faults in the reading were found by looking at every opening. Neither is a change of rule:
  names      five signs go by other names in Younger's tables than in the word-split file, so that words such as
             *21F-TU-NE, RA-*164-TI and SA-RO, all of them headings, were taken for words he does not print
  commodity  a commodity sign tied to another sign by a hyphen, as GRA-PA3 is on HT 93, was taken for a word
Added after the first run, to try the one result that passed and to weigh the ones that did not. None can pass a test:
  recur_checks   `recur` again: at Haghia Triada alone; without lists that share three entries or more with a list
                 before them, since such a pair brings the same entries back; and without the most repeated entry
  recur_control  `recur` on Linear B, whole and in samples with as many headings
  control_whole  the tests of signs and length on all the Linear B words at once, to tell whether small samples or
                 likeness is the reason if the control seldom passes
Run with `yidam run headings`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import json
import random
import re
import sys
import unicodedata

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from printed_words import linear_a, on_tablet, printed_whole, signs

SHUFFLES, SAMPLES, SAMPLE_SHUFFLES = 20000, 200, 400
SUMS = {("KU", "RO"), ("KI", "RO"), ("PO", "TO", "KU", "RO")}
FROM = {"TE", "TI"}
NUMBER = re.compile(r"≈|[\d¹²³⁴⁵⁶⁷⁸⁹⅝]")
BROKEN = "\U0001076b"
NAMES = {"QIf": "*21F", "Ib": "*28B", "*164a": "*164", "*22f": "*22F", "*315/RO": "RO", "\U000fd1eb": "*164"}
COMMODITIES = {"GRA", "VIN", "OLE", "CYP", "OLIV", "VIR"}
Token = collections.namedtuple("Token", "word where first te")  # `te`: the sign TE stands after it


def spelled(token):
    """The signs of a word under one name each, or None if it is not a word."""
    w = signs("-".join(NAMES.get(s, s) for s in token.split("-")))
    good = len(w) > 1 and re.match(r"[A-Z*]", token) and all(s and "+" not in s and s not in COMMODITIES for s in w)
    return w if good else None


def whole_words():
    """The words Younger's tables print whole, with those that have a sign under another name."""
    extra = set()
    for cell in wl._younger_texts()[0]:
        for t in re.split(r"[\s,;•()]+", re.sub(r"\{/?u\}", "", cell)):
            t = t.rstrip(".:=")
            if any(s in NAMES for s in t.split("-")) and not re.search(r"[\[\]?]", t) and spelled(t):
                extra.add(spelled(t))
    return printed_whole(tables_only=True) | extra


def size(w):
    return min(len(w), 4)


def read(line, number, broken, word, te, near):
    """(headings with the sign TE after them or not, entries) of one text, a list of tokens."""
    heads, entries, start = [], [], next((i for i, t in enumerate(line) if number(t)), None)
    if start is not None and not any(broken(t) for t in line[:start]):
        opening = line[:start]
        for i, t in enumerate(opening):
            after = opening[i + 1:]
            if word(t) and (any(word(x) or te(x) for x in after)):
                heads.append((word(t), any(te(x) for x in after[:1])))
    for i, t in enumerate(line):
        if number(t) and i and not number(line[i - 1]):
            j = i - 1
            while near and j > 0 and line[j].isupper() and not word(line[j]):
                j -= 1
            if word(line[j]):
                entries.append(word(line[j]))
    return heads, entries


def linear_a_lists():
    whole, word = whole_words(), spelled
    heads, entries = [], []
    for r in json.loads(wl.source("pyaegean-linear-a-inscriptions")):
        if not on_tablet(r):
            continue
        line = [t for t in r["words"] if t not in ("\U00010101", "—")]
        tablet, side = re.fullmatch(r"(.*?)([a-d]?)", r["name"]).groups()
        h, e = read(line, NUMBER.match, lambda t: BROKEN in t or "[" in t, word, lambda t: t == "TE", False)
        fit = lambda w: w in whole and w not in SUMS
        heads += [Token(w, (r["site"], tablet), side in ("", "a"), by_te) for w, by_te in h if fit(w)]
        entries += [Token(w, (r["site"], tablet), side in ("", "a"), False) for w in e if fit(w)]
    return heads, entries


def linear_b_lists():
    """The headings and entries of the Linear B lists."""
    heads, entries = [], []

    def word(t):
        w = tuple(t.split("-"))
        return w if len(w) > 1 and all(s in wl.VALUES for s in w) else None
    for doc in json.loads(wl.source("damos-linear-b-corpus"))["documents"]:
        text = unicodedata.normalize("NFD", doc["content"]).replace(wl.DOT, "").replace("\xa0", " ")
        text = re.sub(r"(?m)^\s*\.\w+\s", " ", re.sub("[⌞⌟⌜⌝'\"?±~]", "", text))
        line = [t for t in re.split(r"[\s,/•]+", text) if t]
        number = lambda t: t.isdigit()
        if sum(map(number, line)) < 3:
            continue
        h, e = read(line, number, lambda t: "[" in t or "]" in t or "mut" in t, word, lambda t: False, True)
        heads += [Token(w, (doc["site"], doc["id"]), True, False) for w, _ in h]
        entries += [Token(w, (doc["site"], doc["id"]), True, False) for w in e]
    return heads, entries


def groups_of(heads, entries):
    h = {t.word for t in heads}
    return sorted(h), sorted({t.word for t in entries} - h)


def deal(groups, rnd):
    """The headings of one shuffle: as many of each length as there are, any words of that length."""
    return [w for pool, n in groups for w in wl.sample(pool, n, rnd)]


def by_length(heads, entries):
    out = []
    for n in (2, 3, 4):
        h, e = [w for w in heads if size(w) == n], [w for w in entries if size(w) == n]
        if h:
            out.append((h + e, len(h)))
    return out


def chi(total, n, m):
    """A function that tells how unlike the rest the mix of signs in the first group is."""
    share = n / (n + m)
    mix = [(s, c * share, c * share * (1 - share)) for s, c in total.items()]

    def unlike(first):
        got = collections.Counter(first).get
        return sum([(got(s, 0) - mean) ** 2 / spread for s, mean, spread in mix])
    return unlike


def p_of(hits, shuffles):
    return round((hits + 1) / (shuffles + 1), 4)


def mixes(heads, entries, rnd, shuffles):
    """p for the first signs, the last signs and the length."""
    groups, n, m = by_length(heads, entries), len(heads), len(entries)
    pool = heads + entries
    totals = {at: collections.Counter(w[at] for w in pool) for at in (0, -1)}
    unlike = {at: chi(totals[at], n, m) for at in totals}
    seen = {at: unlike[at]([w[at] for w in heads]) for at in totals}
    hits = collections.Counter()
    for _ in range(shuffles):
        draw = deal(groups, rnd)
        for at in totals:
            hits[at] += unlike[at]([w[at] for w in draw]) >= seen[at] - 1e-9
    lengths = [len(w) for w in pool]
    middle = sum(lengths) / len(lengths)
    gap = abs(sum(lengths[:n]) / n - middle)
    for _ in range(shuffles):
        hits["length"] += abs(sum(wl.sample(lengths, n, rnd)) / n - middle) >= gap - 1e-9
    return {"first": p_of(hits[0], shuffles), "last": p_of(hits[-1], shuffles), "length": p_of(hits["length"], shuffles)}


def gaps(heads, entries, at):
    a, b = (collections.Counter(w[at] for w in g) for g in (heads, entries))
    diff = {s: 100 * (a[s] / len(heads) - b[s] / len(entries)) for s in set(a) | set(b)}
    return ", ".join(f"{s} {diff[s]:+.0f}" for s in sorted(diff, key=lambda s: (-abs(diff[s]), s))[:6])


def te_headings(heads, entries, rnd, shuffles):
    ends = lambda ws: sum(w[-1] in FROM for w in ws)
    groups, seen = by_length(heads, entries), ends(heads)
    flags = [([w[-1] in FROM for w in pool], n) for pool, n in groups]
    trials = [sum(deal(flags, rnd)) for _ in range(shuffles)]
    return {"headings_with": seen, "of": len(heads), "entries_with": ends(entries), "of_entries": len(entries),
            "chance_mean": round(sum(trials) / shuffles, 2), "p": p_of(sum(t >= seen for t in trials), shuffles)}


def recur(heads, entries, rnd, shuffles):
    """Headings that are entries on another tablet, against tokens taken at random."""
    head = sorted({(t.word, t.where) for t in heads})
    entry = sorted({(t.word, t.where) for t in entries} - set(head))

    # No word is here twice from one tablet. So a chosen word stands among the rest on another tablet
    # if it is here more often than it was chosen, and which tablets those are does not matter.
    pool = [w for w, _ in head + entry]
    often = collections.Counter(pool)
    count = lambda chosen: sum(k for w, k in collections.Counter(chosen).items() if often[w] > k)
    seen, trials = count(pool[:len(head)]), []
    for _ in range(shuffles):
        wl.shuffle(pool, rnd)
        trials.append(count(pool[:len(head)]))
    mean = sum(trials) / shuffles
    return {"headings": len(head), "entries": len(entry), "seen": seen, "chance_mean": round(mean, 2),
            "p": p_of(sum(abs(t - mean) >= abs(seen - mean) - 1e-9 for t in trials), shuffles)}


def pairs(rnd, shuffles):
    words = [w for w in linear_a() if w not in SUMS]
    found = lambda stock: sorted(w for w in stock if len(w) > 2 and w[-1] in FROM and w[:-1] in stock)
    seen = found(set(words))
    lengths = collections.defaultdict(list)
    for w in words:
        lengths[len(w)].append(w)
    stems, trials = {n: [w[:-1] for w in ws] for n, ws in lengths.items()}, []
    for _ in range(shuffles):
        made = set()
        for ws in lengths.values():
            last = [w[-1] for w in ws]
            wl.shuffle(last, rnd)
            made.update(zip(stems[len(ws[0])], last))
        # the words are held as (all but the last sign, last sign)
        trials.append(sum(s in FROM and len(stem) > 1 and (stem[:-1], stem[-1]) in made for stem, s in made))
    stock = set(words)
    every = collections.Counter(w[-1] for w in words if len(w) > 2 and w[:-1] in stock)
    ending = collections.Counter(w[-1] for w in words if len(w) > 2)
    return {"words": len(words), "pairs": ", ".join("-".join(w) for w in seen), **wl.summary(len(seen), trials), "passes": wl.summary(len(seen), trials)["p"] < 0.025,
            "every_added_sign": ", ".join(f"{s} {n} of {ending[s]}" for s, n in sorted(every.items(), key=lambda x: (-x[1], x[0])))}


def compared(heads, entries, seed, shuffles=SHUFFLES):
    """The tests of the two groups, on tokens."""
    h, e = groups_of(heads, entries)
    p = mixes(h, e, random.Random(seed), shuffles)
    mean = lambda ws: round(sum(map(len, ws)) / len(ws), 2)
    te = te_headings(h, e, random.Random(seed + 1), shuffles)
    return {"headings": len(h), "tablets": len({t.where for t in heads}), "entries": len(e),
            "first": {"p": p["first"], "passes": p["first"] < 0.0125, "widest_gaps_in_100": gaps(h, e, 0)},
            "last": {"p": p["last"], "passes": p["last"] < 0.0125, "widest_gaps_in_100": gaps(h, e, -1)},
            "length": {"p": p["length"], "passes": p["length"] < 0.0125, "mean_heading": mean(h), "mean_entry": mean(e)},
            "te_headings": {**te, "passes": te["p"] < 0.025}}


def control(n, m, seed):
    heads, entries = groups_of(*linear_b_lists())
    rnd, passed = random.Random(seed), collections.Counter()
    for _ in range(SAMPLES):
        for k, p in mixes(rnd.sample(heads, n), rnd.sample(entries, m), rnd, SAMPLE_SHUFFLES).items():
            passed[k] += p < 0.0125
    return {"headings": len(heads), "entries": len(entries), "samples": SAMPLES, **{f"{k}_passes": passed[k] / SAMPLES for k in ("first", "last", "length")},
            "whole": mixes(heads, entries, random.Random(seed + 1), 2000)}


def no_twins(heads, entries):
    """Without the lists that share three entries or more with a list kept before them."""
    on = collections.defaultdict(set)
    for t in entries:
        on[t.where].add(t.word)
    kept, dropped = [], []
    for where in sorted(on):
        (dropped if any(len(on[where] & on[k]) > 2 for k in kept) else kept).append(where)
    left = lambda ts: [t for t in ts if t.where not in dropped]
    return left(heads), left(entries), ", ".join(t for _, t in dropped)


def recur_checks(heads, entries):
    ht = lambda ts: [t for t in ts if t.where[0] == "Haghia Triada"]
    h, e, dropped = no_twins(heads, entries)
    often = collections.Counter(w for w, _ in {(t.word, t.where) for t in entries}).most_common(1)[0][0]
    out = lambda ts: [t for t in ts if t.word != often]
    return {"haghia_triada": recur(ht(heads), ht(entries), random.Random(71), 4000),
            "no_twin_lists": {"dropped": dropped, **recur(h, e, random.Random(72), 4000)},
            "without_the_most_repeated": {"word": "-".join(often), **recur(out(heads), out(entries), random.Random(73), 4000)}}


def recur_control(n, seed):
    heads, entries = linear_b_lists()
    by = collections.defaultdict(lambda: ([], []))
    for i, ts in enumerate((heads, entries)):
        for t in ts:
            by[t.where][i].append(t)
    texts, rnd, fewer, more = sorted(by), random.Random(seed), 0, 0
    for _ in range(SAMPLES // 2):
        wl.shuffle(texts, rnd)
        h, e = [], []
        for where in texts:
            h, e = h + by[where][0], e + by[where][1]
            if len({(t.word, t.where) for t in h}) >= n:
                break
        got = recur(h, e, rnd, SAMPLE_SHUFFLES)
        fewer += got["p"] < 0.0125 and got["seen"] < got["chance_mean"]
        more += got["p"] < 0.0125 and got["seen"] > got["chance_mean"]
    return {"whole": recur(heads, entries, random.Random(seed + 1), 2000), "samples": SAMPLES // 2, "passes_with_fewer": fewer / (SAMPLES // 2), "passes_with_more": more / (SAMPLES // 2)}


def te_power(heads, entries, seed):
    rnd, out = random.Random(seed), {}
    for label, share in (("1_in_10", 0.1), ("1_in_5", 0.2), ("1_in_3", 1 / 3)):
        passed = 0
        for _ in range(SAMPLES):
            # the headings are drawn from the entries, so that they differ in nothing else
            pool = wl.sample(entries, len(entries), rnd)
            made = [(*w[:-1], "TE") if rnd.random() < share else w for w in pool[:len(heads)]]
            passed += te_headings(made, pool[len(heads):], rnd, SAMPLE_SHUFFLES)["p"] < 0.025
        out[label] = passed / SAMPLES
    return out


def main():
    heads, entries = linear_a_lists()
    h, e = groups_of(heads, entries)
    also = {t.word for t in entries} & set(h)
    again = recur(heads, entries, random.Random(3), SHUFFLES)
    main_test = compared(heads, entries, 1)
    main_test["recur"] = {**again, "passes": again["p"] < 0.0125}
    seen = control(len(h), len(e), 11)
    for k in ("first", "last", "length"):
        main_test[k]["verdict"] = "differs" if main_test[k]["passes"] else "too few to tell" if seen[f"{k}_passes"] < 0.5 else "no such difference as in Linear B"
    ht = lambda ts: [t for t in ts if t.where[0] == "Haghia Triada"]
    report = {
        "main": main_test,
        "te_pairs": pairs(random.Random(5), SHUFFLES),
        "te_power": te_power(h, e, 21),
        "control": seen,
        "recur_checks": recur_checks(heads, entries),
        "recur_control": recur_control(again["headings"], 81),
        "checks": {
            "haghia_triada": compared(ht(heads), ht(entries), 31, 5000),
            "first_sides": compared([t for t in heads if t.first], entries, 41, 5000),
            "one_role": compared([t for t in heads if t.word not in also], entries, 51, 5000),
            "with_te": compared([t for t in heads if t.te], entries, 61, 5000),
        },
        "headings": [f"{'-'.join(w)}: {', '.join(sorted({t.where[1] for t in heads if t.word == w}))}" + ("; with TE" if any(t.te for t in heads if t.word == w) else "") + ("; also an entry" if w in also else "") for w in h],
        "entries_in_te_or_ti": ["-".join(w) for w in e if w[-1] in FROM],
    }
    wl.write(".yidam/computed/headings.yml", ["Written by .yidam/capabilities/headings.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
