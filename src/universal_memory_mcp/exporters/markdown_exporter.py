"""Markdown exporter: one readable file, a section per conversation.

For reading, sharing or grepping, not for re-import (use ``JsonExporter``).
Each section opens with an HTML comment carrying the conversation ID, which
renders invisibly and gives ``validate`` something unambiguous to count:
conversation text routinely contains its own ``##`` headings.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .base_exporter import BaseExporter, ExportResult, Filters

_SECTION_MARKER = re.compile(r"^<!-- conversation: (.+?) -->$", flags=re.MULTILINE)


class MarkdownExporter(BaseExporter):
    """Exports conversations to a single Markdown document."""

    def export(self, output_path: Path, filters: Filters | None = None) -> ExportResult:
        output_path = Path(output_path)
        try:
            conversations = self.apply_filters(self.load_conversations(), filters)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                "\n\n".join(self._render(c) for c in conversations) + "\n", encoding="utf-8"
            )
        except Exception as exc:  # noqa: BLE001  # defensive boundary, mirrors JsonExporter
            return ExportResult(
                success=False,
                conversations_exported=0,
                conversations_failed=0,
                errors=[f"Markdown export failed: {exc}"],
                output_path=None,
                metadata={"format": "markdown"},
            )

        return ExportResult(
            success=True,
            conversations_exported=len(conversations),
            conversations_failed=0,
            errors=[],
            output_path=str(output_path),
            metadata={"format": "markdown"},
        )

    def validate(self, output_path: Path) -> dict[str, Any]:
        output_path = Path(output_path)
        try:
            text = output_path.read_text(encoding="utf-8")
        except OSError as exc:
            return {"valid": False, "errors": [str(exc)], "warnings": [], "conversation_count": 0}
        count = len(_SECTION_MARKER.findall(text))
        warnings = [] if count else ["No conversation sections found"]
        return {"valid": True, "errors": [], "warnings": warnings, "conversation_count": count}

    @staticmethod
    def _render(conv: dict[str, Any]) -> str:
        # Legacy records are padded with "unknown" platform/model; that's noise here.
        meta = " · ".join(
            str(v)
            for v in (conv.get("date"), conv.get("platform"), conv.get("model"))
            if v and v != "unknown"
        )
        lines = [
            f"<!-- conversation: {conv.get('id', '')} -->",
            f"## {conv.get('title') or 'Untitled'}",
            "",
            f"*{meta}*" if meta else "",
        ]
        if conv.get("topics"):
            lines.append(f"Topics: {', '.join(conv['topics'])}")
        for msg in conv.get("messages") or []:
            lines.append("")
            # Legacy conversations get one synthetic message holding the whole
            # transcript; a role label on it would be wrong.
            if not (msg.get("metadata") or {}).get("synthetic"):
                lines.append(f"**{str(msg.get('role') or 'unknown').title()}:**")
                lines.append("")
            lines.append(str(msg.get("content") or ""))
        return "\n".join(lines)
