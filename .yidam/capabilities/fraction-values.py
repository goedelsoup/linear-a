"""Do the texts bear out J, E and F as a half, a quarter and an eighth?

The rules were written on 26 December 2026, after Younger's tables, his notes and the paper of Corazza and others
had been read. So nothing here is blind: the texts that can test the values were known, and what they give too.
  values    every fraction with a denominator from 2 to 16, for each of the three signs, and two schemes that have
            been proposed. `usual` is J 1/2, E 1/4, F 1/8. `other` is J 1/4, E 1/2, F 3/8, which Corazza and others
            report from Was 1971 and Facchetti 1994
  sums      the KU-RO sums of list-sums.py, by its rules. A sum tests a value only if the signs do not stand alike on
            both sides. `off` is how far the total is from the entries
  series    the plaster graffito HT Zd 156, 1 and 1 J and 2 E and 3 E F, in Younger's reading. Pope took it for a series
            in which each figure is the one before it times the same number. The values that make it one are
            counted among all those tried. As the series was noticed after the fact, so are the values that would make it
            any of four other plain series: equal steps, steps that grow evenly, each the sum of the two
            before, and each step growing by the same factor. Then the same again with values of the form 1/n only
  rations   PE 1 sets people beside grain twice, 72 beside 36, and 50 or more beside 26 J. If the grain is a half for
            each in both, twice 26 J must be a whole number of people. This says nothing if the two are not alike
  order     which sign stands first where Younger prints two different ones in one amount. Whole numbers are written with
            the larger first. Sure readings have no bracket and nothing underlined. If J is a half, no
            sign of a value 1/n can come before it
  doubled   how often a sign is written twice in one amount. Twice a half is one and twice a quarter is a half, so J
            and E should not be. Phaistos is counted apart, since its tablets are the older ones
  ku_ro     what becomes of the KU-RO sums under each scheme, and if any sum with a fraction in it is left out
Run with `yidam run fraction-values`. Nothing in it is random.
"""
import collections
import importlib.util
import itertools
import math
import re
import sys
from fractions import Fraction

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl

spec = importlib.util.spec_from_file_location("list_sums", ".yidam/capabilities/list-sums.py")
ls = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ls)

TRIED = sorted({Fraction(p, q) for q in range(2, 17) for p in range(1, q)})
SCHEMES = {"usual": {"J": Fraction(1, 2), "E": Fraction(1, 4), "F": Fraction(1, 8)},
           "other": {"J": Fraction(1, 4), "E": Fraction(1, 2), "F": Fraction(3, 8)}}
SIGNS = {"A", "B", "D", "E", "F", "H", "J", "K", "L", "L2", "L3", "L4", "L6", "W", "X", "Y"}


def sums_under(known):
    """The report of list-sums.py with these values for the signs, and nothing written."""
    kept, caught = (ls.KNOWN, wl.write), {}
    ls.KNOWN, wl.write = known, lambda path, header, report: caught.update(report)
    try:
        ls.main()
    finally:
        ls.KNOWN, wl.write = kept
    return caught


def equations():
    """The KU-RO sums that have J, E or F in them and no other fraction, with nothing lost: (where, whole numbers left over, signs left over, broken, doubtful)."""
    seen = set()
    for name, rows in ls.tables():
        if name in seen:
            continue
        seen.add(name)
        totals = {i for i, r in enumerate(rows) if ls.is_total(r[1])}
        for t in sorted(totals):
            span = ls.stretch(rows, t, totals)
            if any("lost" in rows[i][3] for i in span):
                continue
            for total in rows[t][2]:
                entries = [x for i in span if i not in totals for x in rows[i][2]]
                same = [x for x in entries if total.goods and x.goods == total.goods]
                used = same if len(same) >= 2 else [x for x in entries if x.column == total.column]
                # lines that go on with the total, such as the second kind of wine on ZA 15
                more = [x for r in itertools.takewhile(lambda r: not r[1] and r[2], rows[t + 1:]) for x in r[2] if len(rows[t][2]) == 1 and total.goods and x.goods.startswith(total.goods)]
                every = used + [total] + more
                signs = [p for x in every for p in x.amount.parts]
                if len(used) < 2 or not signs or set(signs) - set("JEF"):
                    continue
                left = collections.Counter(p for x in used for p in x.amount.parts)
                left.subtract(p for x in [total] + more for p in x.amount.parts)
                whole = sum(x.amount.whole for x in used) - sum(x.amount.whole for x in [total] + more)
                yield f"{name} {rows[t][0]} {total.goods}".strip().replace("  ", " "), whole, {p: n for p, n in sorted(left.items()) if n}, any(x.amount.broken for x in every), any(x.amount.doubtful for x in every)


