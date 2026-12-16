"""Shared text-normalisation contract between the Python model and the JS Worker.

Python str.strip() and JavaScript String.prototype.trim() do NOT strip the same
characters: Python strips the C0 separators U+001C-U+001F and NEL U+0085, which
trim() leaves alone; trim() strips U+FEFF, which strip() leaves alone. Python
str.casefold() also folds characters (U+FB01 'fi' ligature, U+1E9B) that
toLowerCase() does not. Either difference lets the same request produce a
different verdict on the local server and on the hosted Worker, so both sides
strip exactly this set and fold through NFKC + lowercase instead of relying on
their own runtime defaults.
"""
import unicodedata

# Every character either runtime might treat as whitespace, stripped by both.
TRIM = (
    "\t\n\v\f\r \x1c\x1d\x1e\x1f\x85\xa0"
    "            "
    "    　﻿"
)


def trim(text: str) -> str:
    """Strip the shared whitespace set; identical to trim() in normalize.mjs."""
    return text.strip(TRIM)


def fold(text: str) -> str:
    """Case- and compatibility-fold a recipient name for comparison.

    NFKC + lowercase is used rather than casefold() because it is reproducible
    in JavaScript. Names differing only by a compatibility form (U+FB01 'fi'
    versus 'fi') compare equal; names differing by 'ss' versus 'ss' do not,
    which is the conservative choice for a recipient check.
    """
    return unicodedata.normalize("NFKC", trim(text)).lower()
