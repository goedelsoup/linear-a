"""Which results of this corpus still stand once it is allowed for how many tests were made?

No new count of any text is made here. The figures are read from the results of the other calculators. The rules were
fixed and committed before this script was first run, but they are not blind: every figure had been seen. So they
leave as little to choose as they can:
  question  one row of QUESTIONS below for each thing a calculator was made to ask. A check, a control and a
            count added after a first run are not questions. Fraction signs J, E and F, KI-RO, PO-TO-KU-RO and DU-PU2-RE
            have no row, since no chance was or could be worked out for them
  figure    the comparison the calculator calls its main one. If it names none, the one for whole words of three signs or
            more, spelled exactly, or by consonants where the match is with a cuneiform word. If two figures
            answer one question, the greater, which is the weaker for the claim
  asked     the claim was made elsewhere or on other grounds, and the count was then made to test it
  noticed   the pattern was first seen in the very texts it was counted in, by this corpus or by others
Marks for the questions that were asked, all at 1 in 20 over the whole set:
  holm      the chance of even one false find among all of them is under 1 in 20. It holds however the tests hang together,
            and several rest on the same matches with Knossos
  share     of the finds, under 1 in 20 should be false, by Benjamini and Yekutieli, which also holds for tests that hang together
  room      how many tests of this strength could be made before one false find in 20 sets is reached: 0.05 over the figure
A noticed pattern cannot be put right by the number of tests made, since what was not noticed was not counted. It is asked to
stand when its figure is multiplied by the number of different whole words, 544, as if any one of them might
have been noticed instead. That is harsh, and a pattern that fails may still be real.
Three more views, none of which can make a result stand:
  every_figure      holm's first step with every figure printed by all calculators, checks and controls included
  by_hypothesis     for each hypothesis the smallest of its asked figures times how many it has, and holm over hypotheses
  few_or_many       how many asked figures are under 1 in 20 beside how many luck would give, for all, and for the tests of a
                    particular language alone. Luck gives at most that many, since counts move in steps
And what a failure is worth. `reach` is how often the test would have passed if the claim were true, as its calculator measured it
in the case named. A test with a mark of 1 in 20 that fails makes the claim less likely by (1 - reach) / 0.95: near 1
says nothing, and near 0 speaks strongly against it. That is worth only as much as the case named is like the claim.
One question was added on 26 December 2026, after the first run with 37: the names by the lexicon, from knossos-labels.py.
Five rows were added on 27 December 2026, from a-prefix.py and te-or-ti.py. Their figures had been seen, so where each row goes was
decided by the words above and written down before the run:
  A- in broken words, and the three tests of te-or-ti.py, are asked. The broken words are not the ones A- was noticed in, and that
  -TI is a variant of -TE was claimed by Valerio. That E and I swap in general is no part of his claim, so it stands by itself
  A- beside Linear B is noticed, since it counts the three pairs that raised the question. It has the greater of its two shares
  The swap of TE and TI has no reach here. The one its calculator prints supposes that both spellings survive, which it says itself
It could be told beforehand that `every_figure` would lose the words shared with Linear B. Their figure is the least that 10,000
shuffles can give, and the mark falls below that once more than 500 figures are printed. That is the limit of the shuffles
Run with `yidam run weigh-together`, or by hand from the repository root. Nothing in it is random.
"""
import glob
import os
import re

import word_lists as wl

