---
name: Lexicon of Greek Personal Names, the persons as collected by Drouet
description: A table of about 390,000 people named in Greek texts, one to a row, with name, sex, date and place. Used here for the names of Lycia written in Greek.
type: dataset
obtained: true
ttl_days: 3650
location:
  - kind: url
    value: https://raw.githubusercontent.com/GaetanDrouet/-V-spatio-temporal-analysis/71e2d8985b8b5debf1b193215a7d6a8aebdac3a7/df/df0_lgpn_1_390678.csv
    description: the file as it stood at the repository's commit of 23 June 2026
artifacts:
  - sha256: c59e0fcf7a835d2ffd4c901c66d8440ee1da6000248e832e0f8185098d440a5a
    bytes: 24561327
    media_type: text/plain
    retrieved: 2026-12-27
    from: 0
---

# The persons of the Lexicon of Greek Personal Names

## What it is

A table in the GitHub repository of a master's thesis in computational humanities by Gaétan Drouet.
The thesis says it was collected in December 2024 and January 2025 through the public search service of
the Lexicon of Greek Personal Names (LGPN), Oxford. Each row is one person: name, sex, date as written, date in
numbers, and place with its region.

## What was read

The whole file, by script, on 26 December 2026.

## What it establishes

Which names the Lexicon records for people of Lycia, as they are written in Greek.

The volume that covers Lycia, V.B, prints names that are not Greek without accent or breathing. Its introduction
says so, and counts 486 indigenous names of 1,571 people in Lycia, 21 in 100 of the names there.
The table keeps the accents, so these names can be picked out by script.

## What it does not establish

That a name with no accent is Lycian. Names of children's speech, Iranian names and doubtful ones are also printed so, and
the table does not mark which is which. Most of the people lived between 300 BC and AD 300, more than a thousand
years after Linear A.

## What else it holds, unread

The names of every other region of the Greek world.

## Defects

It files the people of Laodikeia on Lykos under Lycia, though the city lay in Phrygia. In the middle it has a run of 17,128 empty bytes, which a
reader must drop. Some names carry a question mark. The tests here leave out that city and those names.

It is a copy made by a third party, and was not checked here against the printed volume, because the Lexicon's own search
site did not answer on 26 December 2026.

## Access constraints

The thesis repository is under the Apache License 2.0. LGPN gives its data under CC BY 4.0 on its own GitHub page, and
its record in the Oxford archive asks that use be not commercial. The file is not redistributed here.

## Currency

The address names one commit, so its contents do not change.
