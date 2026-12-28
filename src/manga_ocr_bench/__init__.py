"""Manga-OCR-Bench: Open evaluation suite for manga & manhwa OCR pipelines.

Maintained by MangaTranslate.com (Ficory LLC).
"""

from __future__ import annotations

from manga_ocr_bench.evaluator import (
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

__version__ = "2.0.0"

__all__ = [
    "__version__",
    "SFX_ROLES",
    "TextBlock",
    "GroundTruthSample",
    "PredictionSample",
    "SampleMetrics",
    "EvaluationReport",
    "normalize_text",
    "levenshtein_distance",
    "compute_cer",
    "load_ground_truth",
    "load_predictions",
    "validate_dataset",
    "match_blocks_greedy",
    "compute_reading_order_metrics",
    "evaluate",
    "format_markdown_report",
    "build_arg_parser",
    "main",
]
