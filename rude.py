"""Words it doesn't say on the page, whoever put them together. They aren't written out here, page/rude.txt only has their lengths and fingerprints.

It learns from strangers and joins pieces of what they said, so two harmless replies can make one ugly word.
"""
import os
import unicodedata

ALIKE = str.maketrans("013457$@!|", "oieastsaii")


def fingerprint(text):
    h = 2166136261
    for b in text.encode():
        h = (h ^ b) * 16777619 % 2**32
    return h


LIST = set()
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "page", "rude.txt")) as f:
    LIST = {tuple(map(int, line.split())) for line in f if line.strip()}
LENGTHS = sorted({n for n, _ in LIST})


def plain(text):
    """Only a to z: accents, digits used as letters and signs don't hide a word."""
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()).translate(ALIKE) if "a" <= c <= "z")


def listed(word):
    return (len(word), fingerprint(word)) in LIST


def said(text):
    """For what it says. The short ones count at the start of a word, the long ones anywhere, spaces or not."""
    whole = plain(text)
    return any(listed(plain(w)[:n]) for w in text.split() for n in LENGTHS if n < 5) or any(listed(whole[i:i + n]) for n in LENGTHS if n > 4 for i in range(len(whole) - n + 1))


def written(text):
    """For replies, which it would be wrong to leave out by mistake: only whole words, alone or in two pieces."""
    w = [p for p in map(plain, text.split()) if p]
    return any(listed(p) or listed(p.removesuffix("s")) for p in w + [a + b for a, b in zip(w, w[1:])])
