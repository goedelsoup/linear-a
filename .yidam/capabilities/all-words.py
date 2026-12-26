"""How easily does KU-RO match a Semitic word for "all" by accident?

KU-RO marks a total. Gordon and Pope compare it with the Semitic root kl, "all" (Akkadian kalu and
kullatu, Hebrew kol). The question is how often a word for "all" would sound like KU-RO in languages
that have nothing to do with it.
The rules were fixed before any word for "all" in the lists was looked at, except the three above,
which the proposal gives. The script was tried out on the words for "water":
  - a word sounds like KU-RO if its consonants are one k-like sound and then one r-like sound, none
    left over, and it does not begin with a vowel, since Linear A has signs for those;
  - k, g and q (plain, aspirated, ejective, long or rounded) are k-like. l and every r are r-like. A
    glottal stop and the Semitic ayin are passed over. Every other sound counts as a consonant, h too.
    A final -n may be missing. The same consonant twice with no vowel between counts once;
  - consonants: vowels are ignored, as the comparison with kalu needs;
  - first_vowel: the vowel after the k-like sound is u or o as well;
  - loose: one more consonant may follow at the end, whatever it is, and h-like sounds and c count as
    k-like too. It is a check on how much hangs on the rules.
Chance is measured in three ways:
  other_families     the words for "all" of every language family in Lexibank but Afro-Asiatic, which
                     Semitic belongs to. A language matches if any of its words for "all" does. The share
                     of a family is that of its languages, and every family counts the same. Languages
                     with no family count as one each. eurasia_and_africa keeps to those two areas, by
                     language, and every_or_whole adds the words for "every, each" and "whole"
  other_meanings     the words of the Semitic languages for the other meanings in the same list
  other_linear_a     words of two signs, made up from the first and last signs of real ones, and the
                     real ones themselves: how many match some Semitic word for "all". The words are
                     tried by both grades against Akkadian alone (every word the scribes' lists gloss as
                     "all", "total" and the like, whose feminine -t may be missing) and against the
                     Semitic list
The share of Semitic languages that match says how likely a match is if the proposal is right. That
share divided by the chance is how far a match should move an opinion: `weight`.
tries: the odds that at least one of so many unrelated families would match, since many languages
have been tried on Linear A.
Pass mark: a likeness is called more than chance if other_families gives under 1 in 20, by consonants.
Two checks were added after the first run:
  without_likely_loans  leaves out Brahui, Zarma and Kazakh, spoken by Muslim peoples, whose word looks
                        like Arabic kull. Which words are loans is a judgement made here by eye
  one_root              how many two-sign words have the consonants of KU-RO itself, so would find kalu
Run with `yidam run all-words`. Nothing is random, so the same sources give the same figures.
"""
import collections
import csv
import hashlib
import io
import os
import re
import sys
import unicodedata
import zipfile

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import akkadian as ak
import word_lists as wl
from printed_words import linear_a

MEANING, WIDER = "all", {"all", "whole", "everyeach"}
KITCHEN = "1_all"
GLOSSES = {"all", "all (of it)", "entirety", "the totality", "total", "totality", "sum", "everything"}
PLAIN = {"k": "K", "g": "K", "ɡ": "K", "q": "K", "ɢ": "K"}
PLAIN.update({c: "R" for c in "lrɾɹɽɭʎʟɺɻʀ"})
PLAIN.update({c: "P" for c in "pbɓfvɸβ"})
PLAIN.update({c: "T" for c in "tʈθ"})
PLAIN.update({c: "D" for c in "dɖðɗ"})
PLAIN.update({c: "S" for c in "szʃʒʂʐɕʑ"})
PLAIN.update({"m": "M", "ɱ": "M", "n": "N", "ɲ": "N", "ŋ": "N", "ɳ": "N", "ɴ": "N", "j": "J", "w": "W"})
AFFRICATE = re.compile("^[tdʈɖ]͡?[szʃʒʂʐɕʑ]")
DOUBLE = ("kp", "gb", "ɡb", "ŋm")  # one sound made in two places
BREATHY = set("hɦħxɣχʁcɟç")
LIKELY_LOANS = {"Brahui", "Zarma", "Kazakh"}
VOWELS = set("aeiouyæɐɑɒɔəɘɛɜɞɤɨɪɵøœɯʉʊʌʏᵻ")
ROUND = set("uoʊɔʉ")
SILENT = set("ʔʕ")


def files(entry):
    """The files a catalog entry records, each checked against its sha256."""
    with open(f".yidam/catalog/{entry}.md", encoding="utf-8") as f:
        digests = re.findall(r"sha256: ([0-9a-f]{64})", f.read())
    for digest in digests:
        path = os.path.expanduser(f"~/.cache/yidam/vault/sha256/{digest[:2]}/{digest}")
        if not os.path.isfile(path):
            raise SystemExit(f"{entry} is not in the local cache; run `yidam catalog fetch {entry}` first")
        with open(path, "rb") as f:
            data = f.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise SystemExit(f"{entry}: the cached bytes are not the ones the catalog records")
        yield data


