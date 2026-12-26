"""Does KU-RO give the sum of the entries before it, and what does KI-RO give?

Both were counted by hand on 24 December 2026, and the lists were sorted after their figures had been seen.
This counts them again by rules that treat every table alike. The rules were fixed before the script was
run, but not blind: the tables and the hand count had been read. So the control uses the same rules.
  tables    Younger's tables of numbers on his two text pages, one for each tablet. Where he prints a tablet
            again in his notes, with his own restorations, only the first table is used
  amount    a whole number and the fractions J, E and F, a half, a quarter and an eighth. Any other fraction
            has no agreed value, and an amount with one is unknown. Erased figures are left out. An amount is
            broken if a bracket stands in its cell, and doubtful if Younger underlines part of it
  entry     a line with an amount. A line that breaks off before its amount is a lost entry. One with no
            amount and no break is a heading. "supra mutila" and the like mean that entries are lost
  list      runs back from the total to the nearest of these that leaves two entries or more: a line ruled
            across the tablet, a heading with KI-RO, the top of the side, the top of the tablet. It never
            runs back past an earlier total, unless nothing stands between the two
  goods     a total that names goods sums the entries of those goods, told by the first sign of the
            commodity sign, if there are two or more. If not, it sums them all. Lines without a word after such a
            total are totals too if their goods are in two entries or more. If they are of the same goods as
            the total, as VINa+RA is after VINa on ZA 15, they are added to it
  whole     a sum with no lost entry, no unknown amount and nothing broken
  damaged   a sum with no lost entry or unknown amount, where an entry or the total is broken. The figures
            that show are added up, but more may have stood there. So a damaged sum that is further out may
            still fit, if the broken side is the smaller one, or cannot
The rest cannot be tested. A sum is exact, or within one unit, or further out.
  control   each ordinary entry is taken for a total by the same rules, and set against the entries before it
  any_start the same comparison with the start of the list left free: whether the entries just before the figure, two
            or more of them and as far back as one likes, ever add up to it exactly, for figures over ten
  chance    how often as many sums would come out if totals matched as often as ordinary entries do
  ki_ro     what stands beside each KI-RO, and three things noticed by hand: on HT 118 entry and KI make a multiple
            of five, on HT 34 the first of three amounts is the sum of the next two, and on HT 30+77 the goods listed
            before KI-RO come again after it with smaller amounts
Run with `yidam run list-sums`. Nothing in it is random.
"""
import collections
import html
import itertools
import math
import re
import sys
from fractions import Fraction

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl

KNOWN = {"J": Fraction(1, 2), "E": Fraction(1, 4), "F": Fraction(1, 8)}
HEAD = re.compile(r"(?<![A-Z])([A-Z]{2,5}(?:\(\?\))? ?<?\d+[A-Za-z]*>?(?:\s?\[?\+\]?\s?\d+[a-z]*)*)(?: \(300ppi image\))?,? (?:\d-sided )?[^()\d]{0,45}?\(?(?:page\??\) )?(?:tablet|bar|lame|label)")
Amount = collections.namedtuple("Amount", "whole parts broken doubtful")
Item = collections.namedtuple("Item", "row column goods amount word")


