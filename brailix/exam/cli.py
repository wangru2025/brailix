"""Interactive exam-paper converter.

This command is intentionally narrower than the general ``brailix`` CLI:
it defaults to National Common Braille, reads Word exam papers, and writes
the pair of files that are practical for the current Sunshine BrailleWord
workflow: Unicode braille for review and NABCC ASCII ``.asc`` for import.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from brailix import Pipeline
from brailix.core.defaults import DEFAULT_PINYIN_RESOLVER, DEFAULT_ZH_ANALYZER
from brailix.core.errors import BrailixError
from brailix.input.docx._xml import _INLINE_MATH_CLOSE, _INLINE_MATH_OPEN

if TYPE_CHECKING:
    from collections.abc import Sequence

    from brailix.ir.document import Block, DocumentIR
    from brailix.pipeline import TranslationResult


DEFAULT_PROFILE = "cn_ncb"
DEFAULT_ASC_SUFFIX = ".asc"


@dataclass(frozen=True, slots=True)
class OutputPaths:
    unicode_txt: Path
    asc: Path
    brf: Path
    debug_json: Path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="brailix-exam",
        description="Convert a Word math exam paper into Common Chinese Braille outputs.",
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="exam paper path (.docx/.docm; .doc needs LibreOffice support)",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        metavar="DIR",
        help="directory for generated files; default is next to the input file",
    )
    parser.add_argument(
        "--basename",
        metavar="NAME",
        help="output file stem; default is the input file name without suffix",
    )
    parser.add_argument(
        "-p",
        "--profile",
        default=DEFAULT_PROFILE,
        help=f"braille profile; default: {DEFAULT_PROFILE}",
    )
    parser.add_argument(
        "-a",
        "--analyzer",
        default=DEFAULT_ZH_ANALYZER,
        help=f"Chinese word segmenter; default: {DEFAULT_ZH_ANALYZER}",
    )
    parser.add_argument(
        "-r",
        "--resolver",
        default=DEFAULT_PINYIN_RESOLVER,
        help=f"pinyin resolver; default: {DEFAULT_PINYIN_RESOLVER}",
    )
    parser.add_argument(
        "--no-brf",
        action="store_true",
        help="skip the secondary .brf copy; .asc is still written",
    )
    parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="do not pause before overwriting existing outputs",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    _reconfigure_utf8_streams()
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        input_path = _resolve_input_path(args.input)
        output_dir = Path(args.output_dir) if args.output_dir else input_path.parent
        paths = _output_paths(output_dir, args.basename or input_path.stem)
        _confirm_overwrite(paths, write_brf=not args.no_brf, assume_yes=args.yes)

        pipe = Pipeline(
            profile=args.profile,
            analyzer=args.analyzer,
            resolver=args.resolver,
        )
        doc = pipe.parse_file(input_path)
        result = pipe.translate_document(doc)
        _write_outputs(
            result,
            doc=doc,
            input_path=input_path,
            paths=paths,
            profile=args.profile,
            analyzer=args.analyzer,
            resolver=args.resolver,
            write_brf=not args.no_brf,
        )
    except (BrailixError, OSError, UnicodeDecodeError, KeyError, ValueError) as exc:
        print(f"brailix-exam: {_format_error(exc)}", file=sys.stderr)
        return 1

    print(f"Unicode: {paths.unicode_txt}")
    print(f"Sunshine ASCII: {paths.asc}")
    if not args.no_brf:
        print(f"BRF: {paths.brf}")
    print(f"Debug: {paths.debug_json}")
    return 0


def _resolve_input_path(raw: str | None) -> Path:
    if raw is None:
        raw = input("试卷文件路径: ").strip().strip('"')
    if not raw:
        raise ValueError("no input path")
    path = Path(raw).expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(path)
    if path.suffix.lower() not in {".docx", ".docm", ".doc"}:
        raise ValueError(f"unsupported input type: {path.suffix or '(none)'}")
    return path


def _output_paths(output_dir: Path, basename: str) -> OutputPaths:
    output_dir = output_dir.expanduser().resolve()
    return OutputPaths(
        unicode_txt=output_dir / f"{basename}.unicode.txt",
        asc=output_dir / f"{basename}{DEFAULT_ASC_SUFFIX}",
        brf=output_dir / f"{basename}.brf",
        debug_json=output_dir / f"{basename}.debug.json",
    )


def _confirm_overwrite(paths: OutputPaths, *, write_brf: bool, assume_yes: bool) -> None:
    targets = [paths.unicode_txt, paths.asc, paths.debug_json]
    if write_brf:
        targets.append(paths.brf)
    existing = [p for p in targets if p.exists()]
    if not existing or assume_yes:
        return
    print("将覆盖以下文件:")
    for path in existing:
        print(f"  {path}")
    answer = input("继续? [y/N] ").strip().lower()
    if answer not in {"y", "yes"}:
        raise ValueError("cancelled")


def _write_outputs(
    result: TranslationResult,
    *,
    doc: DocumentIR,
    input_path: Path,
    paths: OutputPaths,
    profile: str,
    analyzer: str,
    resolver: str,
    write_brf: bool,
) -> None:
    paths.unicode_txt.parent.mkdir(parents=True, exist_ok=True)

    unicode_text = result.render("unicode")
    if not isinstance(unicode_text, str):
        raise TypeError("unicode renderer returned non-text output")
    paths.unicode_txt.write_text(_ensure_trailing_newline(unicode_text), encoding="utf-8")

    brf_bytes = result.render("brf")
    if not isinstance(brf_bytes, bytes):
        raise TypeError("brf renderer returned non-byte output")
    paths.asc.write_bytes(_ensure_crlf_bytes(brf_bytes))
    if write_brf:
        paths.brf.write_bytes(_ensure_crlf_bytes(brf_bytes))

    debug = _debug_payload(
        result,
        doc=doc,
        input_path=input_path,
        profile=profile,
        analyzer=analyzer,
        resolver=resolver,
        paths=paths,
        wrote_brf=write_brf,
    )
    paths.debug_json.write_text(
        json.dumps(debug, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _debug_payload(
    result: TranslationResult,
    *,
    doc: DocumentIR,
    input_path: Path,
    profile: str,
    analyzer: str,
    resolver: str,
    paths: OutputPaths,
    wrote_brf: bool,
) -> dict[str, Any]:
    block_texts = list(_iter_block_texts(doc.blocks))
    math_spans = [_count_inline_math_spans(text) for text in block_texts]
    return {
        "input": str(input_path),
        "profile": profile,
        "analyzer": analyzer,
        "resolver": resolver,
        "outputs": {
            "unicode_txt": str(paths.unicode_txt),
            "asc": str(paths.asc),
            "brf": str(paths.brf) if wrote_brf else None,
            "debug_json": str(paths.debug_json),
        },
        "block_count": len(doc.blocks),
        "text_block_count": len(block_texts),
        "inline_math_span_count": sum(math_spans),
        "warnings": result.warnings.to_list(),
    }


def _iter_block_texts(blocks: Iterable[Block]) -> Iterable[str]:
    for block in blocks:
        text = getattr(block, "text", None)
        if text:
            yield text
        items = getattr(block, "items", None)
        if items:
            yield from _iter_block_texts(items)
        rows = getattr(block, "rows", None)
        if rows:
            for row in rows:
                cells = getattr(row, "cells", None)
                if cells:
                    yield from _iter_block_texts(cells)


def _count_inline_math_spans(text: str) -> int:
    count = 0
    idx = 0
    while True:
        start = text.find(_INLINE_MATH_OPEN, idx)
        if start < 0:
            return count
        end = text.find(_INLINE_MATH_CLOSE, start)
        if end < 0:
            return count
        count += 1
        idx = end + len(_INLINE_MATH_CLOSE)


def _ensure_trailing_newline(text: str) -> str:
    return text if text.endswith("\n") else text + "\n"


def _ensure_crlf_bytes(data: bytes) -> bytes:
    normalized = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    if not normalized.endswith(b"\n"):
        normalized += b"\n"
    return normalized.replace(b"\n", b"\r\n")


def _format_error(exc: Exception) -> str:
    if isinstance(exc, KeyError):
        return str(exc.args[0]) if exc.args else str(exc)
    return str(exc)


def _reconfigure_utf8_streams() -> None:
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except (ValueError, OSError):
                pass


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