def sounds(segments, loose=False):
    """A word as classes: V or U (u, o) for a vowel, a letter for a consonant, ? for any other."""
    out = []
    for token in segments.split():
        token = unicodedata.normalize("NFD", token.split("/")[-1]).lstrip("ⁿᵐᵑˀʰʷʲˈˌ")
        if not token or not token[0].isalpha() or unicodedata.category(token[0]) == "Lm":
            continue  # a tone, a boundary or a mark
        c = token[0]
        if c in SILENT:
            out.append("'")
        elif c in VOWELS:
            out.append("U" if c in ROUND else "V")
        elif token.startswith(DOUBLE):
            out.append("?")
        elif AFFRICATE.match(token):
            out.append("S")
        elif loose and c in BREATHY:
            out.append("K")
        else:
            out.append(PLAIN.get(c, "?"))
    return "".join(out)


def bones(shape):
    """(begins with a vowel, consonants, whether the first vowel after the first consonant is u or o)."""
    shape = shape.lstrip("'") if shape.startswith("'") else shape
    shape = shape.replace("'", "")
    shape = re.sub(r"([^VU])\1+", r"\1", shape)
    after = re.search(r"[^VU]([VU])", shape)
    return shape[:1] in ("V", "U"), re.sub("[VU]", "", shape), bool(after) and after[1] == "U"


def like(segments, grade):
    """Whether a word sounds like KU-RO."""
    vowel_first, stem, rounded = bones(sounds(segments, grade == "loose"))
    if vowel_first:
        return False
    if grade == "loose":
        return bool(re.fullmatch("KR.?", stem))
    return stem in ("KR", "KRN") and (grade == "consonants" or rounded)


def lexibank():
    """family -> language -> {meaning: [segments]} and the areas, for the meanings wanted."""
    forms, languages = files("lexibank-analysed")
    known = {r["ID"]: r for r in csv.DictReader(io.StringIO(languages.decode("utf-8")))}
    words, area = collections.defaultdict(lambda: collections.defaultdict(list)), {}
    with zipfile.ZipFile(io.BytesIO(forms)).open("forms.csv") as f:
        rows = csv.reader(io.TextIOWrapper(f, encoding="utf-8", newline=""))
        head = next(rows)
        lang, mean, seg, form = (head.index(c) for c in ("Language_ID", "Parameter_ID", "Segments", "Form"))
        for r in rows:
            if r[mean] in WIDER | {MEANING} and r[seg]:
                v = known[r[lang]]
                if v["Family"] in ("Pidgin", "Bookkeeping", "Afro-Asiatic") or not v["Glottocode"]:
                    continue
                key = (v["Family"] or v["Glottocode"], v["Glottocode"])
                words[key][r[mean]].append((r[seg], r[form], v["Name"]))
                area[key] = v["Macroarea"]
    return words, area


def by_family(words, meanings, grade, keep=lambda key: True):
    """The mean over families of the share of languages with a match, and the counts behind it."""
    shares = collections.defaultdict(list)
    for key, said in words.items():
        entries = [w for m in meanings for w in said.get(m, [])]
        if entries and keep(key):
            shares[key[0]].append(any(like(s, grade) for s, _, _ in entries))
    p = sum(sum(v) / len(v) for v in shares.values()) / len(shares)
    return p, {"chance": round(p, 4), "families": len(shares), "families_with_a_match": sum(any(v) for v in shares.values()),
               "languages": sum(map(len, shares.values())), "languages_matching": sum(map(sum, shares.values()))}


def kitchen():
    """language -> meaning -> [(segments, form)] of the Semitic lists."""
    words = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in csv.DictReader(io.StringIO(next(files("kitchen-semitic")).decode("utf-8"))):
        if r["Segments"]:
            words[r["Language_ID"]][r["Parameter_ID"]].append((r["Segments"], r["Form"]))
    return words


def sign_shape(sign):
    """A Linear A sign as (consonant class, whether its vowel is u or o), or None if its value is not agreed."""
    part = ak.of_sign(sign)
    return part and (part[0], part[1] == "u")


def word_bones(pair):
    (c1, u1), (c2, u2) = pair
    if not c1:
        return True, c2, u2
    return False, c1 + c2, u1


def akkadian_bones(word):
    """The ways an Akkadian dictionary word may be written: a feminine -t may be missing, and a final -n."""
    first = re.sub("[ʾʿʔ'’]", "", unicodedata.normalize("NFD", word.lower()))[:1]
    return {(first in "aeiou", stem, vowel == "u") for stem, vowel in ak.forms(word)}