def graffito():
    """The four figures of HT Zd 156 as (whole number, signs)."""
    text = ls.bare(ls.plain(wl.source("younger-ht-texts")))
    line = re.search(r"HT Zd 157\+156 (.*?)HT Zd 155", text)[1].split("NE", 1)[1]
    return [(int(n), tuple(p)) for n, p in re.findall(r"(\d+)(?: ([JEF]+)(?= ))?", line.replace("*319", ""))]


def ratio(a):
    return all(a[i] ** 2 == a[i - 1] * a[i + 1] for i in (1, 2))


def plain_series(a):
    d = [y - x for x, y in zip(a, a[1:])]
    return {"equal steps": d[0] == d[1] == d[2], "steps that grow evenly": d[0] != d[1] and d[1] - d[0] == d[2] - d[1],
            "each the sum of the two before": a[2] == a[0] + a[1] and a[3] == a[1] + a[2], "steps that grow by the same factor": d[0] != d[1] and d[1] ** 2 == d[0] * d[2]}


def written_order():
    """Every amount with a fraction, its signs in the order Younger prints them: (tablet, signs, sure)."""
    def amount(*cells):
        raw = re.sub(r"L\s*([2346])\b", r"L\1", cells[-1] if len(cells) > 1 else re.sub(r"^\D*\d+", "", cells[0]))
        raw = re.sub(r"vacat|vest\.?|vestigia", "", raw)
        found = tuple(re.findall(r"[A-Z]\d?", raw))
        return ls.Amount(0, found, bool(re.search(r"[\[\]]", " ".join(cells))), "{" in " ".join(cells)) if found and len(found) <= 4 and set(found) <= SIGNS else None

    kept, ls.amount, seen = ls.amount, amount, set()
    try:
        for name, rows in ls.tables():
            if name not in seen:
                seen.add(name)
                yield from ((name, x.amount.parts, not (x.amount.broken or x.amount.doubtful)) for r in rows for x in r[2])
    finally:
        ls.amount = kept


def fisher(a, n, b, m):
    """The chance of a or more of the a + b falling among n of the n + m."""
    return sum(math.comb(n, k) * math.comb(m, a + b - k) for k in range(a, min(n, a + b) + 1)) / math.comb(n + m, a + b)


