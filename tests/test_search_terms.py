"""Shared search tokenization and the ranking it drives on both search paths.

Regression for a JSON-fallback search where ``Session Handoff - 2026-12-01 - Work``
did not return the conversation with exactly that title: the query was split on
whitespace, so ``-`` became a term and was substring-counted against every hyphen
in long historical documents.
"""

import pytest

from universal_memory_mcp.conversation_memory import SQLITE_AVAILABLE, ConversationMemoryServer
from universal_memory_mcp.search_terms import count_phrase, query_phrases, tokens

TITLE = "Session Handoff - 2026-12-01 - Work"

BOTH_PATHS = [
    pytest.param(False, id="json-fallback"),
    pytest.param(
        True,
        id="sqlite",
        marks=pytest.mark.skipif(not SQLITE_AVAILABLE, reason="sqlite3 unavailable"),
    ),
]


def test_query_phrases_drop_punctuation_and_duplicates():
    assert query_phrases(TITLE) == [
        ("session",),
        ("handoff",),
        ("2026", "12", "01"),
        ("work",),
    ]
    assert query_phrases("- -- --- a x") == []
    assert query_phrases("llama.cpp SEC-24075") == [("llama", "cpp"), ("sec", "24075")]


def test_count_phrase_matches_whole_consecutive_tokens_only():
    haystack = tokens("network work, work-item; 2026-12-01 and 2026 12 01 but 2026-12")
    assert count_phrase(haystack, ("work",)) == 2  # not inside "network"
    assert count_phrase(haystack, ("2026", "12", "01")) == 2
    assert count_phrase(haystack, ("12", "01", "absent")) == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("enable_sqlite", BOTH_PATHS)
async def test_exact_hyphenated_title_ranks_first(tmp_path, enable_sqlite):
    server = ConversationMemoryServer(str(tmp_path), enable_sqlite=enable_sqlite)
    target = await server.add_conversation(
        "Current handoff content", TITLE, "2026-12-01T15:56:00-05:00"
    )
    # Decoy: shares most title words and repeats "work" and "-" hundreds of times.
    await server.add_conversation(
        "historical-work-item - " * 500,
        "Session Handoff - 2026-11-12 - Work",
        "2026-11-12T18:53:00-05:00",
    )

    results = await server.search_conversations(TITLE, limit=10)

    assert results[0]["id"] == target["id"]


@pytest.mark.asyncio
@pytest.mark.parametrize("enable_sqlite", BOTH_PATHS)
async def test_punctuation_only_query_returns_nothing(tmp_path, enable_sqlite):
    server = ConversationMemoryServer(str(tmp_path), enable_sqlite=enable_sqlite)
    await server.add_conversation("ordinary content - with - hyphens", "Ordinary title")

    assert await server.search_conversations("- -- ---", limit=10) == []


@pytest.mark.asyncio
async def test_fallback_scores_whole_tokens_not_substrings(tmp_path):
    server = ConversationMemoryServer(str(tmp_path), enable_sqlite=False)
    await server.add_conversation("network networking networked", "Infrastructure notes")

    assert await server.search_conversations("work", limit=10) == []


@pytest.mark.asyncio
async def test_add_returns_id_usable_for_read_after_write(tmp_path):
    server = ConversationMemoryServer(str(tmp_path), enable_sqlite=False)
    created = await server.add_conversation("read-after-write content", "Read-after-write test")

    retrieved = await server.get_conversation(created["id"])

    assert retrieved["id"] == created["id"]
    assert retrieved["content"] == "read-after-write content"
