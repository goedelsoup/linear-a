# sigla

A connector stub. Nothing here is built, and there is no Cargo manifest yet.

**Source:** SigLA, an online database of Linear A signs and inscriptions. Its address,
data format and access terms have not been checked; do that first, and record the source as
a catalog entry in `.yidam/catalog/` before any retrieval.

**Feeds:** `sign`, `inscription`, `site` and `sign-sequence`.

**Intended retrieval interface:**

- `inscription(siglum)` returns one inscription: its findspot, object type, and the signs
  and sequences it holds
- `sign(designation)` returns one sign: its number, series and attestations
- `attestations(transliteration)` returns the inscriptions in which a sequence occurs

Each call would write generated nodes under `.yidam/corpus/`, committed with `extract:`.
