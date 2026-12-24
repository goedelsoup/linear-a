---
name: ORACC, Digital Corpus of Cuneiform Lexical Texts (open data)
description: The word lists of the Mesopotamian scribes as open data, with glossaries of about 7,000 Akkadian and 5,400 Sumerian words. Used here for every Akkadian vessel word it holds.
type: dataset
obtained: true
retrieved: 2026-12-24
ttl_days: 3650
location:
  - kind: url
    value: https://oracc.museum.upenn.edu/json/dcclt.zip
    description: the project's open data, rebuilt from time to time
artifacts:
  - sha256: 5b75d5f3c8fdbd51f7c8b47bb06db48395be96bbf86ac495b8d0e390ff28fc40
    bytes: 76742802
    media_type: application/zip
    retrieved: 2026-12-24
    from: 0
    redistributable: true
---

# Digital Corpus of Cuneiform Lexical Texts

## What it is

The lexical lists of ancient Mesopotamia, edited by the DCCLT project and published by ORACC. The
lists set out words by subject, vessels among them.

## What was read

Two glossaries in the archive, `gloss-akk.json` (7,057 entries) and `gloss-sux.json` (5,438). Each
entry has a word, an English guide word and the senses found in the texts.

## What it establishes

- Which vessel words the scribes listed, chosen with no thought of Linear A. By the
  rules of `vessel-names`, 145 Akkadian words have a vessel as their guide word, and 166 if other
  senses count.
- *sappu*, "(a bowl)", and *karpatu*, "(clay) pot", are among them.
- *saplu* is not among them. Neither is *karpu*, the form Chadwick quotes, nor *kappu* as a vessel;
  the glossary has *kappu* as "wing" and "hand".

## What it does not establish

That a word missing from it was not Akkadian. It holds the words of the lists and not the whole
language. *saplu* is a vessel at Ugarit, as Gordon says.

## What else it holds, unread

The texts themselves, the names, and the Ugaritic, Hurrian and Elamite glossaries.

## Defects

The guide words are short and some are in doubt, marked with a question mark. A few words appear
twice. The dates and places of the texts run over two thousand years.

## Access constraints

Released under CC0.

## Currency

Built on 28 October 2026. The address serves the newest build, so a later download will not have
the sha256 recorded here. `yidam catalog fetch` could not download it, since it does not trust the
site's certificate. The file was downloaded with curl, which does, and put in the local cache.
