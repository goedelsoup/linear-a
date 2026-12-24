"""How evenly signs are distributed at each position in attested sign-sequence nodes.

Computes Shannon entropy (in bits) and KL divergence against the pooled sign distribution using
the vendored `information-theory` domain (`.yidam/.vendor/domains/information-theory/python/`).

Reports three views over `.yidam/corpus/sign-sequence/*.yml`:
  overall              pooled across every position
  by_position          initial, medial, final (matching `sign-frequency`)
  by_index_from_start  1-based slot from the start of the sequence (pos_1, pos_2, ...)

Each distribution reports token count, distinct sign count (k), entropy in bits, maximum
possible entropy log2(k) over the k observed signs at that position, evenness (H / log2(k), or
null when k <= 1), and KL divergence D(position || overall) in bits.

Caveat: entropy estimated from the curated `sign-sequence` nodes in this corpus is downward-
biased on small samples (especially late slots like pos_5 and pos_6) and does not substitute
for a full-corpus calculation.

Run with `yidam run positional-entropy`, or by hand from the repository root.
"""
import collections
from math import log2
import sys

sys.dont_write_bytecode = True  # a calculator may write only what it declares
sys.path.insert(0, ".yidam/.vendor/domains/information-theory/python")

from yidam_domain_information_theory import entropy, kl_divergence
import word_lists as wl
from sign_sequences import load_sequences, load_signs


def _metrics(counter, overall_probs, vocab):
    total = sum(counter.values())
    k = len(counter)
    probs = [counter.get(sign, 0) / total for sign in vocab]
    h = entropy(probs)
    h_max = log2(k) if k > 1 else 0.0
    evenness = round(h / h_max, 4) if k > 1 else None
    kl = kl_divergence(probs, overall_probs)
    return {
        "tokens": total,
        "distinct_signs": k,
        "entropy_bits": round(h, 4),
        "max_entropy_bits": round(h_max, 4),
        "evenness": evenness,
        "kl_from_overall_bits": round(kl, 4),
    }


def main():
    signs = load_signs()
    sequences = load_sequences()

    overall = collections.Counter()
    by_pos = {
        "initial": collections.Counter(),
        "medial": collections.Counter(),
        "final": collections.Counter(),
    }
    by_index = collections.defaultdict(collections.Counter)

    for seq in sequences:
        tokens = seq["signs"]
        last = len(tokens) - 1
        for i, token in enumerate(tokens):
            overall[token] += 1
            by_index[i + 1][token] += 1
            if i == 0:
                by_pos["initial"][token] += 1
            elif i == last:
                by_pos["final"][token] += 1
            else:
                by_pos["medial"][token] += 1

    vocab = sorted(overall)
    total_tokens = sum(overall.values())
    overall_probs = [overall[s] / total_tokens for s in vocab]

    wl.write(".yidam/computed/positional-entropy.yml", [
        "Positional Shannon entropy (bits) across attested sign-sequence nodes. Written by `yidam run positional-entropy`.",
        "Uses the vendored information-theory domain (entropy and kl_divergence).",
        "Reflects only the curated nodes in .yidam/corpus/sign-sequence/*.yml; small-sample slots are downward-biased.",
        "The rules are in .yidam/capabilities/positional-entropy.py and sign_sequences.py.",
    ], {
        "summary": {
            "sequences": len(sequences),
            "total_tokens": total_tokens,
            "distinct_signs": len(vocab),
            "inventory_signs": len(signs),
            "domain": "information-theory (vendored python)",
        },
        "overall": _metrics(overall, overall_probs, vocab),
        "by_position": {
            name: _metrics(counter, overall_probs, vocab)
            for name, counter in by_pos.items()
        },
        "by_index_from_start": {
            f"pos_{idx}": _metrics(by_index[idx], overall_probs, vocab)
            for idx in sorted(by_index)
        },
    })


if __name__ == "__main__":
    main()
