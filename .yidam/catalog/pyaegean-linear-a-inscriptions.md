---
name: pyaegean, Linear A inscriptions
description: A structured file of 1,721 Linear A inscriptions split into words, derived from GORILA through the lineara.xyz dataset.
type: dataset
obtained: true
ttl_days: 3650
location:
  - kind: identifier
    value: github:ryanpavlicek/pyaegean@8b9d5769ebf87b3efdca3d423f6fe0b5cacfe8e5/src/aegean/data/bundled/lineara/inscriptions.json
    description: the file at one commit of the project's repository
artifacts:
  - sha256: 1b063579d67b5a15fa879c9084a093c8701a23ea17d59f4d7c06a8fdf1a4f714
    bytes: 720651
    media_type: text/plain
    retrieved: 2026-12-24
    from: 0
---

# pyaegean, Linear A inscriptions

## What it is

A file of Linear A inscriptions, one record for each inscription or side, with the text already
split into words. The project's notice says it derives from GORILA by way of the open dataset at
github.com/mwenge/lineara.xyz.

## What was read

The whole file, by script, on 24 December 2026. It has 740 different words of two or more signs
written only in signs with a Linear B value.

## What it establishes

Where one word ends and the next begins, in a form a script can use. It was used only as a list
of candidate words. A word was kept if Younger's pages also print it whole, which left 452 of
the 740. The first count kept 459. Seven of those were broken words, pieces of words or readings
Younger only mentions in his notes, and were taken out in a recheck the same day.

## What it does not establish

Any reading. The file does not mark a broken word or a doubtful sign: HT 97 has PA-I-TO with no
sign that Younger doubts the TO. Used alone it would count fragments as words.

## Defects

It misses at least seven words of three or more signs that Younger prints whole, A-TI-KA among
them. Those were added from Younger before anything was counted.

It gives "Stone vessel" as the support of all 44 sides and fragments of the tablets of Zakros, ZA 1 to ZA 33. Until
25 December 2026 the scripts here took it at its word and left those tablets out wherever they asked for tablets. It also
calls a few sealings tablets, which the scripts put right from the start.

## Access constraints

The project's code is under the Apache 2.0 licence. The notice names GORILA and the lineara.xyz
dataset as the origin and states no separate licence for the text. The copy is kept in the local
cache and not redistributed.

## Currency

Pinned to one commit, which never changes.
