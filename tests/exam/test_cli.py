from __future__ import annotations

from brailix.exam.cli import (
    _count_inline_math_spans,
    _ensure_crlf_bytes,
    _ensure_trailing_newline,
    _output_paths,
)


def test_output_paths_use_sunshine_ascii_suffix(tmp_path):
    paths = _output_paths(tmp_path, "paper")

    assert paths.unicode_txt == tmp_path / "paper.unicode.txt"
    assert paths.asc == tmp_path / "paper.asc"
    assert paths.brf == tmp_path / "paper.brf"
    assert paths.debug_json == tmp_path / "paper.debug.json"


def test_count_inline_math_spans():
    text = "甲 $<math>1</math>$ 乙 $<math>2</math>$ 丙"

    assert _count_inline_math_spans(text) == 2


def test_count_inline_math_spans_ignores_unclosed_span():
    assert _count_inline_math_spans("甲 $<math>1") == 0


def test_ensure_crlf_bytes_normalizes_line_endings():
    assert _ensure_crlf_bytes(b"a\nb\r\nc") == b"a\r\nb\r\nc\r\n"


def test_ensure_trailing_newline():
    assert _ensure_trailing_newline("abc") == "abc\n"
    assert _ensure_trailing_newline("abc\n") == "abc\n"
