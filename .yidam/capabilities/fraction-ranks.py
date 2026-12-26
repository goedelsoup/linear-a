"""How do the other Linear A fraction signs rank, and which proposed values fit the way they are written?

The rules were written on 26 December 2026, before they were run. They are not blind to the texts: Younger's tables and the counts of
Corazza and others had been read. They are blind to one thing. The handle of the ivory sceptre from Knossos, KN Zg 58, has six
different fraction signs in a row, and its editors have not yet said which. So `prediction` was made without it. It was known
that they say the row gives a different sequence of values from those suggested so far.
  signs     the nine that stand in ten amounts or more: J, E, F, B, D, K, H, A and L2. The rest are too rare to rank
  sure      an amount with no bracket and nothing underlined. The one on KH 86 is not sure, as it is read A B B by Younger and A A
            by Corazza and others
  ranks     a sign is above another if it stands before it in one amount. `firm` needs a sure amount away from Phaistos and at least ten
            times as many for as against. `weak` is any other pair with more for than against. What follows from two firm ranks is firm
  doubled   a sign written twice or more in one amount, away from Phaistos, whose tablets are older. If S is doubled, two S should have no sign
            of its own. If S is common and never doubled, two S should have one. That is asked only of signs where chance would leave no
            doubled one less than 1 time in 20, if they were doubled as often as B, the less often doubled of the two that are
  sets      eight sets of values, from table 3 of Corazza and others and from their own result. A value given only as a limit is left
            out. For each set: firm ranks it breaks, sure amounts that would come to one or more, doubled signs whose double has a sign,
            undoubled signs whose double has none, and values given to two signs
  chance    how often values drawn at random for B, D, K, H, A and L2 pass the same tests, with J, E and F as usual. The values are the ones
            Corazza and others tried
  prediction  the firm ranks among any six signs, and how often six signs in a random order would keep to them
Added after the first run, since `firm` had let in pairs seen in one amount:
  solid     a firm rank with sure amounts on two tablets or more, and what follows from two of those. The random draw, the faults of the
            sets and the prediction are given for these too
  either    the row on the handle may run up or down. So the prediction for solid ranks lets a row pass in either direction
  order_of_each_set  the order from large to small that each set of values gives, to hold against the row
  kh_7      KH 7 sets 10 people beside J, 4 beside B and 18 beside 1 J E L2, broken after L2. Noticed after the values were known. For each value tried
            for B and L2, is the share of each person a whole number of times the share in the line with J, or a whole part of it?
Asking of J and E that they are not doubled turned out to test nothing for the sets with the usual values, as J is twice E and two J are a whole.
Run with `yidam run fraction-ranks`. The seed is fixed.
"""
import collections
import importlib.util
import itertools
import random
import re
import statistics
import sys
from fractions import Fraction as Q

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl

spec = importlib.util.spec_from_file_location("fraction_values", ".yidam/capabilities/fraction-values.py")
fv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fv)

NINE = ("J", "E", "F", "B", "D", "K", "H", "A", "L2")
RARE = ("L3", "L4", "L6", "W", "X", "Y")
USUAL = {"J": Q(1, 2), "E": Q(1, 4), "F": Q(1, 8)}
SETS = {
    "Bennett 1950": {**USUAL, "B": Q(1, 12), "D": Q(2, 3), "H": Q(1, 3)},
    "Stoltenberg 1955": {**USUAL, "B": Q(1, 6), "K": Q(1, 10), "D": Q(1, 5), "H": Q(1, 3), "A": Q(1, 12), "L2": Q(1, 9)},
    "Was 1971": {"J": Q(1, 4), "E": Q(1, 2), "F": Q(3, 8), "B": Q(1, 6)},
    "Facchetti 1994": {"J": Q(1, 4), "E": Q(1, 2), "F": Q(3, 8), "B": Q(1, 10)},
    "Younger 2000-2020": {**USUAL, "B": Q(1, 3), "K": Q(1, 16), "D": Q(1, 5), "H": Q(1, 6), "A": Q(1, 6)},
    "Cash and Cash 2012": {**USUAL, "B": Q(1, 5), "K": Q(1, 16), "D": Q(1, 6), "H": Q(3, 10), "A": Q(1, 20), "L2": Q(3, 20)},
    "Schrijver 2014": {**USUAL, "B": Q(1, 6), "K": Q(1, 16), "D": Q(1, 5), "H": Q(1, 3), "A": Q(1, 12), "L2": Q(1, 24)},
    "Corazza and others 2021": {**USUAL, "B": Q(1, 5), "D": Q(1, 6), "K": Q(1, 10), "H": Q(1, 16), "A": Q(1, 24), "L2": Q(1, 20)},
}
DRAWN = [Q(5, 6), Q(2, 3), Q(3, 20)] + [Q(1, n) for n in (3, 5, 6, 7, 9, 10, 12, 15, 16, 20, 24, 30, 32, 36, 40, 48, 50, 60, 64, 70, 72, 80, 84, 90, 96, 100, 108, 120, 160, 200, 240, 300, 320)]