def plain(cell):
    cell = re.sub(r"<(/?)u\b[^>]*>", lambda m: "}" if m[1] else "{", cell, flags=re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", cell))).strip()


def bare(text):
    return re.sub(r"[{}]", "", text).strip()


def amount(*cells):
    """The amount in a number cell and its fraction cell, or None if there is none."""
    raw = " ".join(cells)
    text = bare(raw)
    number = re.search(r"\d+", text)
    parts = re.findall(r"[A-Z]\d?", re.sub(r"vacat|vest\.?|vestigia", "", re.sub(r"\d+", " ", text, count=1)))
    if not number and not parts:
        return None
    return Amount(int(number[0]) if number else 0, tuple(sorted(parts)), bool(re.search(r"[\[\]]", text)), "{" in raw or "}" in raw)


def value(a):
    """The amount as a number, or None if it has a fraction of no agreed value."""
    return a.whole + sum(KNOWN[p] for p in a.parts) if all(p in KNOWN for p in a.parts) else None


def goods(text):
    """The first sign of a commodity sign."""
    text = re.sub(r"\*?\{?\*\d+\}?\s*$", "", text) if re.search(r"[A-Z].*\{\*", text) else text
    found = re.search(r"\*?[A-Za-z0-9]+(?:-RO)?", bare(text).replace("•", " "))
    return found[0] if found else ""


def tables():
    """(tablet, rows), a row being (side, word, items, marks) with marks among ruled, lost and heading."""
    for page in ("younger-ht-texts", "younger-other-texts"):
        text, end = wl.source(page).replace("&nbsp;", " "), 0
        for t in re.finditer(r"<TABLE\b.*?</TABLE>", text, re.S | re.I):
            heads = HEAD.findall(plain(text[end:t.start()]).replace("{", "").replace("}", ""))
            end, columns, rows, side = t.end(), None, [], ""
            for line in re.split(r"<TR\b[^>]*>", t[0], flags=re.I)[1:]:
                cells = "\t".join(plain(c) for c in re.split(r"<T[DH]\b[^>]*>", line, flags=re.I)[1:])
                # What is erased goes, even where the erasure runs over several cells.
                cells = [c.strip() for c in re.sub(r"\[\{?\[.*?\]\}?\]", lambda m: "\t" * m[0].count("\t"), cells).split("\t")]
                if "statement" in cells:
                    names = [c.strip('"').replace(" ", "") for c in cells]
                    columns = []
                    for i, n in enumerate(names):
                        if n in ("number", "no."):
                            label = max((j for j in range(i) if names[j] in ("logogram", "logo", "owed", "deficit")), default=None)
                            columns.append((label, i, i + 1 if i + 1 < len(names) and names[i + 1] in ("fraction", "fractions") else None))
                        elif n == "owed?":
                            columns.append((i, i, None))
                    where = names.index("statement")
                    continue
                if not columns:
                    continue
                joined = " ".join(cells)
                if "____" in joined:
                    rows.append((side, "", [], {"ruled"}))
                    continue
                if re.search(r"mutila|desunt", joined):
                    rows.append((side, "", [], {"lost"}))
                    continue
                cells += [""] * (max(len(names), where + 1) - len(cells))
                turn = re.match(r"([a-d])\.", cells[0])
                side = turn[1] if turn and names[0] == "side.line" else side
                word, items = bare(cells[where]).strip(" •"), []
                for c, (label, i, f) in enumerate(columns):
                    number, sign = cells[i], cells[label] if label is not None else ""
                    if label == i:  # HT 118 writes KI and the figure in one cell
                        sign, number = ("KI", number.replace("KI", "")) if "KI" in number else ("", "")
                    a = amount(number, cells[f] if f else "")
                    if a:
                        items.append(Item(len(rows), c, goods(sign), a, word))
                marks, shown = set(), " ".join(re.sub(r"\[[•?\s]*\]", "", bare(c)) for c in cells[1:])
                if not items and ("[" in shown or "vest" in shown) and "vacat" not in shown:
                    marks.add("lost")
                if not items and "KI-RO" in re.split(r"[ •\[\]]+", word):
                    marks.add("heading")
                rows.append((side, word, items, marks))
            if columns and heads:
                yield re.sub(r"\s", " ", heads[-1]), rows


def is_total(word):
    return bool(re.search(r"(?<![A-Z0-9-])KU-RO(?![A-Z0-9-])", word))


def stretch(rows, at, totals):
    """The rows of the list that ends at row `at`."""
    earlier = [t for t in totals if t < at]
    if earlier and at in totals and not any(rows[i][2] or "lost" in rows[i][3] for i in range(max(earlier) + 1, at)):
        return stretch(rows, max(earlier), totals)  # two totals with nothing between them share a list
    floor = max(earlier) + 1 if earlier else 0
    starts = {floor}
    for i in range(floor, at):
        if rows[i][3] & {"ruled", "heading"}:
            starts.add(i + 1)
        if i and rows[i][0] != rows[i - 1][0]:
            starts.add(i)
    if at and rows[at][0] != rows[at - 1][0]:
        starts.add(at)
    for s in sorted(starts, reverse=True):
        if sum(bool(rows[i][2]) or "lost" in rows[i][3] for i in range(s, at) if i not in totals) >= 2:
            return range(s, at)
    return range(floor, at)


def judge(rows, span, totals, total, extra=()):
    """How a total compares with the entries of its list."""
    entries = [x for i in span if i not in totals for x in rows[i][2]]
    same = [x for x in entries if total.goods and x.goods == total.goods]
    used = same if len(same) >= 2 else [x for x in entries if x.column == total.column]
    figures = [total.amount, *(x.amount for x in extra)]
    lost = any("lost" in rows[i][3] for i in span)
    amounts = [x.amount for x in used] + figures
    out = {"entries": len(used), "doubtful": any(a.doubtful for a in amounts), "broken": any(a.broken for a in amounts)}
    if len(used) < 2 or lost or any(value(a) is None for a in amounts):
        return {**out, "state": "untestable", "why": "entries lost" if lost else "fewer than two entries" if len(used) < 2 else "a fraction of unknown value"}
    short = [any(a.broken for a in amounts[:len(used)]), any(a.broken for a in figures)]
    adds, says = sum(value(x.amount) for x in used), sum(map(value, figures))
    return {**out, "state": "damaged" if out["broken"] else "whole", "adds": adds, "says": says, "off": abs(adds - says), "may_fit": short[adds > says]}


def free(rows, at, totals, total):
    """Whether some run of two or more entries that ends at row `at` adds up to the total, and None if none can be read."""
    n, adds, wanted = 0, 0, value(total.amount)
    for i in range(at - 1, -1, -1):
        if i in totals or "lost" in rows[i][3]:
            break
        for x in reversed(rows[i][2]):
            if x.goods == total.goods if total.goods else x.column == total.column:
                if x.amount.broken or value(x.amount) is None:
                    return False if n >= 2 else None
                n, adds = n + 1, adds + value(x.amount)
                if n >= 2 and adds == wanted:
                    return True
    return False if n >= 2 else None


def grade(off):
    return "exact" if off == 0 else "within_one" if off <= 1 else "further_out"


def tally(sums):
    found = collections.Counter(grade(s["off"]) for s in sums)
    return {"sums": len(sums), **{k: found[k] for k in ("exact", "within_one", "further_out")}}


def show(x):
    return str(int(x)) if x == int(x) else str(float(x))


def at_least(k, n, rate):
    return sum(math.comb(n, i) * rate ** i * (1 - rate) ** (n - i) for i in range(k, n + 1))


def less(a, b):
    """Whether amount a is certainly smaller than b, each unknown fraction being more than 0 and less than 1."""
    gap = collections.Counter(b.parts)
    gap.subtract(a.parts)
    low = b.whole - a.whole + sum(c for c in gap.values() if c < 0)
    return low >= 0 and bool(b.whole - a.whole or any(gap.values()))


def written(a):
    return " ".join(([str(a.whole)] if a.whole else []) + list(a.parts)) + (" broken" if a.broken else "")


def main():
    done, sums, plain_entries, runs, ki, grand, occurrences = set(), [], [], [], [], [], 0
    anywhere = {"totals": [], "others": []}
    for name, rows in tables():
        if name in done:
            continue
        done.add(name)
        totals = {i for i, r in enumerate(rows) if is_total(r[1])}
        occurrences += len(totals)
        extras = collections.defaultdict(list)
        for t in sorted(totals):  # lines without a word that go on with the total
            span, named = stretch(rows, t, totals), [x.goods for x in rows[t][2] if x.goods]
            entries = collections.Counter(x.goods for i in span if i not in totals for x in rows[i][2])
            for i in itertools.takewhile(lambda i: named and i < len(rows) and not rows[i][1] and rows[i][2], itertools.count(t + 1)):
                if all(x.goods in named or entries[x.goods] >= 2 for x in rows[i][2]):
                    extras[t] += rows[i][2]
        below = {x.row for xs in extras.values() for x in xs}
        for t in sorted(totals):
            span = stretch(rows, t, totals)
            own = list(rows[t][2])
            last = {}
            for i in range(t):  # a column whose goods are named once, higher up
                last.update({x.column: x.goods for x in rows[i][2] if x.goods})
            own = [x if x.goods or not x.column else x._replace(goods=last.get(x.column, "")) for x in own]
            if not own:
                sums.append({"where": f"{name} {rows[t][0]}".strip(), "state": "untestable", "why": "the total is lost"})
            for x in own:
                if not x.amount.broken and (value(x.amount) or 0) > 10:
                    anywhere["totals"].append(free(rows, t, totals, x))
                more = [e for e in extras[t] if e.goods == x.goods]
                sums.append({"where": f"{name} {rows[t][0]} {x.goods}".strip().replace("  ", " "), **judge(rows, span, totals, x, more)})
            for x in extras[t]:
                if all(x.goods != o.goods for o in own):
                    sums.append({"where": f"{name} {x.goods}", **judge(rows, span, totals, x)})
        for i, r in enumerate(rows):
            first = next((x for x in r[2] if x.column == 0), None)
            if first and i not in totals | below and "PO-TO-KU-RO" not in r[1] and "KI-RO" not in r[1]:
                s = judge(rows, stretch(rows, i, totals), totals, first._replace(goods=""))
                if not first.amount.broken and (value(first.amount) or 0) > 10:
                    anywhere["others"].append(free(rows, i, totals, first._replace(goods="")))
                if s["state"] == "whole":
                    plain_entries.append(s)
            if "PO-TO-KU-RO" in r[1]:
                before = [value(rows[t][2][0].amount) for t in sorted(totals) if t < i and rows[t][2]]
                grand.append(f"{name}: {written(r[2][0].amount)}; the totals before it add to {show(sum(before)) if before else 'nothing, as there are none'}")
        firsts = [(i, next((x.amount for x in r[2] if x.column == 0), None)) for i, r in enumerate(rows)]
        for (i, a), (j, b), (k, c) in zip(firsts, firsts[1:], firsts[2:]):
            if a and b and c and not any(x.broken or x.parts for x in (a, b, c)) and not {i, j, k} & totals:
                runs.append((name, "KI-RO" in rows[k][1], a.whole, b.whole, c.whole))
        for i, r in enumerate(rows):
            has = "KI-RO" in re.split(r"[ •\[\]]+", r[1]) or any(x.goods in ("KI-RO", "KI") and x.column for x in r[2])
            if has:
                ki.append((name, i, rows))
    report = {"tablets": len(done), "ku_ro": occurrences, "figures": len(sums)}
    whole, damaged = ([s for s in sums if s["state"] == k] for k in ("whole", "damaged"))
    big = [s for s in whole if s["adds"] > 10]
    report["whole"] = tally(whole)
    report["whole_and_nothing_doubtful"] = tally([s for s in whole if not s["doubtful"]])
    report["whole_over_ten"] = tally(big)
    report["damaged"] = {**tally(damaged), "of_those_cannot_fit": sum(s["off"] > 1 and not s["may_fit"] for s in damaged)}
    line = lambda s: f"{s['where']}: {s['entries']} entries add to {show(s['adds'])}, the total has {show(s['says'])}, {grade(s['off']).replace('_', ' ')}{(', may fit' if s['may_fit'] else ', cannot fit') if s['state'] == 'damaged' and s['off'] > 1 else ''}{', doubtful' if s['doubtful'] else ''}"
    report["the_whole_sums"], report["the_damaged_sums"] = [line(s) for s in whole], [line(s) for s in damaged]
    report["untestable"] = [f"{s['where']}: {s['why']}" for s in sums if s["state"] == "untestable"]
    control = [s for s in plain_entries if s["adds"] > 10]
    report["control"] = {"all": tally(plain_entries), "over_ten": tally(control)}
    odds = {}
    for k, kinds in (("exact", ("exact",)), ("within_one", ("exact", "within_one"))):
        rate = (sum(grade(s["off"]) in kinds for s in control) + 1) / (len(control) + 1)
        hits = sum(grade(s["off"]) in kinds for s in big)
        odds[k] = {"of_the_totals": hits, "expected": round(rate * len(big), 2), "p": float(f"{at_least(hits, len(big), rate):.1e}")}
    report["chance"] = odds
    report["any_start"] = {f"{k}_{what}": sum(x is not None if what == "tried" else bool(x) for x in v) for k, v in anywhere.items() for what in ("tried", "exact")}
    report["po_to_ku_ro"] = grand

    beside, fives = [], []
    for name, i, rows in ki:
        items = [f"{x.goods + ' ' if x.goods else ''}{written(x.amount)}" for x in rows[i][2]]
        beside.append(f"{name} {rows[i][0]}: {rows[i][1] or 'no word'}, {'; '.join(items) or 'no amount'}")
        if name == "HT 118" and not is_total(rows[i][1]):
            entry, owed = (next(x.amount.whole for x in rows[i][2] if bool(x.column) == c) for c in (False, True))
            fives.append((entry, owed))
    report["ki_ro"] = {"tablets": len({n for n, _, _ in ki}), "beside_it": beside}
    chance = math.prod(Fraction(sum((e + k) % 5 == 0 for k in range(1, e + 1)), e) for e, _ in fives)
    report["ki_ro"]["ht_118_fives"] = {"pairs": ", ".join(f"{e} and {k}" for e, k in fives), "make_a_multiple_of_five": sum((e + k) % 5 == 0 for e, k in fives), "one_time_in": int(1 / chance)}
    others = [r for r in runs if not r[1] and r[2] > 10]
    report["ki_ro"]["runs_of_three"] = {"with_ki_ro_last": sum(r[1] for r in runs), "of_those_first_is_the_sum": sum(r[1] and r[2] == r[3] + r[4] for r in runs),
                                        "others_over_ten": len(others), "of_those_first_is_the_sum_too": sum(r[2] == r[3] + r[4] for r in others)}
    twice = []
    for name, i, rows in ki:
        if name.replace(" ", "") == "HT30+77":
            before, after = ([x for r in part for x in r[2] if x.goods] for part in (rows[:i], rows[i:]))
            for x in after:
                old = [b for b in before if b.goods == x.goods]
                twice += [f"{x.goods}: {written(b.amount)} before, {written(x.amount)} after, {'smaller' if less(x.amount, b.amount) else 'not smaller'}" for b in old] or [f"{x.goods}: no amount before"]
    report["ki_ro"]["ht_30_77_goods"] = twice
    wl.write(".yidam/computed/list-sums.yml", ["Written by .yidam/capabilities/list-sums.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