def main():
    report = {"values_tried": len(TRIED)}

    found = []
    for where, whole, left, broken, doubtful in equations():
        off = {k: abs(whole + sum(n * v[p] for p, n in left.items())) for k, v in SCHEMES.items()}
        sides = " ".join(f"{n:+d}{p}" for p, n in left.items()) or "the signs are alike on both sides"
        fits = [v for v in TRIED if set(left) == {"J"} and whole + left["J"] * v == 0]
        found.append(f"{where}: entries less total {whole:+d} {sides}; off by {off['usual']} as usual, {off['other']} the other way"
                     + (f"; exact only if J is {', '.join(map(str, fits))}" if fits else "") + (", broken" if broken else "") + (", doubtful" if doubtful else ""))
    report["sums_with_j_e_or_f"] = found

    figures = graffito()
    at = lambda v: [n + sum(v[p] for p in signs) for n, signs in figures]
    report["series"] = {"read": "; ".join(" ".join([str(n), *p]) for n, p in figures)}
    for k, v in SCHEMES.items():
        report["series"][f"figures_{k}"] = ", ".join(str(float(x)) for x in at(v))
        report["series"][f"equal_ratio_{k}"] = ratio(at(v))
    every = [dict(zip("JEF", v)) for v in itertools.product(TRIED, repeat=3) if len(set(v)) == 3]
    fit = [v for v in every if ratio(at(v))]
    report["series"]["sets_of_values_tried"] = len(every)
    report["series"]["of_those_an_equal_ratio"] = [", ".join(f"{p} {x}" for p, x in v.items()) for v in fit]
    half = [v for v in every if v["J"] == Fraction(1, 2)]
    units = [v for v in half if all(x.numerator == 1 for x in v.values())]
    for k, sets in (("j_a_half", half), ("j_a_half_and_all_of_the_form_1_n", units)):
        report["series"][f"sets_with_{k}"] = {"sets": len(sets), "equal_ratio": sum(ratio(at(v)) for v in sets), "another_plain_series": sum(any(plain_series(at(v)).values()) and not ratio(at(v)) for v in sets)}
    # whatever simple value the signs may have: a steady ratio r whose figures have the whole numbers 1, 1, 2, 3
    low, high = 3 ** (1 / 3), 4 ** (1 / 3)
    report["series"]["j_if_the_ratio_is_steady"] = f"between {low - 1:.3f} and {high - 1:.3f}, from the whole numbers alone"

    text = ls.bare(ls.plain(wl.source("younger-other-texts")))
    people, grain, more, half_of = re.search(r"KU-PA-RI ?VIR ?(\d+)\[ ?\.3 ?GRA\+PA \*574 ?(\d+) ?J ?\.3-4 ?E-KA\[ ?VIR ?(\d+) ?\.4-5 ?GRA\+PA \*574 ?(\d+)", text).groups()
    fits = [v for v in TRIED if (2 * (int(grain) + v)).denominator == 1]
    report["rations"] = {"read": f"{people} broken beside {grain} J; {more} beside {half_of}", "values_of_j_that_give_whole_people": ", ".join(map(str, fits))}

    written = list(written_order())
    first = collections.defaultdict(collections.Counter)
    against = []
    for name, signs, sure in written:
        for a, b in {p for p in itertools.combinations(signs, 2) if p[0] != p[1]}:
            first[a, b]["all"] += 1
            first[a, b]["sure"] += sure
            if b == "J" or (a, b) == ("F", "E"):
                against.append(f"{name}: {' '.join(signs)}{'' if sure else ', not sure'}")
    pairs = {}
    others = sorted({s for pair in first for s in pair} - {"J"})
    for s in others:
        a, b = first["J", s], first[s, "J"]
        if a["all"] or b["all"]:
            pairs[f"J and {s}"] = f"J first {a['all']} ({a['sure']} sure), {s} first {b['all']} ({b['sure']} sure)"
    for one in "EF":
        for s in others:
            a, b = first[one, s], first[s, one]
            if s != one and (one, s) != ("F", "E") and (a["all"] or b["all"]):
                pairs[f"{one} and {s}"] = f"{one} first {a['all']} ({a['sure']} sure), {s} first {b['all']} ({b['sure']} sure)"
    note = re.search(r"EJ \[(HT[^\]]*)\]", ls.bare(ls.plain(wl.source("younger-linear-a-index"))))
    report["order"] = {"amounts_with_a_fraction": len(written), "pairs": pairs, "against_j_e_f": against, "e_before_j_by_younger_s_own_list": note[1] if note else "not found"}
    partners = [s for s in others if first["J", s]["all"] + first[s, "J"]["all"]]
    ahead = sum(first["J", s]["all"] > first[s, "J"]["all"] for s in partners)
    report["order"]["signs_found_beside_j"] = len(partners)
    report["order"]["of_those_j_mostly_first"] = ahead
    report["order"]["chance_if_each_went_either_way"] = round(sum(math.comb(len(partners), k) for k in range(ahead, len(partners) + 1)) / 2 ** len(partners), 4)

    twice = {}
    for s in ("J", "E", "F", "K", "D", "B"):
        count = {}
        for place in ("Phaistos", "elsewhere"):
            here = [signs for name, signs, _ in written if (name.split()[0].startswith("PH")) == (place == "Phaistos") and s in signs]
            count[place] = (sum(signs.count(s) > 1 for signs in here), len(here))
        twice[s] = count
    report["doubled"] = {s: ", ".join(f"{a} of {n} {place if place == 'elsewhere' else 'at ' + place}" for place, (a, n) in c.items()) for s, c in twice.items()}
    (a, n), (b, m) = twice["E"]["Phaistos"], twice["E"]["elsewhere"]
    report["doubled"]["chance_that_so_many_doubled_e_are_at_phaistos"] = float(f"{fisher(a, n, b, m):.1e}")
    (a, n), (b, m) = twice["D"]["elsewhere"], twice["E"]["elsewhere"]
    report["doubled"]["chance_that_d_is_doubled_so_much_more_than_e_elsewhere"] = float(f"{fisher(a, n, b, m):.1e}")

    ku_ro = {k: sums_under(v) for k, v in SCHEMES.items()}
    ku_ro["no_sum_with_a_fraction"] = sums_under({})
    report["ku_ro_whole_sums"] = {k: ", ".join(f"{what.replace('_', ' ')} {n}" for what, n in r["whole"].items()) for k, r in ku_ro.items()}
    report["ku_ro_whole_sums_over_ten"] = {k: ", ".join(f"{what.replace('_', ' ')} {n}" for what, n in r["whole_over_ten"].items()) for k, r in ku_ro.items()}
    wl.write(".yidam/computed/fraction-values.yml", ["Written by .yidam/capabilities/fraction-values.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