MARK = 0.05
WORDS = 544
HERE = ".yidam/computed/"
# name, hypothesis, asked or noticed, a particular language or not, file, places of the figure, reach (case, place) or None
QUESTIONS = [
    ("lists add up to KU-RO", "ku-ro-total", "asked", False, "list-sums", ["chance/exact/p", "chance/within_one/p"], None),
    ("words spelled as in Linear B", "linear-b-values-carry-over", "asked", False, "shared-words",
     ["tests/three_or_more_signs/spelled_the_same/similar_values/p", "tests/three_or_more_signs/spelled_the_same/redealt/p"], None),
    ("the value DA", "linear-b-values-carry-over", "asked", False, "d-series", ["whole/shuffle/da/own_at_least_three over whole/shuffle/da/trials"], None),
    ("the value DI", "linear-b-values-carry-over", "asked", False, "d-series", ["whole/shuffle/di/own_at_least_one over whole/shuffle/di/trials"], None),
    ("Cretan place names", "linear-b-values-carry-over", "asked", False, "place-names",
     ["bennet/words_fitting_exact/made_up_words/p", "bennet/words_fitting_exact/other_names/p"], None),
    ("listed words that recur are people", "listed-words-are-people", "asked", False, "knossos-words",
     ["main/kinds/people/p_chance_matches", "main/kinds/people/p_words_of_the_lengths"], ("three in four are people", "main/power/three_in_four_people")),
    ("listed words that recur are names to scholars", "listed-words-are-people", "asked", False, "knossos-labels",
     ["main/kinds/people/p_chance_matches", "main/kinds/people/p_words_of_the_lengths"], ("three in four are people", "main/power/three_in_four_people")),
    ("listed words begin as names do", "listed-words-are-people", "asked", False, "name-endings", ["main/first/p"], ("half are names", "power/half/first")),
    ("listed words end as names do", "listed-words-are-people", "asked", False, "name-endings", ["main/last/p"], ("half are names", "power/half/last")),
    ("words counted as 1 are people, spelled whole", "listed-words-are-people", "asked", False, "one-lists", ["whole/main/p"],
     ("three in four among them", "whole/power/three_in_four_among_ones")),
    ("words counted as 1 are people, last vowel free", "listed-words-are-people", "asked", False, "one-lists", ["last_vowel_free/main/p"],
     ("three in four among them", "last_vowel_free/power/three_in_four_among_ones")),
    ("signs keep to places in the word", None, "asked", False, "position-controls",
     ["whole_shuffled/sign_position_information/at_least_as_extreme over trials_per_control"], None),
    ("beginnings change more than in Linear B", "affiliation-unclassified", "asked", False, "word-beginnings", ["main/linear_b_as_large"], None),
    ("the other fraction signs", "other-fraction-values", "asked", False, "fraction-ranks", ["chance/and_the_undoubled over chance/tries"], None),
    ("headings begin otherwise", "headings-are-another-kind-of-word", "asked", False, "headings", ["main/first/p"], ("Linear B lists", "control/first_passes")),
    ("headings end otherwise", "headings-are-another-kind-of-word", "asked", False, "headings", ["main/last/p"], ("Linear B lists", "control/last_passes")),
    ("headings are longer or shorter", "headings-are-another-kind-of-word", "asked", False, "headings", ["main/length/p"],
     ("Linear B lists", "control/length_passes")),
    ("headings are seldom entries", "headings-are-another-kind-of-word", "asked", False, "headings", ["main/recur/p"],
     ("Linear B lists", "recur_control/passes_with_fewer")),
    ("headings end in TE or TI", "te-and-ti-mark-from", "asked", False, "headings", ["main/te_headings/p"], ("1 in 10 of them", "te_power/1_in_10")),
    ("entries of one list end alike", "te-and-ti-mark-from", "asked", False, "same-endings", ["pairs/p"], ("1 in 20 of the lists", "power/1_in_20/passes")),
    ("A- in words not counted before", "initial-a-is-a-prefix", "asked", False, "a-prefix", ["fresh/a_pairs/p"],
     ("as often as in the whole words", "fresh/reach/found")),
    ("words swap TE and TI", "te-and-ti-mark-from", "asked", False, "te-or-ti", ["swap/p"], None),
    ("TE and TI go by place", "te-and-ti-mark-from", "asked", False, "te-or-ti", ["place/p"], None),
    ("words swap E and I at the end", None, "asked", False, "te-or-ti", ["vowel/p"], ("Linear B by tablets", "reach/vowel_in_linear_b/passes")),
    ("the second word of the formula on tablets", "formula-second-word-is-a-name", "asked", False, "name-slot", ["tests/first_word/tablet_words/exact/p"], None),
    ("Luwian words", "affiliation-anatolian", "asked", True, "anatolian", ["whole_words/luwian/p"], None),
    ("Lycian words", "affiliation-anatolian", "asked", True, "anatolian", ["whole_words/lycian/p"], None),
    ("Luwian last syllables", "affiliation-anatolian", "asked", True, "anatolian", ["common_endings/luwian/p"], None),
    ("Lycian last syllables", "affiliation-anatolian", "asked", True, "anatolian", ["common_endings/lycian/p"], None),
    ("Finkelberg's verb endings", "affiliation-anatolian", "asked", True, "anatolian", ["paired_endings/finkelberg/p"],
     ("Luwian", "power/luwian/found_finkelberg")),
    ("Soldani's verb endings", "affiliation-anatolian", "asked", True, "anatolian", ["paired_endings/soldani/p"], ("Luwian", "power/luwian/found_soldani")),
    ("Luwian syllables in fresh words", "affiliation-anatolian", "asked", True, "luwian-syllables", ["repeat/p"], ("Luwian", "samples/luwian/pass_both")),
    ("names of the Hittite archives", "listed-names-are-anatolian", "asked", True, "personal-names", ["whole_names/persons/p"], None),
    ("names of Lycia in Lycian, whole", "listed-names-are-anatolian", "asked", True, "lycian-names", ["main/whole/p"], ("all are such names", "power/all/whole")),
    ("names of Lycia in Lycian, stem", "listed-names-are-anatolian", "asked", True, "lycian-names", ["main/stem/p"], ("all are such names", "power/all/stem")),
    ("names of Lycia in Lycian, stretches", "listed-names-are-anatolian", "asked", True, "lycian-names", ["main/stretches/p"],
     ("all are such names", "power/all/stretches")),
    ("names of Lycia in Greek, whole", "listed-names-are-anatolian", "asked", True, "lycian-greek-names", ["main/whole/p"],
     ("half are such names", "mixed/half/whole")),
    ("names of Lycia in Greek, stem", "listed-names-are-anatolian", "asked", True, "lycian-greek-names", ["main/stem/p"],
     ("half are such names", "mixed/half/stem")),
    ("vessel names of HT 31", "affiliation-semitic", "asked", True, "vessel-names",
     ["vessel_words/consonants/made_up_words/p", "vessel_words/consonants/other_words/p"], None),
    ("KU-RO and a word for all", "ku-ro-semitic-cognate", "asked", True, "all-words", ["other_families/consonants/chance"], None),
    ("Gordon's verb in the formula", "libation-word-is-a-verb", "asked", True, "libation-verb", ["main/chance"], None),
    ("few words stand with 1 and with more", "ku-pa3-na-tu-is-a-plural", "asked", True, "plural", ["both_numbers/p_as_few"], None),
    ("KU-PA3-NU and KU-PA3-NA-TU", "ku-pa3-na-tu-is-a-plural", "noticed", True, "plural", ["pairs/u_atu/p"], None),
    ("KU-NI-SU and emmer", "ku-ni-su-is-emmer", "noticed", True, "grain-word", ["cereals/consonants/beside_the_grain_sign/p_one_or_more"], None),
    ("DI-KI-TE and Dikte", "di-ki-te-is-dikte", "noticed", False, "place-names",
     ["palaikastro_and_petsofas/chance_that_one_or_more_fits_dikte/like_dikte",
      "palaikastro_and_petsofas/chance_that_one_or_more_fits_any_of_bennet/like_dikte"], None),
    ("-RE and -RU for -ro", "re-and-ru-answer-to-linear-b-ro", "noticed", False, "re-ru-endings",
     ["tests/allowing_for_the_choice/best_two_endings_for_one_linear_b_sign/p"], None),
    ("J- as a prefix", "initial-j-is-a-prefix", "noticed", False, "j-prefix", ["tests/three_or_more_signs/*/j_pairs/p"], None),
    ("I- as a prefix", "initial-j-is-a-prefix", "noticed", False, "i-prefix", ["tests/on_three_or_more_signs/*/i_pairs/p"], None),
    ("A- as a prefix, beside Linear B", "initial-a-is-a-prefix", "noticed", False, "a-prefix",
     ["ordinary/linear_b/lists_with_a_sign_as_often", "ordinary/linear_b_by_tablets/lists_with_a_sign_as_often"], None),
    ("words with and without TE or TI", "te-and-ti-mark-from", "noticed", False, "headings", ["te_pairs/p"], None),
    ("a list with all entries alike, HT 104", "te-and-ti-mark-from", "noticed", False, "same-endings", ["alike/p"], None),
    ("one order of the formula", None, "noticed", False, "formula-order", ["whole_words_only/fixed_order/chance_that_one_order_fits"], None),
]


