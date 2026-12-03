"""``universal-memory-mcp export`` — write stored conversations to a file."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

from ..config import Config
from .base_exporter import BaseExporter, Filters
from .chatgpt_exporter import ChatgptExporter
from .json_exporter import JsonExporter
from .markdown_exporter import MarkdownExporter

EXPORTERS: dict[str, type[BaseExporter]] = {
    "json": JsonExporter,
    "chatgpt": ChatgptExporter,
    "markdown": MarkdownExporter,
}


def cli(argv: list[str], storage_path: Path | None = None) -> int:
    """Run an export. Returns a process exit code."""
    parser = argparse.ArgumentParser(prog="universal-memory-mcp export")
    parser.add_argument("output", type=Path, help="file to write")
    parser.add_argument("--format", choices=sorted(EXPORTERS), default="json")
    parser.add_argument("--from", dest="date_from", type=datetime.fromisoformat, metavar="DATE")
    parser.add_argument("--to", dest="date_to", type=datetime.fromisoformat, metavar="DATE")
    parser.add_argument("--platform", action="append", dest="platforms", metavar="NAME")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args(argv)

    if storage_path is None:
        storage_path = Config.load(validate=False).resolved_storage_path()
    filters = Filters(args.date_from, args.date_to, args.platforms, args.limit)

    result = EXPORTERS[args.format](storage_path).export(args.output, filters)
    for err in result.errors:
        print(err, file=sys.stderr)
    if not result.success:
        return 1
    print(f"Exported {result.conversations_exported} conversation(s) to {result.output_path}")
    return 0
