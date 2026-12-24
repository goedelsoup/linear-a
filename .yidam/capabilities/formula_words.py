"""Reading the libation texts: the fixed words of the formula, and a text split into its words."""
import re

FORMS = {
    "I-*301 word": r"[TJ]?A-(TA|NA)-I-\*301(-[A-Z]+)+",
    "JA-SA-SA-RA word": r"J?A-SA-SA-RA-(ME|MA-NA)",
    "U-NA-KA-NA-SI": r"U-NA-(RU-)?KA-NA-(SI|TI)",
    "I-PI-NA-MA": r"I-PI-NA-(MA|MI-NA)",
    "SI-RU-TE": r"SI-RU-TE",
}


def words(content):
    """The words of one line of text in order, as (signs, lost, doubtful, a loss before it)."""
    text = re.sub(r"-\s*/\s*-", "-", content)  # a word carried over to the next side
    found, signs, lost_sign, inside, loss = [], "", False, False, False
    before = False

    def close():
        nonlocal signs, lost_sign, loss
        if re.search(r"[A-Z*]", signs):
            damaged = lost_sign or signs.startswith("-") or signs.endswith("-") or "." in signs
            found.append((signs.replace("?", "").strip("-"), damaged, "?" in signs, before))
        signs, lost_sign = "", False

    for c in text + " ":
        if c in "[]":
            loss = True
            if c == "]" and signs:  # the signs before it in this word are restored
                lost_sign = True
            elif c == "]":
                before = True
            inside = c == "["
        elif c in " •/":
            close()
            before = loss
        else:
            signs += c
            lost_sign |= inside and c not in "-"
    return found