def leaves(text):
    """Every number of a report by its place, as (place, number). It reads what word_lists.write writes, and no other YAML."""
    stack = []
    for line in text.split("\n"):
        if not line.strip() or line.lstrip().startswith(("#", "- ")):
            continue
        m = re.match(r'( *)("[^"]*"|[^:]+): ?(.*)$', line)
        if not m:
            continue
        depth, key, rest = len(m[1]) // 2, m[2].strip('"'), m[3]
        stack = stack[:depth] + [key]
        rest = re.sub(r'"(?:[^"\\]|\\.)*"', '""', rest)
        if rest.startswith("{"):
            for k, v in re.findall(r"([^{},:]+): (-?[\d.]+(?:e-?\d+)?)(?=[,}])", rest):
                yield "/".join(stack + [k.strip()]), float(v)
        elif re.fullmatch(r"-?[\d.]+(?:e-?\d+)?", rest):
            yield "/".join(stack), float(rest)


def find(table, place):
    """The one number at a place. A star stands for any one step or none, and the place must then be the only one."""
    if place in table:
        return table[place]
    pattern = "(?:[^/]+/)?".join(re.escape(x) for x in place.split("*/"))
    found = [v for k, v in table.items() if re.fullmatch(pattern, k)]
    if len(found) != 1:
        raise SystemExit(f"weigh-together: {place} is found {len(found)} times")
    return found[0]


