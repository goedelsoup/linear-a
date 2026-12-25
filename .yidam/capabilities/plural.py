"""Are KU-PA3-NU and KU-PA3-NA-TU one noun, singular and plural?

Pope says so in 1958: KU-PA3-NU stands before 1 on five tablets and KU-PA3-NA-TU before more than 1 on
both of its own, as Akkadian hazannu, "mayor", has the plural hazannatu. His one exception, HT 1, he
explains. He sets DA-KU-SE-NE and DA-KU-SE-NE-TI beside them as a possible second pair.
The rules, fixed before any count, with only the places of these four words and of *306-TU looked at:
  entries        lines of Younger's tables with one whole word, no commodity sign, a whole number that
                 is not broken or marked doubtful, and no fraction. KU-RO, KI-RO and PO-TO-KU-RO are left out
  both_numbers   words entered at least twice: how many stand, spelled alike, both before 1 and before
                 more. In a language that marks a plural after a number they should be few. Chance deals
                 the words out again among all the numbers
  on_its_tablet  for each clean entry of the two words, the other entries of the same table and how
                 many of them are 1. If all are, a 1 beside the word says nothing about the word
  pairs          how many words pair as these do, in whole words, each spelling once:
    nu_natu        X-NU with X-NA-TU, the pair itself
    u_atu          X-Cu with X-Ca-TU, for any consonant, what an Akkadian plural in -atu would leave
    u_at           X-Cu with X-Ca-T and any vowel, which lets in the Akkadian -ati
    added_t        X with X-T and any vowel, as in DA-KU-SE-NE-TI
  other_series   the last three counts again with each other consonant in the place of T
Chance deals the signs of the words out again, first with first, middle with middle, last with last.
Two checks were added after the first run, which found a second pair of the u_atu kind. u_atu_without_the_pair
leaves out KU-PA3-NU and KU-PA3-NA-TU, which raised the question. any_series asks how often some consonant,
T or another, has as many pairs of that kind by chance, in 2,000 shuffles.
Signs marked doubtful are allowed in words. Run with `yidam run plural`. The seeds are fixed.
"""
import collections
import html
import itertools
import random
import re
import sys

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from printed_words import SIGN, linear_a, signs

ONE, MANY = ("KU", "PA3", "NU"), ("KU", "PA3", "NA", "TU")
TOTALS = {("KU", "RO"), ("KI", "RO"), ("PO", "TO", "KU", "RO")}
SERIES = "D J K M N P Q R S T W Z".split()


def entries():
    """(table number, word, number) for each clean entry of Younger's two text pages."""
    found, k = [], 0

    def plain(cell):
        cell = re.sub(r"<(/?)u\b[^>]*>", lambda m: "}" if m[1] else "{", cell, flags=re.I)
        return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", cell))).strip()

    for page in ("younger-ht-texts", "younger-other-texts"):
        for table in re.findall(r"<TABLE\b.*?</TABLE>", wl.source(page).replace("&nbsp;", " "), re.S | re.I):
            k, columns = k + 1, None
            for row in re.split(r"<TR\b[^>]*>", table, flags=re.I)[1:]:
                cells = [plain(c) for c in re.split(r"<T[DH]\b[^>]*>", row, flags=re.I)[1:]]
                if "statement" in cells and "number" in cells:
                    columns = {c.strip('"'): i for i, c in enumerate(cells)}
                    width = len(cells)
                    continue
                if not columns or len(cells) != width:
                    continue
                cell = lambda name: cells[columns[name]] if name in columns else ""
                word = re.sub(r"[{}]", "", cell("statement")).rstrip(" •")
                if cell("logogram") or cell("fraction") or not re.fullmatch(r"\d+", cell("number")) or not re.fullmatch(rf"{SIGN}(?:-{SIGN})+", word):
                    continue
                if signs(word) not in TOTALS:
                    found.append((k, signs(word), int(cell("number"))))
    return found


def both(words, numbers):
    seen = collections.defaultdict(set)
    for w, n in zip(words, numbers):
        seen[w].add(n > 1)
    return sum(len(s) == 2 for s in seen.values())


def parts(sign):
    m = re.fullmatch(r"([A-Z]?)([AEIOU])\d?", sign)
    return (m[1], m[2]) if m else (None, None)