def ranks(written):
    """(firm, weak, counts): firm and weak are sets of (above, below)."""
    every, sure = collections.Counter(), collections.Counter()
    for name, signs, clear in written:
        for a, b in {p for p in itertools.combinations(signs, 2) if p[0] != p[1]}:
            every[a, b] += 1
            sure[a, b] += clear and not name.startswith("PH")
    firm = {(a, b) for a, b in every if sure[a, b] and every[a, b] >= 10 * every[b, a]}
    solid = follow({p for p in firm if len({n for n, signs, clear in written if clear and not n.startswith("PH") and p in itertools.combinations(signs, 2)}) > 1})
    firm = follow(firm)
    return firm, {(a, b) for a, b in every if every[a, b] > every[b, a] and (a, b) not in firm}, every, sure, solid


def follow(pairs):
    """The pairs, and every pair that follows from two of them."""
    while True:
        more = {(a, d) for a, b in pairs for c, d in pairs if b == c} - pairs
        if not more:
            return pairs
        pairs = pairs | more


def faults(values, firm, amounts, twice, never):
    """What a set of values gets wrong. A sign without a value is left out."""
    own = {}
    for s, v in values.items():
        own.setdefault(v, []).append(s)
    wrong = [f"{a} not above {b}" for a, b in sorted(firm) if a in values and b in values and values[a] <= values[b]]
    big = sorted({" ".join(x) for x in amounts if all(s in values for s in x) and sum(values[s] for s in x) >= 1})
    return {"ranks_broken": wrong, "amounts_of_one_or_more": big,
            "doubled_though_the_double_has_a_sign": [f"{s} {s} is {own[2 * values[s]][0]}" for s in twice if s in values and 2 * values[s] in own],
            "never_doubled_though_the_double_has_none": [s for s in never if s in values and 2 * values[s] not in own],
            "one_value_for_two_signs": [" and ".join(x) for x in own.values() if len(x) > 1]}


def orders(signs, firm):
    """In how many orders these signs keep to the firm ranks."""
    if not signs:
        return 1
    return sum(orders(signs - {s}, firm) for s in signs if not any((a, s) in firm for a in signs))


def shares():
    """The people and the amounts on KH 7, and the values of B and L2 that make the shares go evenly into each other."""
    text = fv.ls.bare(fv.ls.plain(wl.source("younger-other-texts")))
    tablet = re.search(r"KH 7 ?, page tablet.*?KH 8 ?,", text, re.S)[0]
    read = re.findall(r"VIR ?\+ ?\*313b ?\*571 ?(?:\[ ?\])? ?(\d+) .{0,10}?\*303\+D ?\*624 ?(1 ?J E L ?2|J|B)", tablet)
    people = {re.sub(r"1 ?J", "1 J", sign).replace("L 2", "L2"): int(n) for n, sign in read}
    unit = USUAL["J"] / people["J"]
    even = lambda share: (share / unit).denominator == 1 or (unit / share).denominator == 1
    b = [v for v in DRAWN if even(v / people["B"])]
    l2 = [v for v in DRAWN if even((1 + Q(3, 4) + v) / people["1 J E L2"])]
    return {"read": "; ".join(f"{n} people, {x}" for x, n in people.items()), "share_beside_j": str(unit), "values_tried": len(DRAWN),
            "b_even": ", ".join(f"{v} (share {v / people['B']})" for v in b), "l2_even": ", ".join(f"{v} (share {(1 + Q(3, 4) + v) / people['1 J E L2']})" for v in l2)}


