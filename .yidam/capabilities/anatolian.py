"""Does Linear A fit an Anatolian language better than it fits languages that are not Anatolian?

Finkelberg finds the grammar of an ancestor of Lycian in the libation formula, and Soldani, who also
favours Lycian, keeps one of her endings and adds two. Palmer took the libation word for a Luwian "my
lady". None of them says how often a language with no tie to Linear A would fit as well.
Luwian, Lycian, Palaic and Hittite are Anatolian. Hurrian, Hattic and Akkadian are not, and stand
beside them as controls. The words and the way they are spelled are in syllables.py.
The rules, fixed before any fit was counted, with only the sizes of the word lists known:
  claimed_endings  for each ending claimed, how many different words end with it on the inscriptions
                   held here that are not tablets or sealings, where the end of the word survives; and
                   how many of all the signs end as many words or more
  common_endings   how many of a language's ten commonest last syllables end a word on those same
                   inscriptions. Chance deals the syllables other values at random
  last_syllables   how much the last syllables of all whole Linear A words overlap with those of a
                   language, 1 being the same mix. Every list is cut to the same size, 250 words
                   drawn at random, 500 times over. `nearest` is how often a language comes first
  paired_endings   pairs of words of three syllables or more, alike but for the last, where both last
                   syllables are among the endings claimed. This is what inflexion should leave
                   behind. Chance deals the last syllables out again among the words
  power            the same count on samples of each language as large as the Linear A list, or as
                   the language allows: how often it finds the claimed endings at p < 0.05
  whole_words      Linear A words of three syllables or more spelled as a word of the language is.
                   Chance deals the signs out again, first with first, middle with middle, last with
                   last. Linear B stands beside the languages, since it is known to share words
  libation_word    how often a Linear A word of four signs has the consonants that begin some word of
                   the language, vowels ignored and ḫ left out if need be, as Palmer's match of
                   A-SA-SA-RA with Hittite išḫaššara- needs. Every list is cut to 250 words, 200 times
A Linear A word counts once however often it is written. A sign with no agreed value stays itself.
Three changes came after the first run. claimed_endings had taken e for i, which made -TE count as -TI, 15 words
where 6 have the sign. It now goes by the signs, with only d and t as one. The count of the same endings among
all whole words was added beside it, and so was samples_with_as_few under power, how often a sample has no more
pairs than Linear A has.
Run with `yidam run anatolian`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import functools
import glob
import random
import re
import sys
from multiprocessing import Pool

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from akkadian import of_sign
from printed_words import linear_a
from syllables import languages, spell

FINKELBERG = {"1 -TI, -DI, 3rd person present": "TI", "2 -KA, 1st person past": "KA", "3 -TA, -DA, 3rd person past": "TA",
              "5 -I, dative and locative": "I", "7 -JA, to him or her": "JA", "8 -NU, him or her": "NU"}
SOLDANI = {"-MI, 1st person present": "MI", "-SI, 2nd person present": "SI", "-TI, 3rd person present": "TI"}
SETS = {"finkelberg": ["Ti", "Ka", "Ta"], "soldani": ["Mi", "Si", "Ti"], "both": ["Ti", "Ka", "Ta", "Mi", "Si"]}
SIZE = 250


@functools.lru_cache(maxsize=None)
def value(sign):
    """The syllable of a Linear A sign as a string such as "Ti", or the sign itself."""
    v = of_sign(sign)
    return v[0].replace("D", "T") + v[1] if v else sign


@functools.lru_cache(maxsize=None)
def known(syllable):
    return bool(re.fullmatch("[KPTSRMNJW]?[aiu]", syllable))


def on_other_objects():
    """The different words, or ends of words, that survive on the inscriptions held that are not tablets."""
    ends = set()
    for path in sorted(glob.glob(".yidam/corpus/inscription/*-z?-*.yml")):
        with open(path, encoding="utf-8") as f:
            content = re.search(r'^  content: "(.*)"$', f.read(), re.M)
        if content:
            text = re.sub(r"-\s*/\s*-", "-", re.sub(r"\.? \[verified\]$", "", content[1])).replace("?", "")
            for token in re.split(r"[\s•/]+", re.sub(r"\[[^\]]*\]", "[ ]", text)):
                m = re.fullmatch(r"(.*?)((?:[A-Z]{1,3}\d?|\*\d+)(?:-(?:[A-Z]{1,3}\d?|\*\d+))*)\.?", token)
                if m and (m[1] or "-" in m[2]):
                    ends.add(tuple(m[2].split("-")))
    return sorted(ends)


def pairs(words, chosen=None):
    """Pairs of words alike but for the last syllable, both last syllables among those chosen."""
    stems = collections.defaultdict(set)
    for w in words:
        if chosen is None or w[-1] in chosen:
            stems[w[:-1]].add(w[-1])
    return sum(len(s) * (len(s) - 1) // 2 for s in stems.values())


def shared_stems(words):
    """The places in the list of the words that share a stem: no other word can be in a pair."""
    stems = collections.defaultdict(list)
    for i, w in enumerate(words):
        stems[w[:-1]].append(i)
    return [g for g in stems.values() if len(g) > 1]


def pairs_with(stems, ends, chosen=None):
    """`pairs` for words whose last syllables have been dealt out again as `ends`."""
    total = 0
    for g in stems:
        found = {ends[i] for i in g}
        n = len(found if chosen is None else found & chosen)
        total += n * (n - 1) // 2
    return total


def redealt_ends(words, rnd):
    ends = [w[-1] for w in words]
    wl.shuffle(ends, rnd)
    return ends


def power(job):
    """How often samples of a language show each set of claimed endings at p < 0.05."""
    name, words, size, linear = job
    rnd, size = random.Random(name), min(size, len(words))
    seen, counts, few = collections.Counter(), collections.Counter(), collections.Counter()
    sets = {label: set(chosen) for label, chosen in SETS.items()}
    for _ in range(100):
        sample = sorted(rnd.sample(words, size))
        dealt, stems = [redealt_ends(sample, rnd) for _ in range(100)], shared_stems(sample)
        for label, chosen in SETS.items():
            k = pairs(sample, chosen)
            counts[label] += k
            few[label] += k <= linear[label]
            seen[label] += (sum(pairs_with(stems, d, sets[label]) >= k for d in dealt) + 1) / 101 < 0.05
    return name, {"words": size, **{f"pairs_{s}": round(counts[s] / 100, 1) for s in SETS}, **{f"found_{s}": round(seen[s] / 100, 2) for s in SETS},
                  **{f"samples_with_as_few_{s}": round(few[s] / 100, 2) for s in SETS}}


def redealt_signs(words, rnd):
    return wl.dealt_words(wl.dealer(words)(rnd))


def whole_words(job):
    name, words, linear = job
    rnd, held, deal = random.Random(name), set(words), wl.dealer(linear)
    trials = [len(wl.dealt_words(deal(rnd)) & held) for _ in range(2000)]
    hits = sorted(set(linear) & held)
    return name, {"words": len(held), **wl.summary(len(hits), trials)}, ["-".join(h) for h in hits]


def bones(word):
    return "".join(s[0] for s in word if s[0].isupper())


def main():
    plain = languages()
    text = lambda rows: sorted({tuple(c + v for c, v in row) for row in rows if row})
    spelled = {n: text(spell(w) for w in ws) for n, ws in plain.items()}
    linear = sorted({tuple(value(s) for s in w) for w in linear_a()})
    others = [tuple(value(s) for s in w) for w in on_other_objects()]
    syllables = sorted({s for w in linear for s in w if known(s)})
    ends = collections.Counter(w[-1] for w in set(others))
    report = {"different_words": {n: len(ws) for n, ws in plain.items()}, "linear_a_words": len(linear),
              "words_or_ends_on_other_objects": len(set(others)), "syllables": len(syllables)}

    sign = lambda s: re.sub("^D(?=[AEIOU])", "T", s)
    here = collections.Counter(sign(w[-1]) for w in on_other_objects())
    everywhere = collections.Counter(sign(w[-1]) for w in linear_a())
    signs = {sign(s) for w in linear_a() for s in w}

    def standing(s):
        return {"words": here[s], "of_all": round(here[s] / sum(here.values()), 3), "of_all_whole_words": round(everywhere[s] / sum(everywhere.values()), 3),
                "signs_ending_as_many": sum(here[t] >= here[s] for t in signs), "of_signs": len(signs)}
    report["claimed_endings"] = {"finkelberg": {k: standing(s) for k, s in FINKELBERG.items()}, "soldani": {k: standing(s) for k, s in SOLDANI.items()}}

    rnd, section = random.Random(1), {}
    for n, ws in spelled.items():
        top = [s for s, _ in sorted(collections.Counter(w[-1] for w in ws if len(w) > 1).items(), key=lambda x: (-x[1], x[0]))[:10]]
        k = sum(bool(ends[s]) for s in top)
        section[n] = {**wl.summary(k, [sum(bool(ends[s]) for s in rnd.sample(syllables, 10)) for _ in range(2000)]), "ten": " ".join(top)}
    report["common_endings"] = section

    def mix(words):
        c = collections.Counter(w[-1] for w in words)
        return {s: v / len(words) for s, v in c.items()}
    overlap = lambda p, q: sum(min(v, q.get(s, 0)) for s, v in p.items())
    pools = {n: [w for w in ws if len(w) > 1] for n, ws in spelled.items()}
    ours = [w for w in linear if known(w[-1])]
    rnd, scores, first = random.Random(2), collections.defaultdict(list), collections.Counter()
    for _ in range(500):
        here = mix(rnd.choices(ours, k=SIZE))
        now = {n: overlap(here, mix(rnd.sample(p, SIZE) if len(p) >= SIZE else rnd.choices(p, k=SIZE))) for n, p in pools.items()}
        first[max(now, key=now.get)] += 1
        for n, v in now.items():
            scores[n].append(v)
    full, dealt = mix(ours), collections.defaultdict(list)
    whole = {n: mix(p) for n, p in pools.items()}
    for _ in range(2000):
        swapped = dict(zip(syllables, rnd.sample(syllables, len(syllables))))
        fake = {swapped[s]: v for s, v in full.items()}
        for n in pools:
            dealt[n].append(overlap(fake, whole[n]))
    report["last_syllables"] = {n: {"overlap": round(sum(scores[n]) / 500, 3), "low": round(sorted(scores[n])[12], 3), "high": round(sorted(scores[n])[487], 3),
                                    "nearest": round(first[n] / 500, 2), "with_values_traded": round(sum(dealt[n]) / 2000, 3),
                                    "p": round((sum(d >= overlap(full, whole[n]) for d in dealt[n]) + 1) / 2001, 4)} for n in pools}

    long_a, rnd = [w for w in linear if len(w) > 2], random.Random(3)
    shuffles, section = [redealt_ends(long_a, rnd) for _ in range(5000)], {}
    stems, own = shared_stems(long_a), [w[-1] for w in long_a]
    for label, chosen in {**SETS, "any_endings": None}.items():
        k = pairs(long_a, chosen)
        section[label] = wl.summary(k, [pairs_with(stems, s, chosen and set(chosen)) for s in shuffles])
        if chosen:
            tries = [pairs_with(stems, own, set(rnd.sample(syllables, len(chosen)))) for _ in range(5000)]
            section[label]["share_of_other_sets_with_as_many"] = round(sum(t >= k for t in tries) / 5000, 3)
    report["paired_endings"] = {"words": len(long_a), **section,
                                "the_pairs": sorted(" / ".join("-".join(w) for w in g) for g in
                                                    (sorted(x for x in long_a if x[:-1] == stem and x[-1] in SETS["both"]) for stem in {w[:-1] for w in long_a}) if len(g) > 1)}
    longs = {n: [w for w in ws if len(w) > 2] for n, ws in spelled.items()}
    agreed = [w for w in long_a if all(map(known, w))]
    linear_b = sorted({tuple(value(s.upper()) for s in w) for w in wl.linear_b()})
    with Pool(6) as pool:
        report["power"] = dict(pool.map(power, [(n, ws, len(long_a), {s: pairs(long_a, c) for s, c in SETS.items()}) for n, ws in longs.items()], chunksize=1))
        found = pool.map(whole_words, [(n, ws, agreed) for n, ws in {**longs, "linear_b": [w for w in linear_b if len(w) > 2]}.items()], chunksize=1)
    report["whole_words"] = {"linear_a_words": len(agreed), **{n: s for n, s, _ in found}}
    report["whole_words_found"] = {n: hits for n, _, hits in found if n != "hittite"}

    word, rnd, section = "SSR", random.Random(4), {}
    fours = [bones(w) for w in linear if len(w) == 4 and all(map(known, w))]
    for n, ws in plain.items():
        starts = [{bones([c + v for c, v in spell(w, drop)]) for drop in ("", "ḫ")} for w in ws if len(spell(w)) > 2]
        odds, own = [], 0
        for _ in range(200):
            sample = set().union(*rnd.sample(starts, min(SIZE, len(starts))))
            begins = {b[:i] for b in sample for i in range(1, len(b) + 1)}
            odds.append(sum(b in begins for b in fours) / len(fours))
            own += word in begins
        section[n] = {"words": min(SIZE, len(starts)), "odds_for_a_four_sign_word": round(sum(odds) / 200, 2), "samples_matching_a_sa_sa_ra": round(own / 200, 2),
                      "in_the_whole_list": any(b.startswith(word) for s in starts for b in s)}
    report["libation_word"] = section
    wl.write(".yidam/computed/anatolian.yml", ["Written by .yidam/capabilities/anatolian.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
