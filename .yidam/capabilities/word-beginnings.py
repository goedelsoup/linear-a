"""Does Linear A change the beginnings of its words more than Linear B does?

Younger, after Duhoux, calls Linear A heavily prefixed: 59 percent of the words Duhoux singled out,
against 12 percent in Linear B. How he singled them out is not known here, so this is a new count and
not a repeat of his. Signs are compared as signs. No sound value is used for Linear A or Linear B.
The rules were fixed before Linear A was counted, after trying several on the other languages. Counts
that ask for only two signs alike could not tell those apart, since such words mostly meet by accident:
  - words are whole and count once, by the rules of printed_words.linear_a and word_lists.linear_b;
  - two words change at the start if they are alike but for one sign, added or different, at the
    start, and share at least the three signs after it. The end is counted the same way in mirror;
  - among words that share the same rest, one is the base and each further one counts once;
  - the measure is the share of the changes that are at the start.
It is compared with samples of other languages. Each sample has the lengths of the Linear A words, and
as many words as it takes to find as many changes as Linear A has. Linear B is written in its own signs.
The others, from the Hittite archives, are spelled by syllables.py in open syllables. Hattic is known
for its prefixes, though it has endings too. Akkadian has both. Hurrian, Hittite, Luwian and the Greek of
Linear B mostly change their endings.
  linear_b_respelled  Linear B put through the same spelling, to show what the spelling itself does
The spelling is known to raise the share: all of Linear B has 0.245 in its own signs and 0.331 respelled.
So Hattic would probably have less than its 0.442 in signs like those of Linear A, and the mark against
Hattic is the weaker of the two.
Marks: Linear A changes beginnings more than Linear B if fewer than 1 in 20 samples of Linear B have as
large a share. It changes them less than Hattic if fewer than 1 in 20 samples of Hattic have as small a
one. If neither or both hold the count does not decide. `seen` says how often a language would pass the first mark.
Checks, by the same rules:
  tablets_only    words Younger's tables print, as nearly all of Linear B is on tablets
  agreed_signs    words whose signs all have a Linear B counterpart, as the Linear B list has
  no_formula      without the fixed words of the libation formula and their variants
  two_signs       up to two signs added or changed, the sign next to the shared rest telling them apart
  beyond_chance   two shared signs are enough, and what the same signs dealt out again by place would give
                  is taken off. Samples have as many words as Linear A. `lead` is starts less ends
  variety         how much less varied first signs are than last ones, in bits, in words of three signs or
                  more. A few common prefixes would make first signs less varied, but so would habits of
                  spelling. For Linear A this was roughly known before, from position-controls
Three checks were added after the first run, which found 6 changes at the start and 7 at the end:
  undoubted       words of agreed signs with no sign marked doubtful in one whole printing at least
  one_out         the first mark again with one change at the start left out, and with one at the end
  same_words      how many changes samples of Linear B have when they have as many words as Linear A, and
                  how many Linear A has when its own signs are dealt out again by place. The samples
                  are drawn for all its words, for those on tablets and for the undoubted ones
Run with `yidam run word-beginnings`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import math
import operator
import random
import re
import sys
from multiprocessing import Pool

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from formula_words import FORMS
from printed_words import linear_a, linear_a_in_agreed_signs, printed_whole
from syllables import languages, spell

DRAWS, SHUFFLES = 2000, 2000
OTHERS = ("hattic", "akkadian", "hurrian", "hittite", "luwian")


def _hold(lists):
    global LISTS
    LISTS = lists


def frames(words, start, rest=3, reach=1):
    """The shared rests, each with the signs that stand next to it: None is the rest as a word."""
    found = collections.defaultdict(lambda: collections.defaultdict(set))
    for w in words:
        for k in range(min(reach, len(w) - rest) + 1):
            if start:
                found[w[k:]][w[k - 1] if k else None].add(w)
            else:
                found[w[:len(w) - k]][w[len(w) - k] if k else None].add(w)
    return {r: signs for r, signs in found.items() if len(signs) > 1}


class Changes:
    """Counts the changes at the start and at the end while words are added.

    A rest with n signs beside it, where standing alone counts as one, has n - 1 changes, and a rest
    with one sign has none. So the changes are all the different pairs of a rest and what stands
    beside it, less all the different rests. The pairs are the words that are long enough, standing
    alone, and the words or parts of words one sign longer than a rest.
    """
    def __init__(self, rest=3, reach=1):
        self.rest, self.reach, self.alone = rest, reach, set()
        self.sides = [(slice(k - 1, None), slice(1, None)) for k in range(1, reach + 1)], [(slice(None, 1 - k or None), slice(None, -1)) for k in range(1, reach + 1)]
        self.longer, self.rests = (set(), set()), (set(), set())

    def add(self, words):
        self.alone.update(w for w in words if len(w) >= self.rest)
        for cuts, longer, rests in zip(self.sides, self.longer, self.rests):
            for k, (part, inner) in enumerate(cuts, 1):
                new = {w[part] for w in words if len(w) >= self.rest + k}
                longer |= new
                rests.update(map(operator.itemgetter(inner), new))
        return self

    def count(self):
        return tuple(len(longer) - len(rests - self.alone) for longer, rests in zip(self.longer, self.rests))


def changes(words, rest=3, reach=1):
    return Changes(rest, reach).add(words).count()


def bits(counts):
    n = sum(counts.values())
    return -math.fsum(c / n * math.log2(c / n) for c in counts.values())


def gap(words):
    long = [w for w in words if len(w) > 2]
    return bits(collections.Counter(w[-1] for w in long)) - bits(collections.Counter(w[0] for w in long))


def by_length(words):
    groups = collections.defaultdict(list)
    for w in sorted(words):
        if len(w) > 1:
            groups[min(len(w), 6)].append(w)
    return groups


def sample(groups, profile, factor):
    """Words with the lengths of `profile`, `factor` times as many. The groups are taken from the front."""
    return [w for n, k in sorted(profile.items()) for w in groups[n][:round(k * factor)]]


def same_changes(job):
    """The share at the start in one sample that has as many changes as asked for, and its size."""
    label, name, profile, wanted, reach = job
    rnd, factor, taken, found = random.Random(label), 0.5, collections.Counter(), Changes(3, reach)
    groups = {n: wl.front(ws, round(profile[n] * 6.2), rnd) for n, ws in LISTS[name].items()}  # more than the largest factor asks for
    while True:
        # a larger sample holds every smaller one, so only the new words are added
        for n, k in profile.items():
            found.add(groups[n][taken[n]:round(k * factor)])
            taken[n] = max(taken[n], round(k * factor))
        start, end = found.count()
        if start + end >= wanted or factor >= 6:
            return start / max(1, start + end), start + end
        factor += 0.1


def same_size(job):
    """(lead beyond chance, variety gap) of one sample as large as the Linear A list."""
    label, name, profile = job
    rnd = random.Random(label)
    words = sorted(sample({n: wl.front(ws, profile[n], rnd) for n, ws in LISTS[name].items()}, profile, 1))
    return beyond(words, rnd, 40)["lead"], gap(words)


def only_changes(job):
    label, name, profile = job
    rnd = random.Random(label)
    return changes(sample({n: wl.front(ws, profile[n], rnd) for n, ws in LISTS[name].items()}, profile, 1))


def beyond(words, rnd, times):
    deal = wl.dealer(words)
    here, dealt = changes(words, 2), [changes(wl.dealt_words(deal(rnd)), 2) for _ in range(times)]
    chance = [sum(d[i] for d in dealt) / times for i in (0, 1)]
    return {"start": here[0], "start_by_chance": round(chance[0], 1), "end": here[1], "end_by_chance": round(chance[1], 1),
            "lead": round(here[0] - chance[0] - here[1] + chance[1], 1)}


def quantiles(values):
    v = sorted(values)
    return {"low_5": round(v[len(v) // 20], 3), "middle": round(v[len(v) // 2], 3), "high_5": round(v[-len(v) // 20], 3)}


def compared(words, pool, label, reach=1, draws=DRAWS, names=("linear_b", "hattic")):
    """Linear A words against samples with as many changes, by the marks."""
    start, end = changes(words, 3, reach)
    if not start + end:
        return {"start": 0, "end": 0}
    share, profile = start / (start + end), collections.Counter(min(len(w), 6) for w in words if len(w) > 2)
    got = {n: pool.map(same_changes, [(f"{label} {n} {i}", n, profile, start + end, reach) for i in range(draws)], chunksize=50) for n in names}
    shares = {n: [s for s, _ in rows] for n, rows in got.items()}
    as_large = sum(s >= share - 1e-9 for s in shares["linear_b"]) / draws
    as_small = sum(s <= share + 1e-9 for s in shares["hattic"]) / draws
    # the smallest share that would pass the first mark
    mark = next((k / (start + end) for k in range(start + end + 1) if sum(s >= k / (start + end) - 1e-9 for s in shares["linear_b"]) < draws / 20), 1.01)
    more, less = as_large < 0.05, as_small < 0.05
    out = {"words": len(words), "start": start, "end": end, "share_at_start": round(share, 3),
           "linear_b_as_large": round(as_large, 4), "hattic_as_small": round(as_small, 4),
           "more_than_linear_b": more, "less_than_hattic": less, "passes_from": round(mark, 3)}
    for n in names:
        out[n] = {**quantiles(shares[n]), "seen": round(sum(s >= mark - 1e-9 for s in shares[n]) / draws, 3),
                  "short_of_changes": round(sum(k < start + end for _, k in got[n]) / draws, 3)}
    return out


def listed(words, start):
    show = lambda w: "-".join(w)
    return [" / ".join(show(w) for s in sorted(signs, key=str) for w in sorted(signs[s])) for _, signs in sorted(frames(words, start).items())]


def main():
    words = linear_a()
    text = lambda ws: {tuple(c + v for c, v in spell(w)) for w in ws}
    held, linear_b = languages(), sorted(wl.linear_b())
    lists = {"linear_b": linear_b, "linear_b_respelled": text("".join(w).replace("j", "y") for w in linear_b if not re.search(r"\d", "".join(w)))}
    lists.update({n: text(held[n]) for n in OTHERS})
    whole = {n: [w for w in ws if len(w) > 1] for n, ws in lists.items()}
    lists = {n: by_length(ws) for n, ws in lists.items()}
    on_tablets, fixed = printed_whole(tables_only=True), re.compile("|".join(FORMS.values()))
    parts = {"tablets_only": [w for w in words if w in on_tablets],
             "agreed_signs": [w for w in words if all(s.lower() in wl.VALUES for s in w)],
             "no_formula": [w for w in words if not fixed.match("-".join(w)) and "*301" not in w and ("SA", "SA", "RA") not in zip(w, w[1:], w[2:])]}
    sure = linear_a_in_agreed_signs()
    parts["undoubted"] = [w for w in words if sure.get(tuple(s.lower() for s in w), {}).get("undoubted")]
    profile = collections.Counter(min(len(w), 6) for w in words)
    start, end = changes(words)
    long = collections.Counter(min(len(w), 6) for w in words if len(w) > 2)
    with Pool(5, _hold, (lists,)) as pool:
        report = {"main": compared(words, pool, "main", names=tuple(lists))}
        report["whole_lists"] = {}
        for n, ws in whole.items():
            first, last = changes(ws)
            report["whole_lists"][n] = {"words": len(ws), "start": first, "end": last, "share_at_start": round(first / (first + last), 3)}
        report["checks"] = {k: compared(ws, pool, k, draws=1000) for k, ws in parts.items()}
        report["checks"]["two_signs"] = compared(words, pool, "two_signs", reach=2, draws=1000)
        fewer = pool.map(same_changes, [(f"one_out {i}", "linear_b", long, start + end - 1, 1) for i in range(DRAWS)], chunksize=50)
        report["checks"]["one_out"] = {f"{which}_left_out": round(sum(f >= k / (start + end - 1) - 1e-9 for f, _ in fewer) / DRAWS, 4)
                                       for which, k in (("start", start - 1), ("end", start))}
        report["same_words"] = {}
        for k, ws in (("all", words), ("tablets_only", parts["tablets_only"]), ("undoubted", parts["undoubted"])):
            lengths, (a, z) = collections.Counter(min(len(w), 6) for w in ws), changes(ws)
            seen = pool.map(only_changes, [(f"same {k} {i}", "linear_b", lengths) for i in range(DRAWS)], chunksize=50)
            rnd, deal = random.Random(k), wl.dealer(ws)
            dealt = [changes(wl.dealt_words(deal(rnd))) for _ in range(500)]
            report["same_words"][k] = {"start": a, "start_in_linear_b": round(sum(x for x, _ in seen) / DRAWS, 2), "start_by_chance": round(sum(x for x, _ in dealt) / 500, 2),
                                       "samples_with_as_many_at_start": round(sum(x >= a for x, _ in seen) / DRAWS, 4),
                                       "end": z, "end_in_linear_b": round(sum(y for _, y in seen) / DRAWS, 2), "end_by_chance": round(sum(y for _, y in dealt) / 500, 2),
                                       "samples_with_as_many_at_end": round(sum(y >= z for _, y in seen) / DRAWS, 4)}
        drawn = {n: pool.map(same_size, [(f"size {n} {i}", n, profile) for i in range(200)], chunksize=10) for n in lists}
    here = beyond(words, random.Random(1), SHUFFLES)
    report["beyond_chance"] = {**here, "samples_with_as_large_a_lead": {n: round(sum(l >= here["lead"] for l, _ in rows) / 200, 3) for n, rows in drawn.items()},
                               **{n: quantiles(l for l, _ in rows) for n, rows in drawn.items()}}
    mine = gap(words)
    report["variety"] = {"linear_a": round(mine, 3), "samples_with_as_large_a_gap": {n: round(sum(g >= mine for _, g in rows) / 200, 3) for n, rows in drawn.items()},
                         **{n: quantiles(g for _, g in rows) for n, rows in drawn.items()}}
    report["linear_a_changes"] = {"start": listed(words, True), "end": listed(words, False)}
    wl.write(".yidam/computed/word-beginnings.yml", ["Written by .yidam/capabilities/word-beginnings.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