def main():
    written = [(n, s, sure and n != "KH 86") for n, s, sure in fv.written_order()]
    count = collections.Counter(x for _, signs, _ in written for x in set(signs))
    report = {"amounts": {s: count[s] for s in NINE + RARE}}
    firm, weak, every, sure, solid = ranks(written)
    show = lambda pairs: [f"{a} above {b}: {every[a, b]} to {every[b, a]}, {sure[a, b]} sure" if every[a, b] else f"{a} above {b}: follows" for a, b in sorted(pairs, key=lambda p: ((NINE + RARE + ('L',)).index(p[0]), (NINE + RARE + ('L',)).index(p[1])))]
    report["firm_ranks"], report["weak_ranks"] = show(firm), show(weak)
    report["solid_ranks"] = show(solid)
    unsettled = [(a, b) for a, b in itertools.combinations(NINE, 2) if (a, b) not in firm and (b, a) not in firm]
    report["pairs_of_the_nine"] = {"all": 36, "firm": 36 - len(unsettled), "solid": len(solid)}
    report["pairs_the_texts_leave_open"] = ", ".join(f"{a} {b}" for a, b in unsettled)

    away = [(signs, clear) for name, signs, clear in written if not name.startswith("PH")]
    doubled = {s: (sum(x.count(s) > 1 for x, _ in away), sum(s in x for x, _ in away)) for s in NINE}
    report["doubled_away_from_phaistos"] = {s: f"{a} of {n}" for s, (a, n) in doubled.items()}
    twice = [s for s, (a, _) in doubled.items() if a]
    rate = min(Q(*doubled[s]) for s in twice)
    luck = {s: float((1 - rate) ** n) for s, (a, n) in doubled.items() if not a}
    never = [s for s, p in luck.items() if p < 0.05]
    report["never_doubled_by_luck"] = {s: round(p, 4) for s, p in luck.items()}
    report["asked_of"] = ", ".join(never)

    amounts = [x for x, clear in away if clear]
    others = [s for s in never if s not in ("J",)]  # two J make one, which is a whole number and needs no sign
    report["sets"] = {}
    for name, values in SETS.items():
        f = faults(values, firm, amounts, twice, others)
        report["sets"][name] = {"signs_valued": len(values), "faults": sum(map(len, f.values())), **{k: "; ".join(v) for k, v in f.items() if v},
                                 "solid_ranks_broken": len(faults(values, solid, [], [], [])["ranks_broken"])}
    report["order_of_each_set"] = {name: " ".join(sorted(values, key=lambda s: -values[s])) for name, values in SETS.items()}

    dice, tries, passed = random.Random(20261226), 100000, collections.Counter()
    hard = ("ranks_broken", "amounts_of_one_or_more", "doubled_though_the_double_has_a_sign")
    kinds = sorted(set(map(tuple, amounts)))
    fit = collections.defaultdict(collections.Counter)
    for _ in range(tries):
        values = {**USUAL, **dict(zip(("B", "D", "K", "H", "A", "L2"), dice.sample(DRAWN, 6)))}
        passed["solid_ranks"] += all(values[a] > values[b] for a, b in solid if a in values and b in values)
        if not all(values[a] > values[b] for a, b in firm if a in values and b in values):
            continue
        passed["ranks"] += 1
        f = faults(values, firm, kinds, twice, others)
        if not any(f[k] for k in hard):
            passed["and_amounts_and_doubles"] += 1
            if not any(f.values()):
                passed["and_the_undoubled"] += 1
                for s in ("B", "D", "K", "H", "A", "L2"):
                    fit[s][values[s]] += 1
    report["chance"] = {"tries": tries, **{k: passed[k] for k in ("solid_ranks", "ranks", "and_amounts_and_doubles", "and_the_undoubled")}}
    report["values_left_by_all_tests"] = {s: f"{len(c)} of {len(DRAWN)}, most often {', '.join(f'{v} ({n})' for v, n in c.most_common(4))}" for s, c in fit.items()}

    report["kh_7"] = shares()

    pool = NINE + RARE
    pass_rate = {}
    for six in itertools.combinations(pool, 6):
        pass_rate[six] = orders(frozenset(six), firm) / 720
    nine = [p for six, p in pass_rate.items() if set(six) <= set(NINE)]
    report["prediction"] = {"rows_of_six_from_the_nine": len(nine), "a_random_order_passes_at_most": round(max(nine), 4), "at_middle": round(statistics.median(nine), 4), "at_least": round(min(nine), 4),
                            "rows_with_rare_signs_too": len(pass_rate), "at_middle_with_them": round(statistics.median(pass_rate.values()), 4)}
    either = {six: (2 if any(a in six and b in six for a, b in solid) else 1) * orders(frozenset(six), solid) / 720 for six in itertools.combinations(NINE, 6)}
    report["prediction"]["solid_ranks_in_either_direction"] = {"best_row": " ".join(min(either, key=either.get)), "a_random_order_passes": round(min(either.values()), 4), "at_middle": round(statistics.median(either.values()), 4),
                                                              "rows_under_1_in_20": sum(p < 0.05 for p in either.values()), "rows_that_test_nothing": sum(p == 1 for p in either.values())}
    wl.write(".yidam/computed/fraction-ranks.yml", ["Written by .yidam/capabilities/fraction-ranks.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
