"""Search-term tokenization shared by the SQLite FTS5 and linear-scan search paths.

Both paths must agree on what a search term is. If they disagree, the same query
ranks differently depending on whether SQLite is enabled. The rules match FTS5's
default ``unicode61`` tokenizer: Unicode word characters, case-insensitive.
"""

import re

_WORD = re.compile(r"\w+", flags=re.UNICODE)

# Single-character tokens ("a", "x", the "s" of "it's") match almost every
# document and drown out real terms, so query phrases drop them.
MIN_TERM_LENGTH = 2

Phrase = tuple[str, ...]


def tokens(text: str) -> list[str]:
    """Lowercased word tokens of ``text``, punctuation discarded."""
    return _WORD.findall(text.lower())


def query_phrases(query: str) -> list[Phrase]:
    """One phrase per whitespace chunk, deduplicated, input order kept.

    ``llama.cpp`` becomes the phrase ``("llama", "cpp")`` rather than two
    independent terms, and a chunk that is only punctuation (``-``) yields
    nothing, so it can neither match nor score.
    """
    phrases: list[Phrase] = []
    for chunk in query.split():
        phrase = tuple(t for t in tokens(chunk) if len(t) >= MIN_TERM_LENGTH)
        if phrase:
            phrases.append(phrase)
    return list(dict.fromkeys(phrases))


def count_phrase(haystack: list[str], phrase: Phrase) -> int:
    """Occurrences of ``phrase`` as consecutive whole tokens in ``haystack``."""
    n = len(phrase)
    if n == 1:
        return haystack.count(phrase[0])
    first = phrase[0]
    return sum(
        1
        for i in range(len(haystack) - n + 1)
        if haystack[i] == first and tuple(haystack[i : i + n]) == phrase
    )
