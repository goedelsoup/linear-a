# sigla

A connector stub. Nothing here is built, and there is no Cargo manifest yet.

**Source:** SigLA, an online database of Linear A signs and inscriptions, at
`https://sigla.phis.me/`. Four archived pages are catalogued: the
[home page](../../.yidam/catalog/sigla-home.md), the
[sign list](../../.yidam/catalog/sigla-sign-list.md), the
[corpus listing](../../.yidam/catalog/sigla-browse-corpus.md) and
[HT 13](../../.yidam/catalog/sigla-ht-13.md). The data is CC BY-NC-SA 4.0. It is served as
one HTML page per document and per sign; whether a bulk download exists has not been checked.
It covers clay documents well and stone vessels hardly at all.

**Feeds:** `sign`, `inscription`, `site` and `sign-sequence`.

**Intended retrieval interface:**

- `inscription(siglum)` returns one inscription: its findspot, object type, and the signs
  and sequences it holds
- `sign(designation)` returns one sign: its number, series and attestations
- `attestations(transliteration)` returns the inscriptions in which a sequence occurs

Each call would write generated nodes under `.yidam/corpus/`, committed with `extract:`.
