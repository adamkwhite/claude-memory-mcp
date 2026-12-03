"""Tests for the Markdown exporter and the ``export`` CLI."""

from __future__ import annotations

import json

import pytest

from universal_memory_mcp.exporters.cli import cli
from universal_memory_mcp.exporters.markdown_exporter import MarkdownExporter

from .test_base_exporter import _build_storage, _legacy_conversation, _universal_conversation


def test_markdown_renders_roles_and_marks_each_conversation(tmp_path):
    _build_storage(tmp_path, [_universal_conversation(title="Has ## a heading")])
    out = tmp_path / "out.md"

    result = MarkdownExporter(tmp_path).export(out)

    text = out.read_text(encoding="utf-8")
    assert result.success and result.conversations_exported == 1
    assert "## Has ## a heading" in text
    assert "**User:**\n\nHi there" in text
    assert "**Assistant:**\n\nHello back" in text
    assert MarkdownExporter(tmp_path).validate(out)["conversation_count"] == 1


def test_legacy_transcript_gets_no_role_label(tmp_path):
    _build_storage(tmp_path, [_legacy_conversation(content="**Human**: hi\n\n**Assistant**: yo")])
    out = tmp_path / "out.md"

    MarkdownExporter(tmp_path).export(out)

    text = out.read_text(encoding="utf-8")
    assert "**Human**: hi" in text
    assert "**Assistant:**" not in text  # the synthetic message is not attributed
    assert "unknown" not in text  # legacy placeholder platform/model are omitted


def test_validate_reports_missing_file_and_empty_export(tmp_path):
    exporter = MarkdownExporter(tmp_path)

    assert exporter.validate(tmp_path / "absent.md")["valid"] is False
    empty = tmp_path / "empty.md"
    empty.write_text("\n", encoding="utf-8")
    assert exporter.validate(empty)["warnings"] == ["No conversation sections found"]


def test_export_failure_is_reported_not_raised(tmp_path):
    _build_storage(tmp_path, [_universal_conversation()])
    blocker = tmp_path / "file"
    blocker.write_text("", encoding="utf-8")

    result = MarkdownExporter(tmp_path).export(blocker / "out.md")

    assert result.success is False
    assert "Markdown export failed" in result.errors[0]


@pytest.mark.parametrize("fmt", ["json", "chatgpt", "markdown"])
def test_cli_exports_each_format_with_filters(tmp_path, capsys, fmt):
    _build_storage(
        tmp_path,
        [
            _universal_conversation("conv_a", date="2025-10-10T12:00:00"),
            _universal_conversation("conv_b", date="2025-12-10T12:00:00"),
        ],
    )
    out = tmp_path / f"out.{fmt}"

    code = cli([str(out), "--format", fmt, "--from", "2025-11-01"], storage_path=tmp_path)

    assert code == 0
    assert "Exported 1 conversation(s)" in capsys.readouterr().out
    if fmt == "json":
        assert [c["id"] for c in json.loads(out.read_text(encoding="utf-8"))["conversations"]] == [
            "conv_b"
        ]


def test_cli_returns_nonzero_when_the_export_fails(tmp_path, capsys):
    _build_storage(tmp_path, [_universal_conversation()])
    blocker = tmp_path / "file"
    blocker.write_text("", encoding="utf-8")

    assert cli([str(blocker / "out.md"), "--format", "markdown"], storage_path=tmp_path) == 1
    assert "Markdown export failed" in capsys.readouterr().err


def test_cli_defaults_to_the_configured_store(tmp_path, monkeypatch):
    _build_storage(tmp_path, [_universal_conversation()])
    monkeypatch.setenv("CLAUDE_MEMORY_PATH", str(tmp_path))

    assert cli([str(tmp_path / "out.json")]) == 0


def test_console_script_dispatches_export_without_starting_the_server(monkeypatch):
    import sys

    import universal_memory_mcp.__main__ as entry

    calls = []
    monkeypatch.setattr(sys, "argv", ["universal-memory-mcp", "export", "out.md"])
    monkeypatch.setattr(
        "universal_memory_mcp.exporters.cli.cli", lambda argv: calls.append(argv) or 0
    )

    with pytest.raises(SystemExit) as exc:
        entry.main()

    assert exc.value.code == 0
    assert calls == [["out.md"]]
