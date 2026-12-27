"""How often does chance give a list where every entry ends in the same sign, as all three of HT 104 end in TI?

HT 104 lists DA-KU-SE-NE-TI, I-DU-TI and PA-DA-SU-TI, and nothing else but the total. Younger takes -TI as an ending,
"from". He also notes at each of the three that TI could be a sign for a commodity, standing by itself.
No sound value is used here: a sign is only told from other signs.
The rules, fixed and committed before the script was first run:
  words      as in headings.py: two signs or more, whole in Younger's tables, a doubtful sign allowed, no KU-RO or KI-RO
  entry      a word directly before a number
  list       the different entries of one side of a tablet, if there are three or more
  alike      how many lists have only entries that end in one and the same sign. This is what was noticed on HT 104, so
             the count was sure to be 1 at least. It says how surprising the tablet is, and no more than that
  pairs      how many pairs of entries of one list end in the same sign, all lists together, with HT 104 left out.
             This is the fresh test: if endings follow the kind of list, other lists should show it too
  chance     deals the words out again among the lists of the same site, each list keeping its size and never holding
             a word twice
             There are two tests, both one way, so each passes at p < 0.025
  of_three   the chance that three different words drawn from the lists of Haghia Triada end alike, and that they
             end in TI
  power      how often `pairs` would pass if 1 in 20, 1 in 10 or 1 in 5 of the lists had one ending put on all entries
  control    the same tests on Linear B, all its lists of three entries or more, and samples of as many as Linear A has
Two checks are fixed with the rules:
  either_end   how often chance gives a list alike in its last signs or in its first, since that would have been
               noticed as well
  ti_alone     where TI stands by itself on tablets, directly before a number or not, which is what the other reading
               of HT 104 needs
Added after the first run, in which `alike` had p 0.0132 and `pairs` had 31 against 20.7, p 0.0148. The list of the pairs
showed that some are one pair of words on two or three lists, and some are two forms of one word, as TA-NA-TE and
A-TA-NA-TE on ZA 10. Neither says anything of an ending with a use. These checks can take the result back, not add to it:
  each_once    `pairs`, but the same two words count once, on however many lists they stand together
  not_akin     `pairs`, but two words that agree in their last two signs do not count
  both         the two together
  no_ti        `both`, without pairs in TI, since some of these may be the commodity sign
  haghia_triada  `both`, on the lists of Haghia Triada alone
  first_signs  `both`, but for the first signs of words. If these agree as much, it is not a matter of endings
What was known before: HT 104, and that 22 of 255 entries end in TE or TI, from headings.py. That KU-PA3-NU and
KU-PA3-NA-TU share lists was known. No other list had been looked at for its endings.
Run with `yidam run same-endings`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import json
import math
import random
import sys

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from headings import BROKEN, NUMBER, SUMS, linear_b_lists, read, spelled, whole_words
from printed_words import on_tablet

SHUFFLES, SAMPLES, SAMPLE_SHUFFLES, CHECK_SHUFFLES = 20000, 100, 400, 10000
MARK, NOTICED = 0.025, "HT104"


def kept(found):
    """(site, name, words) for each list of three different entries or more, in a fixed order."""
    return [(*where, sorted(ws)) for where, ws in sorted(found.items()) if len(ws) > 2]


def linear_a():
    whole, found, alone = whole_words(), collections.defaultdict(set), []
    for r in json.loads(wl.source("pyaegean-linear-a-inscriptions")):
        if not on_tablet(r):
            continue
        line = [t for t in r["words"] if t not in ("\U00010101", "—")]
        _, entries = read(line, NUMBER.match, lambda t: BROKEN in t or "[" in t, spelled, lambda t: t == "TE", False)
        found[r["site"], r["name"]] |= {w for w in entries if w in whole and w not in SUMS}
        for i, t in enumerate(line):
            if t == "TI":
                after = line[i + 1] if i + 1 < len(line) else ""
                before = line[i - 1] if i else ""
                alone.append((r["name"], bool(NUMBER.match(after)), bool(before and spelled(before))))
    return kept(found), alone


def linear_b():
    found = collections.defaultdict(set)
    for t in linear_b_lists()[1]:
        found[t.where].add(t.word)
    return kept(found)


def dealer(lists):
    """A function that deals the words out again within each site, no word twice in a list."""
    sites = collections.defaultdict(list)
    for site, _, ws in lists:
        sites[site].append(ws)
    plan = []
    for site in sorted(sites):
        slots = [i for i, ws in enumerate(sites[site]) for _ in ws]
        plan.append(([w for ws in sites[site] for w in ws], slots, len(sites[site])))

    def deal(rnd):
        out = []
        for words, slots, n in plan:
            words = words[:]
            wl.shuffle(words, rnd)
            held = [set() for _ in range(n)]
            for k, i in enumerate(slots):
                there, tries = held[i], 0
                while words[k] in there and k + 1 < len(words) and tries < 50:
                    j = rnd.randrange(k + 1, len(words))
                    words[k], words[j], tries = words[j], words[k], tries + 1
                there.add(words[k])
            out += held
        return out
    return deal


def alike(lists, at=-1):
    return sum(len({w[at] for w in ws}) == 1 for ws in lists)


def pairs(lists):
    ends = [[w[-1] for w in ws] for ws in lists]
    return sum(n * (n - 1) // 2 for e in ends if len(set(e)) < len(e) for n in collections.Counter(e).values() if n > 1)


def once(lists, at=-1, akin=True, leave=()):
    """Different pairs of words that stand on one list and agree in the sign at one end, but not in the sign next to it."""
    found, by = set(), -2 if at else 1
    for ws in lists:
        groups = collections.defaultdict(list)
        for w in ws:
            groups[w[at]].append(w)
        for sign, g in groups.items():
            if len(g) > 1 and sign not in leave:
                found |= {(a, b) for a in g for b in g if a < b and (akin or a[by] != b[by])}
    return len(found)


def not_akin(lists):
    return sum(once([ws], akin=False) for ws in lists)


def pairs_checks(lists):
    both = lambda ls: once(ls, akin=False)
    here = [x for x in lists if x[0] == "Haghia Triada"]
    plan = {"each_once": (lists, once), "not_akin": (lists, not_akin), "both": (lists, both), "no_ti": (lists, lambda ls: once(ls, akin=False, leave={"TI"})),
            "haghia_triada": (here, both), "first_signs": (lists, lambda ls: once(ls, at=0, akin=False))}
    out = {}
    for i, (name, (ls, count)) in enumerate(plan.items()):
        out[name] = tested(ls, count, random.Random(31 + i), CHECK_SHUFFLES)
        del out[name]["passes"]
    return out


def tested(lists, count, rnd, shuffles):
    deal = dealer(lists)
    out = wl.summary(count([ws for *_, ws in lists]), [count(deal(rnd)) for _ in range(shuffles)])
    return {**out, "passes": out["p"] < MARK}


def of_three(lists):
    """Three different words drawn from the entries of Haghia Triada, exactly."""
    words = {w for site, _, ws in lists if site == "Haghia Triada" for w in ws}
    ends, every = collections.Counter(w[-1] for w in words), math.comb(len(words), 3)
    share = lambda n: round(math.comb(n, 3) / every, 6)
    return {"words": len(words), "end_alike": round(sum(math.comb(n, 3) for n in ends.values()) / every, 5), "end_in_ti": share(ends["TI"]),
            "words_in_ti": ends["TI"], "commonest": ", ".join(f"{s} {n}" for s, n in sorted(ends.items(), key=lambda x: (-x[1], x[0]))[:6])}


def power(lists, seed):
    rnd, out = random.Random(seed), {}
    stock = [w[-1] for *_, ws in lists for w in ws]
    for share in (20, 10, 5):
        passed, n = 0, max(1, round(len(lists) / share))
        for _ in range(SAMPLES):
            deal, chosen = dealer(lists)(rnd), set(rnd.sample(range(len(lists)), n))
            order = [site for site in sorted({x[0] for x in lists}) for x in lists if x[0] == site]
            made = []
            for i, (site, ws) in enumerate(zip(order, deal)):
                sign = rnd.choice(stock)
                made.append((site, i, sorted({(*w[:-1], sign) for w in ws} if i in chosen else ws)))
            passed += tested(made, pairs, rnd, SAMPLE_SHUFFLES)["passes"]
        out[f"1_in_{share}"] = {"lists": n, "passes": passed / SAMPLES}
    return out


def control(size, seed):
    lists, rnd, passed = linear_b(), random.Random(seed), collections.Counter()
    for _ in range(SAMPLES):
        some = rnd.sample(lists, size)
        for name, count in (("alike", alike), ("pairs", pairs)):
            passed[name] += tested(some, count, rnd, SAMPLE_SHUFFLES)["passes"]
    whole = {name: tested(lists, count, random.Random(seed + 1), 1000) for name, count in (("alike", alike), ("pairs", pairs))}
    return {"lists": len(lists), "entries": sum(len(ws) for *_, ws in lists), "sample_size": size, "samples_passing_alike": passed["alike"] / SAMPLES,
            "samples_passing_pairs": passed["pairs"] / SAMPLES, "whole_alike": whole["alike"], "whole_pairs": whole["pairs"]}


def main():
    lists, alone = linear_a()
    others = [x for x in lists if x[1] != NOTICED]
    ends = lambda ws: ", ".join("-".join(w) for w in ws)
    single = lambda ws: len({w[-1] for w in ws}) == 1
    seen = collections.Counter()
    for _, name, ws in others:
        for s, n in collections.Counter(w[-1] for w in ws).items():
            seen[s] += n * (n - 1) // 2
    either = lambda ls: sum(len({w[-1] for w in ws}) == 1 or len({w[0] for w in ws}) == 1 for ws in ls)
    sizes = collections.Counter(len(ws) for *_, ws in lists)
    report = {
        "lists": len(lists), "entries": sum(len(ws) for *_, ws in lists), "sites": ", ".join(f"{s} {n}" for s, n in sorted(collections.Counter(x[0] for x in lists).items())),
        "sizes": ", ".join(f"{n} entries: {k}" for n, k in sorted(sizes.items())),
        "alike": tested(lists, alike, random.Random(1), SHUFFLES),
        "pairs": tested(others, pairs, random.Random(2), SHUFFLES),
        "pairs_checks": pairs_checks(others),
        "of_three": of_three(lists),
        "power": power(others, 11),
        "control": control(len(lists), 21),
        "either_end": tested(lists, either, random.Random(3), SHUFFLES),
        "ti_alone": {"times": len(alone), "before_a_number": sum(n for _, n, _ in alone), "between_word_and_number": sum(n and w for _, n, w in alone),
                     "where": ", ".join(f"{t}{' word+' if w else ' '}TI{'+number' if n else ''}" for t, n, w in alone)},
        "alike_lists": [f"{name}: {ends(ws)}" for _, name, ws in lists if single(ws)],
        "pairs_by_sign": ", ".join(f"{s} {n}" for s, n in sorted(seen.items(), key=lambda x: (-x[1], x[0])) if n),
        "pairs_in": [f"{name}: {ends(sorted(ws, key=lambda w: w[::-1]))}" for _, name, ws in others if len({w[-1] for w in ws}) < len(ws)],
    }
    wl.write(".yidam/computed/same-endings.yml", ["Written by .yidam/capabilities/same-endings.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
