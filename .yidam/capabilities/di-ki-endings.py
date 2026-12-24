"""Compare written endings and three-sign openings. Run with yidam run di-ki-endings.

Count distinct spellings, including doubtful signs as in printed_words. A shared
opening requires at least one further sign on both words. Sample without
replacement, retaining real dependencies between signs, but ignoring length
beyond that minimum. These exploratory comparisons cannot identify morphemes.
"""
import json
import re
import sys
from collections import Counter
from itertools import chain, combinations, product
from math import comb
from pathlib import Path

sys.dont_write_bytecode = True
import word_lists as wl
from printed_words import linear_a, on_tablet, printed_whole, signs

TE, TU, DOUBLE = ("TE",), ("TU",), ("TE", "TE")
show = "-".join


def endings(stock):
    def bases(end):
        return {w[:-len(end)] for w in stock if len(w) > len(end) and w[-len(end):] == end}

    te, tu, double = map(bases, (TE, TU, DOUBLE))
    return {
        "types": len(stock),
        "final_TE_including_TE_TE": len(te),
        "final_TU": len(tu),
        "final_TE_TE": sorted(show(b + DOUBLE) for b in double),
        "bases_with_TE_and_TU": sorted(map(show, te & tu)),
        "bases_with_TE_and_TE_TE": sorted(map(show, te & double)),
        "bases_with_TU_and_TE_TE": sorted(map(show, tu & double)),
        "also_seen_bare": {show(e): sorted(map(show, bases(e) & stock)) for e in (TE, TU, DOUBLE)},
    }


def collision(pool, n):
    """Count subsets with no repeat by taking zero or one word per opening."""
    counts = [1] + [0] * n
    for size in Counter(w[:3] for w in pool).values():
        for i in range(n, 0, -1):
            counts[i] += size * counts[i - 1]
    total = comb(len(pool), n)
    return {"pool": len(pool), "draw": n, "subsets": total, "with_repeat": total - counts[n],
            "share": round((total - counts[n]) / total, 6)}


def matched_ja(pool, sample):
    """Enumerate JA words matching the observed lengths (a small pool)."""
    groups = [combinations(sorted(w for w in pool if len(w) == n), k)
              for n, k in sorted(Counter(map(len, sample)).items())]
    total = hits = 0
    for draw in product(*groups):
        total += 1
        hits += len({w[:3] for w in chain.from_iterable(draw)}) < len(sample)
    return {"subsets": total, "with_repeat": hits, "share": hits / total if total else None}


def comparison(pool, sample):
    eligible = sorted(w for w in sample if len(w) >= 4)
    pairs = [f"{show(a)} / {show(b)}" for a, b in combinations(eligible, 2) if a[:3] == b[:3]]
    ja_pool = [w for w in pool if w[0] == "JA"]
    ja_sample = [w for w in eligible if w[0] == "JA"]
    return {"pairs": pairs, "any_initial": collision(pool, len(eligible)),
            "JA_only": collision(ja_pool, len(ja_sample)),
            "JA_matching_lengths": matched_ja(ja_pool, ja_sample)}


def main():
    stock = set(linear_a())
    whole = printed_whole(tables_only=True)
    tablets, entries, sites = set(), set(), set()
    for r in json.loads(wl.source("pyaegean-linear-a-inscriptions")):
        if not on_tablet(r):
            continue
        for i, token in enumerate(r["words"]):
            w = signs(token)
            if w not in stock or w not in whole:
                continue
            tablets.add(w)
            following = r["words"][i + 1:i + 2]
            entry = bool(following and re.match(r"[\d¹²³⁴⁵⁶⁷⁸⁹]", following[0]))
            if entry:
                entries.add(w)
            if w[-1:] in (TE, TU):
                sites.add(f"{r['site']} {r['name']} {show(w)}" + (" before number" if entry else ""))

    # Use the committed slot inventory so that breaks and fixed words have the
    # same treatment as in the name test. Count the Petsofas family only once.
    report = Path(".yidam/computed/name-slot.yml").read_text(encoding="utf-8")
    first = report.split("first_word_after_the_opening:\n")[1].split("later_words_of_the_slot:")[0]
    slot = {signs(json.loads(line.strip()[2:]).split(": ")[1].split()[0]) for line in first.splitlines()}
    pk = signs("JA-DI-KI-TE-TE")
    if not slot <= stock or not any(w[:5] == pk for w in stock):
        raise ValueError("Check the slot inventory and Petsofas sequence against the word list")
    pool = [w for w in stock if len(w) >= 4]
    controls = [w for w in pool if w[:3] != pk[:3]]
    wl.write(".yidam/computed/di-ki-endings.yml", [
        "Written by yidam run di-ki-endings. Counts overlap. A bare base needs two signs.",
        "Tablet sites and following numbers come from pyaegean. Whole spelling checked by type only.",
        "Opening test: any repeat among distinct types of at least four signs, sampled without replacement.",
        "The extra Petsofas item assumes both a cut and a position. No A/JA merger.",
    ], {
        "whole_words": endings(stock), "tablet_or_bar": endings(tablets),
        "before_number": endings(entries), "tablet_candidates": sorted(sites),
        "after_opener": endings(slot), "slot_words": sorted(map(show, slot)),
        "observed_slot": comparison(pool, slot),
        "adding_Petsofas": comparison(pool, slot | {pk}),
        "adding_Petsofas_reference_excludes_JA_DI_KI": comparison(controls, slot | {pk}),
    })


if __name__ == "__main__":
    main()