def u_a(words, held, series, vowels):
    """X-Cu with X-Ca and a sign of this series."""
    for w in words:
        if len(w) > 2 and parts(w[-1])[0] == series and parts(w[-1])[1] in vowels and re.fullmatch("[A-Z]A", w[-2]):
            base = w[:-2] + (w[-2][0] + "U",)
            if base in held:
                yield base, w


def added(words, held, series):
    for w in words:
        if len(w) > 2 and parts(w[-1])[0] == series and w[:-1] in held:
            yield w[:-1], w


def counts(words, series="T"):
    held = set(words)
    return {"u_atu": len(list(u_a(words, held, series, "U"))), "u_at": len(list(u_a(words, held, series, "AEIOU"))), "added_t": len(list(added(words, held, series)))}


def redealt(words, rnd):
    firsts, middles, lasts = [w[0] for w in words], [s for w in words for s in w[1:-1]], [w[-1] for w in words]
    for p in (firsts, middles, lasts):
        rnd.shuffle(p)
    rest = iter(middles)
    return {(a, *itertools.islice(rest, len(w) - 2), z) for w, a, z in zip(words, firsts, lasts)}


def main():
    rows = entries()
    words, numbers = [w for _, w, _ in rows], [n for _, _, n in rows]
    often = {w for w, k in collections.Counter(words).items() if k > 1}
    kept = [(w, n) for w, n in zip(words, numbers) if w in often]
    values = {w: sorted(n for v, n in kept if v == w) for w in sorted(often)}
    rnd, trials = random.Random(1), []
    for _ in range(10000):
        dealt = rnd.sample(numbers, len(numbers))
        trials.append(both(*zip(*[(w, n) for w, n in zip(words, dealt) if w in often])))
    kinds = collections.Counter("both" if v[0] == 1 < v[-1] else "always_one" if v[-1] == 1 else "always_more" for v in values.values())
    report = {"entries": {"clean": len(rows), "with_1": numbers.count(1), "words": len(set(words)), "words_entered_twice_or_more": len(often)},
              "both_numbers": {**wl.summary(kinds["both"], trials), "always_one": kinds["always_one"], "always_more": kinds["always_more"],
                               "p_as_few": round((sum(t <= kinds["both"] for t in trials) + 1) / 10001, 4)},
              "words_with_both_numbers": [f"{wl.name(w)}: {', '.join(map(str, v))}" for w, v in values.items() if v[0] == 1 < v[-1]]}
    places = []
    for k, w, n in rows:
        if w in (ONE, MANY):
            others = [m for j, v, m in rows if j == k and (v, m) != (w, n)]
            places.append(f"{wl.name(w)} {n}: {others.count(1)} of {len(others)} other entries are 1")
    report["on_its_tablet"] = places

    stock = linear_a()
    held, rnd = set(stock), random.Random(2)
    seen, trials = counts(stock), collections.defaultdict(list)
    for _ in range(10000):
        fake = redealt(stock, rnd)
        for name, k in counts(fake).items():
            trials[name].append(k)
    show = lambda found: sorted(f"{wl.name(a)} / {wl.name(b)}" for a, b in found)
    report["pairs"] = {"words": len(stock), "nu_natu": sum(w[-1] == "NU" and w[:-1] + ("NA", "TU") in held for w in stock),
                       **{name: wl.summary(k, trials[name]) for name, k in seen.items()}}
    rest, once = [w for w in stock if w not in (ONE, MANY)], []
    for _ in range(10000):
        fake = redealt(rest, rnd)
        once.append(len(list(u_a(fake, fake, "T", "U"))))
    report["pairs"]["u_atu_without_the_pair"] = wl.summary(len(list(u_a(rest, set(rest), "T", "U"))), once)
    best = []
    for _ in range(2000):
        fake = redealt(stock, rnd)
        best.append(max(len(list(u_a(fake, fake, s, "U"))) for s in SERIES))
    report["pairs"]["any_series"] = wl.summary(seen["u_atu"], best)
    report["the_pairs"] = {"u_at": show(u_a(stock, held, "T", "AEIOU")), "added_t": show(added(stock, held, "T"))}
    report["other_series"] = {s: counts(stock, s) for s in SERIES}
    wl.write(".yidam/computed/plural.yml", ["Written by .yidam/capabilities/plural.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
