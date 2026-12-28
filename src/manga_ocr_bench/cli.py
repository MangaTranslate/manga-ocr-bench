"""Command-line interface for Manga-OCR-Bench (`manga-ocr-bench`)."""

from __future__ import annotations

from manga_ocr_bench.evaluator import build_arg_parser, main

__all__ = ["build_arg_parser", "main"]

if __name__ == "__main__":
    raise SystemExit(main())
