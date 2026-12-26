"""Shared loader for sign and sign-sequence corpus nodes.

Reads YAML nodes with the standard library only so the calculators run without extra packages.
Positions come from `properties.transliteration` (split on `-`), not `composed-of` links, because
several sign-sequence nodes omit links for repeated signs or signs not yet in `.yidam/corpus/sign/`.
"""
import glob
import os
import re


def _properties(text):
    """Extract simple scalar key: value pairs from a node's top-level `properties:` block."""
    match = re.search(r"^properties:\n((?:  .*\n?)*)", text, re.M)
    if not match:
        return {}
    props = {}
    for line in match.group(1).splitlines():
        item = re.match(r"^  ([A-Za-z0-9_]+):\s*(.*?)\s*$", line)
        if item:
            key, val = item.groups()
            props[key] = val.strip('"').strip("'")
    return props


def load_signs():
    """Map conventional_value (or designation if absent) -> sign metadata dict."""
    signs = {}
    for path in sorted(glob.glob(".yidam/corpus/sign/*.yml")):
        with open(path, encoding="utf-8") as f:
            props = _properties(f.read())
        designation = props.get("designation")
        if not designation:
            raise SystemExit(f"{path}: missing properties.designation")
        if props.get("kind") == "fraction":
            continue  # the fraction E is not the syllable E, and no fraction is part of a word
        key = props.get("conventional_value") or designation
        signs[key] = {
            "node": os.path.basename(path)[:-4],
            "designation": designation,
            "series": props.get("series", ""),
            "kind": props.get("kind", ""),
        }
    return signs


def load_sequences():
    """Return sorted list of sign-sequence records with ordered sign tokens."""
    records = []
    for path in sorted(glob.glob(".yidam/corpus/sign-sequence/*.yml")):
        with open(path, encoding="utf-8") as f:
            props = _properties(f.read())
        translit = props.get("transliteration")
        if not translit:
            raise SystemExit(f"{path}: missing properties.transliteration")
        parts = translit.split("-")
        if any(not p for p in parts):
            raise SystemExit(f"{path}: empty sign token in transliteration {translit!r}")
        if "sign_count" in props:
            expected = int(props["sign_count"])
            if expected != len(parts):
                raise SystemExit(
                    f"{path}: sign_count is {expected}, but {translit!r} has {len(parts)} tokens"
                )
        records.append({
            "node": os.path.basename(path)[:-4],
            "transliteration": translit,
            "signs": parts,
            "register": props.get("register", "unspecified"),
        })
    return records


def yaml_key(text):
    """Quote YAML mapping keys that could be parsed as aliases, numbers, or special tokens."""
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]*", text):
        return text
    return f'"{text}"'
