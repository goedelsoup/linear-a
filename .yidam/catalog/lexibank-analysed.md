---
name: Lexibank-Analysed 2.2, word lists of the world's languages
description: Open word lists for several thousand languages, 1.7 million words written by sound and sorted by meaning. Used here for the words for "all" outside Semitic and its relatives.
type: dataset
obtained: true
ttl_days: 3650
location:
  - kind: url
    value: https://raw.githubusercontent.com/lexibank/lexibank-analysed/v2.2/cldf/forms.csv.zip
    description: the words, as released in version 2.2
  - kind: url
    value: https://raw.githubusercontent.com/lexibank/lexibank-analysed/v2.2/cldf/languages.csv
    description: the languages and their families, same version
artifacts:
  - sha256: ec63a2ac7ea5da96c4b7ff3b1b75b0c5b5f181de9c153843d747b8b9ba2522df
    bytes: 62716467
    media_type: application/zip
    retrieved: 2026-12-25
    from: 0
  - sha256: 324471478232de35c6d2840abd1e56fa602ea3fa5038b7da9e9e272678b19e42
    bytes: 823410
    media_type: text/csv
    retrieved: 2026-12-25
    from: 1
---

# Lexibank-Analysed

## What it is

Word lists from many published collections, brought to one format by Blum, List and others at the Max
Planck Institute for Evolutionary Anthropology. Each word has a language, a meaning and its sounds in
one phonetic notation. Each language has a family.

## What was read

By script, the words for "all", "every, each" and "whole", the names of the meanings, and the table of
languages. The words for "water" were read once to try out the script.

## What it establishes

What "all" sounds like in languages chosen with no thought of Linear A. The meaning "all" has words from
1,874 languages in 269 families, counting a language with no family as one.

## What it does not establish

What a language uses to total an account. The lists ask for "all" and not for "total".

## What else it holds, unread

Every other meaning, and tables of sounds and features.

## Defects

The lists come from many hands. Some are old, some short, and a few words are glossed loosely. A family
with many languages here is not one with many in the world. Hurrian, Hittite, Luwian and Etruscan are not
in it, and Akkadian, Ugaritic and Biblical Hebrew are not either.

## Access constraints

Released under CC BY 4.0.

## Currency

Version 2.2, fixed by its tag.
