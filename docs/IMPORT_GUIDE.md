# Conversation Import Guide

Bulk import runs from a checkout of this repo (the script is not part of the PyPI package).
It writes into the store your config resolves to: `universal-memory-mcp config show`.

```bash
source claude-memory-mcp-venv/bin/activate        # or any venv with `pip install -e .`

# 1. Preview: detects the format, counts what would import, and what is already in the store
python3 scripts/bulk_import_enhanced.py export.json --dry-run

# 2. Import, keeping a full report (the printed summary shows only five errors)
python3 scripts/bulk_import_enhanced.py export.json --report import-report.json

# 3. Check the stores agree: look for "Store Consistency: OK" in get_search_stats
```

**Formats.** Auto-detected: ChatGPT (`conversations.json` from the OpenAI export, a list of
`mapping` trees), Claude, Cursor, and a generic JSON fallback. Force one with
`--format chatgpt|claude|cursor|generic`. Below `--confidence-threshold` (default from the
script) the legacy extractor runs instead.

**Re-running is safe.** Each imported conversation stores its source ID
(`custom_fields.source_id`), and conversations already in the store are skipped and counted
as "already imported". Two limits: records imported before this existed carry no source ID,
and the legacy extractor has no stable ID, so neither is deduplicated.

**There is no batch rollback**, by design: the store is append-only. Each conversation's own
write is atomic (file, index and SQLite roll back together on failure); a failed run is
fixed by re-running, not undoing.

**If drift is reported** after an import, `get_search_stats` names the fix for each kind.