def main():
    words, area = lexibank()
    semitic = kitchen()
    report = {"sources": {"languages_outside_afro_asiatic": len(words), "semitic_languages": len(semitic)}}
    chance = {}
    for grade in ("consonants", "first_vowel", "loose"):
        chance[grade], row = by_family(words, {MEANING}, grade)
        near = by_family(words, {MEANING}, grade, lambda k: area[k] in ("Eurasia", "Africa"))[1]
        wide = by_family(words, WIDER, grade)[1]
        report.setdefault("other_families", {})[grade] = row
        report.setdefault("eurasia_and_africa", {})[grade] = near
        report.setdefault("every_or_whole", {})[grade] = wide
    lent = {key for key, m in words.items() if any(w[2] in LIKELY_LOANS for ws in m.values() for w in ws)}
    for label, near in (("everywhere", {"Eurasia", "Africa", "Papunesia", "Australia", "North America", "South America"}), ("eurasia_and_africa", {"Eurasia", "Africa"})):
        report.setdefault("without_likely_loans", {})[label] = by_family(words, {MEANING}, "consonants", lambda k: k not in lent and area[k] in near)[1]
    for grade, p in chance.items():
        report.setdefault("tries", {})[grade] = {f"families_{n}": round(1 - (1 - p) ** n, 3) for n in (1, 3, 5, 10, 20)}
    said = {name: m[KITCHEN] for name, m in semitic.items() if m.get(KITCHEN)}
    old = [n for n in ("Akkadian", "Ugaritic", "Hebrew", "Aramaic") if n in said]
    for grade, p in chance.items():
        hits = sorted(n for n, ws in said.items() if any(like(s, grade) for s, _ in ws))
        other = [any(like(s, grade) for s, _ in ws) for m in semitic.values() for c, ws in m.items() if c != KITCHEN]
        q = sum(other) / len(other)
        report.setdefault("semitic_all", {})[grade] = {
            "languages": len(said), "matching": len(hits), "share": round(len(hits) / len(said), 3),
            "of_the_four_oldest": sum(n in hits for n in old), "weight": round(len(hits) / len(said) / p, 1) if p else None}
        report.setdefault("other_meanings", {})[grade] = {"words": len(other), "matching": sum(other), "chance": round(q, 4)}
    # How many two-sign words of Linear A would find some Semitic "all".
    stock = [w for w in linear_a() if len(w) == 2 and all(map(sign_shape, w))]
    first, last = (collections.Counter(sign_shape(w[i]) for w in stock) for i in (0, 1))
    glossed = sorted({e["cf"] for e in ak.glossary(ak.archive(), "akk") if e["gw"].lower() in GLOSSES})
    pools = {"akkadian": {b for w in glossed for b in akkadian_bones(w)}}
    pools["semitic_list"] = set()
    for ws in said.values():
        for s, _ in ws:
            v, stem, r = bones(sounds(s))
            pools["semitic_list"] |= {(v, stem, r)} | ({(v, stem[:-1], r)} if stem.endswith("N") else set())
    for label, pool in pools.items():
        for grade in ("consonants", "first_vowel"):
            cut = (lambda b: b[:2]) if grade == "consonants" else (lambda b: b)
            good = {cut(b) for b in pool if b[1]}
            made = sum(n * m for a, n in first.items() for b, m in last.items() if cut(word_bones((a, b))) in good) / len(stock) ** 2
            real = [w for w in stock if w != ("KU", "RO")]
            hit = [w for w in real if cut(word_bones(tuple(map(sign_shape, w)))) in good]
            report.setdefault("other_linear_a", {}).setdefault(label, {})[grade] = {
                "made_up_words": round(made, 4), "real_words": len(real), "real_words_matching": len(hit), "share": round(len(hit) / len(real), 4)}
    kr = [w for w in stock if word_bones(tuple(map(sign_shape, w)))[:2] == (False, "KR")]
    report["other_linear_a"]["one_root"] = {
        "made_up_words": round(sum(n * m for a, n in first.items() for b, m in last.items() if word_bones((a, b))[:2] == (False, "KR")) / len(stock) ** 2, 4),
        "real_words": len(stock) - 1, "real_words_matching": len(kr) - 1, "which": ", ".join("-".join(w) for w in kr)}
    report["akkadian_words_glossed_as_all_or_total"] = glossed
    report["semitic_words_for_all"] = [f"{n}: {', '.join(f for _, f in ws)}{' *' if any(like(s, 'consonants') for s, _ in ws) else ''}" for n, ws in sorted(said.items())]
    seen = collections.defaultdict(set)
    for (family, _), m in words.items():
        for s, form, name in m.get(MEANING, []):
            if like(s, "consonants"):
                seen[family].add(f"{name} {form}")
    report["other_families_matching"] = [f"{fam}: {'; '.join(sorted(v)[:4])}{f' and {len(v) - 4} more' if len(v) > 4 else ''}" for fam, v in sorted(seen.items())]
    wl.write(".yidam/computed/all-words.yml", ["Written by .yidam/capabilities/all-words.py, which states the rules. Do not edit.",
                                               "A star marks a Semitic language whose word for \"all\" sounds like KU-RO by its consonants."], report)


if __name__ == "__main__":
    main()
