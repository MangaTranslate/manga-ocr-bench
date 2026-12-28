#!/usr/bin/env python3
"""Backward-compatible CLI entrypoint delegating to `manga_ocr_bench`."""

from __future__ import annotations

import sys
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent / "src"
if _SRC_DIR.is_dir() and str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from manga_ocr_bench import __version__  # noqa: E402, F401
from manga_ocr_bench.evaluator import (  # noqa: E402, F401
    SFX_ROLES,
    EvaluationReport,
    GroundTruthSample,
    PredictionSample,
    SampleMetrics,
    TextBlock,
    build_arg_parser,
    compute_cer,
    compute_reading_order_metrics,
    evaluate,
    format_markdown_report,
    levenshtein_distance,
    load_ground_truth,
    load_predictions,
    main,
    match_blocks_greedy,
    normalize_text,
    validate_dataset,
)

if __name__ == "__main__":
    raise SystemExit(main())
