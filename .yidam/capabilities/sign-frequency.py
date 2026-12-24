"""How often each sign occurs across attested sign-sequence nodes, by position.

Reads `.yidam/corpus/sign-sequence/*.yml` and `.yidam/corpus/sign/*.yml`.
Each sign token in `properties.transliteration` is classified as:
  initial  index 0 of the sequence
  medial   strictly between index 0 and the last index
  final    the last index of the sequence (for length >= 2)
A single-sign sequence, if ever added, is counted as `initial` only and never double-counted.

Caveat: this reflects the curated `sign-sequence` nodes in the corpus, not the full published
Linear A corpus. Tokens missing a corresponding node in `.yidam/corpus/sign/` are reported under
`missing_from_sign_inventory`.

Run with `yidam run sign-frequency`, or by hand from the repository root.
"""
import collections
import sys

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from sign_sequences import load_sequences, load_signs, yaml_key


def main():
    signs = load_signs()
    sequences = load_sequences()

    counts = collections.defaultdict(lambda: {"initial": 0, "medial": 0, "final": 0})
    lengths = collections.Counter()
    seen_tokens = set()

    for seq in sequences:
        tokens = seq["signs"]
        lengths[len(tokens)] += 1
        last = len(tokens) - 1
        for i, token in enumerate(tokens):
            seen_tokens.add(token)
            if i == 0:
                counts[token]["initial"] += 1
            elif i == last:
                counts[token]["final"] += 1
            else:
                counts[token]["medial"] += 1

    by_sign = {}
    for token in sorted(counts):
        row = counts[token]
        total = row["initial"] + row["medial"] + row["final"]
        by_sign[yaml_key(token)] = {
            "initial": row["initial"],
            "medial": row["medial"],
            "final": row["final"],
            "total": total,
            "in_inventory": token in signs,
        }

    missing = sorted(seen_tokens - set(signs))
    unused = sorted(set(signs) - seen_tokens)
    total_tokens = sum(len(s["signs"]) for s in sequences)

    wl.write(".yidam/computed/sign-frequency.yml", [
        "Sign counts across attested sign-sequence nodes, by position. Written by `yidam run sign-frequency`.",
        "Reflects only the curated nodes in .yidam/corpus/sign-sequence/*.yml, not the full Linear A corpus.",
        "The rules are in .yidam/capabilities/sign-frequency.py and sign_sequences.py.",
    ], {
        "summary": {
            "sequences": len(sequences),
            "total_tokens": total_tokens,
            "distinct_signs": len(seen_tokens),
            "signs_in_inventory": len(seen_tokens & set(signs)),
            "signs_missing_from_inventory": len(missing),
            "lengths": {f"len_{k}": lengths[k] for k in sorted(lengths)},
        },
        "missing_from_sign_inventory": missing,
        "unused_inventory_signs": unused,
        "by_sign": by_sign,
    })


if __name__ == "__main__":
    main()