def figure(table, place):
    """A chance as printed, or one worked out from a count: with shuffles the text itself counts as one of them."""
    if " over " not in place:
        return find(table, place)
    seen, tries = (find(table, x) for x in place.split(" over "))
    return (seen + 1) / (tries + 1)


def holm(ps, mark=MARK):
    """For each figure its corrected value, and it stands if that is no more than the mark."""
    order, out, worst = sorted(range(len(ps)), key=lambda i: ps[i]), [0] * len(ps), 0
    for rank, i in enumerate(order):
        worst = max(worst, min(1, ps[i] * (len(ps) - rank)))
        out[i] = worst
    return out


def share(ps):
    """Benjamini and Yekutieli: the corrected value of each figure."""
    n, best = len(ps), 1
    total = sum(1 / k for k in range(1, n + 1))
    out = [0] * n
    for rank, i in reversed(list(enumerate(sorted(range(n), key=lambda i: ps[i]), 1))):
        best = min(best, ps[i] * n * total / rank)
        out[i] = best
    return out


def short(x):
    return float(f"{x:.3g}")


def main():
    tables, printed = {}, 0
    for path in sorted(glob.glob(HERE + "*.yml")):
        name = os.path.basename(path)[:-4]
        if name != "weigh-together":
            tables[name] = dict(leaves(open(path, encoding="utf-8").read()))
            printed += sum(k.split("/")[-1] == "p" or k.split("/")[-1].startswith("p_") for k in tables[name])
    rows = [dict(name=q[0], hyp=q[1], kind=q[2], language=q[3], file=q[4], p=max(figure(tables[q[4]], x) for x in q[5]),
                 reach=q[6] and (q[6][0], find(tables[q[4]], q[6][1]))) for q in QUESTIONS]
    asked, noticed = ([r for r in rows if r["kind"] == k] for k in ("asked", "noticed"))
    ps = [r["p"] for r in asked]
    for r, h, s in zip(asked, holm(ps), share(ps)):
        r.update(holm=h, share=s)
    by = {}
    for r in asked:
        by.setdefault(r["hyp"] or r["name"], []).append(r["p"])
    least = {k: min(1, min(v) * len(v)) for k, v in by.items()}
    whole = dict(zip(least, holm(list(least.values()))))

    def few(rs):
        return {"questions": len(rs), "under_1_in_20": sum(r["p"] < MARK for r in rs), "luck_gives": short(len(rs) * MARK)}

    lang = [r for r in asked if r["language"]]
    report = {
        "calculators": len(tables), "figures_printed": printed, "asked": len(asked), "noticed": len(noticed),
        "asked_questions": {r["name"]: {"p": short(r["p"]), "holm": short(r["holm"]), "share": short(r["share"]), "room": int(MARK / r["p"] + 1e-9),
                                        "stands": r["holm"] <= MARK, "stands_by_share": r["share"] <= MARK, "from": r["file"]}
                            for r in sorted(asked, key=lambda r: r["p"])},
        "noticed_patterns": {r["name"]: {"p": short(r["p"]), "times_544": short(min(1, r["p"] * WORDS)), "stands": r["p"] * WORDS <= MARK, "from": r["file"]}
                             for r in sorted(noticed, key=lambda r: r["p"])},
        "every_figure": {"mark": short(MARK / printed), "stand": ", ".join(r["name"] for r in sorted(asked, key=lambda r: r["p"]) if r["p"] <= MARK / printed)},
        "by_hypothesis": {k: {"tests": len(by[k]), "smallest_times_tests": short(least[k]), "holm": short(whole[k]), "stands": whole[k] <= MARK}
                          for k in sorted(whole, key=lambda k: least[k])},
        "few_or_many": {"all": few(asked), "a_particular_language": few(lang), "the_rest": few([r for r in asked if not r["language"]])},
        "what_a_failure_is_worth": {r["name"]: {"case": r["reach"][0], "reach": r["reach"][1], "factor": short((1 - r["reach"][1]) / (1 - MARK))}
                                    for r in sorted(asked, key=lambda r: -(r["reach"] or (0, 0))[1]) if r["reach"] and r["p"] >= MARK},
    }
    wl.write(".yidam/computed/weigh-together.yml", ["Written by .yidam/capabilities/weigh-together.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
