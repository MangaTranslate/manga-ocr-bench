#!/usr/bin/env python3
"""Manga-OCR-Bench: Reproducible evaluator for manga & manhwa OCR pipelines.

Computes:
  1. Character Error Rate (micro & macro CER via exact Levenshtein distance),
     including per-difficulty-tag and per-language breakdowns.
  2. Vertical / panel reading-order accuracy (pairwise order accuracy and
     Kendall's tau over 1-to-1 matched text blocks).
  3. Out-of-bubble / borderless SFX recall, optional precision, and SFX CER.

Zero third-party runtime dependencies (Python >= 3.10 stdlib only).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SFX_ROLES: frozenset[str] = frozenset(
    {
        "sfx",
        "borderless_sfx",
        "outside_bubble_sfx",
        "handwritten_sfx",
        "brush_sfx_title",
        "onomatopoeia",
        "sound_effect",
    }
)

_WHITESPACE_RE = re.compile(r"\s+")
_PUNCT_CATEGORIES = frozenset({"Pc", "Pd", "Pe", "Pf", "Pi", "Po", "Ps"})
ALLOWED_LANGUAGES: frozenset[str] = frozenset({"ja", "ko", "zh-tw", "en"})
ALLOWED_READING_DIRECTIONS: frozenset[str] = frozenset(
    {"rtl_vertical", "ltr_top_to_bottom", "rtl", "ltr"}
)
ALLOWED_DIFFICULTY_TAGS: frozenset[str] = frozenset(
    {
        "vertical_jp",
        "screentone_overlap",
        "borderless_sfx",
        "handwritten_margin",
        "brush_calligraphy",
        "full_color_manhwa",
        "furigana_ruby",
        "overlapping_bubbles",
        "cross_gutter_bleed",
        "gradient_translucent_sfx",
        "traditional_zh_manhua",
        "traditional_zh_vertical",
        "lowres_noisy_scan",
        "western_comic_italic",
        "curved_sfx",
    }
)
ALLOWED_LICENSES: frozenset[str] = frozenset({"CC0-1.0", "Public Domain (PD-US-not-renewed)"})


@dataclass(frozen=True)
class TextBlock:
    """Normalized representation of a single ground-truth or predicted text block."""

    text: str
    order: int
    role: str = "dialogue"
    outside_bubble: bool = False
    writing_direction: str | None = None
    block_id: str | None = None

    @property
    def is_sfx_or_outside(self) -> bool:
        return self.outside_bubble or self.role.strip().lower() in SFX_ROLES


@dataclass(frozen=True)
class GroundTruthSample:
    sample_id: str
    image: str
    image_sha256: str | None
    language: str
    reading_direction: str
    difficulty_tags: tuple[str, ...]
    blocks: tuple[TextBlock, ...]


@dataclass(frozen=True)
class PredictionSample:
    sample_id: str
    blocks: tuple[TextBlock, ...]


@dataclass
class SampleMetrics:
    sample_id: str
    language: str
    difficulty_tags: list[str]
    ref_chars: int
    edit_distance: int
    cer: float
    gt_block_count: int
    pred_block_count: int
    matched_block_count: int
    reading_order_pairs: int
    reading_order_pairwise_accuracy: float | None
    reading_order_kendall_tau: float | None
    gt_sfx_count: int
    matched_sfx_count: int
    sfx_recall: float | None
    pred_sfx_count: int | None
    sfx_precision: float | None
    sfx_edit_distance: int
    sfx_ref_chars: int
    sfx_cer: float | None


@dataclass
class EvaluationReport:
    dataset_samples: int
    evaluated_samples: int
    missing_predictions: list[str]
    normalization: dict[str, Any]
    match_cer_threshold: float
    micro_cer: float | None
    macro_cer: float | None
    total_edit_distance: int
    total_ref_chars: int
    reading_order_evaluated_samples: int
    reading_order_pairwise_accuracy_micro: float | None
    reading_order_kendall_tau_macro: float | None
    sfx_total_gt: int
    sfx_matched_gt: int
    sfx_recall: float | None
    sfx_precision: float | None
    sfx_micro_cer: float | None
    by_difficulty_tag: dict[str, dict[str, Any]] = field(default_factory=dict)
    by_language: dict[str, dict[str, Any]] = field(default_factory=dict)
    per_sample: list[dict[str, Any]] = field(default_factory=list)
    sfx_tagged_matched_gt: int = 0
    sfx_total_pred: int = 0
    sfx_type_recall: float | None = None


def normalize_text(
    text: str,
    *,
    unicode_form: str = "NFKC",
    strip_whitespace: bool = True,
    strip_punctuation: bool = False,
) -> str:
    """Normalize OCR text deterministically for fair CJK/JP/KR character comparison."""
    out = text or ""
    if unicode_form and unicode_form.upper() != "NONE":
        out = unicodedata.normalize(unicode_form.upper(), out)
    if strip_whitespace:
        out = _WHITESPACE_RE.sub("", out)
    else:
        out = _WHITESPACE_RE.sub(" ", out).strip()
    if strip_punctuation:
        out = "".join(ch for ch in out if unicodedata.category(ch) not in _PUNCT_CATEGORIES)
    return out


def levenshtein_distance(ref: str, hyp: str) -> int:
    """Exact Wagner-Fischer Levenshtein edit distance in O(min(m, n)) space."""
    if ref == hyp:
        return 0
    if not ref:
        return len(hyp)
    if not hyp:
        return len(ref)
    if len(ref) < len(hyp):
        ref, hyp = hyp, ref
    prev = list(range(len(hyp) + 1))
    for i, rc in enumerate(ref, start=1):
        curr = [i] + [0] * len(hyp)
        for j, hc in enumerate(hyp, start=1):
            cost = 0 if rc == hc else 1
            curr[j] = min(
                prev[j] + 1,      # deletion
                curr[j - 1] + 1,  # insertion
                prev[j - 1] + cost,  # substitution
            )
        prev = curr
    return prev[-1]


def compute_cer(ref: str, hyp: str) -> tuple[int, int, float]:
    """Return (edit_distance, ref_len, cer)."""
    dist = levenshtein_distance(ref, hyp)
    ref_len = len(ref)
    if ref_len == 0:
        return dist, 0, 0.0 if dist == 0 else 1.0
    return dist, ref_len, dist / ref_len


def _parse_block(raw: Any, default_idx: int) -> TextBlock:
    if isinstance(raw, str):
        return TextBlock(text=raw, order=default_idx)
    if not isinstance(raw, dict):
        raise ValueError(f"Block entry must be an object or string, got {type(raw).__name__}")
    text = str(raw.get("text") if raw.get("text") is not None else raw.get("gt_text", ""))
    order_raw = raw.get("reading_order", raw.get("order", default_idx))
    order = int(order_raw) if order_raw is not None else default_idx
    role = str(
        raw.get("role")
        or raw.get("kind")
        or raw.get("region_type")
        or raw.get("category")
        or "dialogue"
    )
    if "is_sfx" in raw and raw["is_sfx"] is not None:
        is_sfx = bool(raw["is_sfx"])
    elif "outside_bubble" in raw and raw["outside_bubble"] is not None:
        is_sfx = bool(raw["outside_bubble"])
    else:
        is_sfx = role.strip().lower() in SFX_ROLES
    return TextBlock(
        text=text,
        order=order,
        role=role,
        outside_bubble=is_sfx,
        writing_direction=raw.get("writing_direction") or raw.get("orientation"),
        block_id=raw.get("block_id") or raw.get("region_id") or raw.get("id"),
    )


def _extract_raw_blocks(row: dict[str, Any]) -> list[Any]:
    for key in ("blocks", "regions", "annotations", "text_blocks", "lines"):
        val = row.get(key)
        if isinstance(val, list):
            return val
    if isinstance(row.get("text"), str):
        return [{"text": row["text"], "order": 0}]
    return []


def load_ground_truth(path: Path) -> list[GroundTruthSample]:
    """Load and validate ground_truth.jsonl."""
    samples: list[GroundTruthSample] = []
    seen_ids: set[str] = set()
    with path.open("r", encoding="utf-8") as fh:
        for line_no, raw_line in enumerate(fh, start=1):
            line = raw_line.strip()
            if not line:
                continue
            row = json.loads(line)
            sample_id = str(row.get("sample_id") or row.get("id") or "").strip()
            if not sample_id:
                raise ValueError(f"{path}:{line_no}: missing sample_id")
            if sample_id in seen_ids:
                raise ValueError(f"{path}:{line_no}: duplicate sample_id '{sample_id}'")
            seen_ids.add(sample_id)

            image = str(row.get("image_path") or row.get("image") or "").strip()
            image_sha256 = str(row.get("image_sha256") or "").strip() or None
            language = str(row.get("language") or row.get("lang") or "ja").strip().lower()
            reading_dir = str(
                row.get("reading_direction")
                or ("rtl" if language.startswith("ja") else "ltr")
            ).strip().lower()
            raw_tags = row.get("difficulty_tags") or row.get("tags") or []
            tags = tuple(str(t).strip() for t in raw_tags if str(t).strip())

            raw_blocks = _extract_raw_blocks(row)
            blocks = tuple(
                sorted(
                    (_parse_block(b, idx) for idx, b in enumerate(raw_blocks)),
                    key=lambda b: b.order,
                )
            )
            samples.append(
                GroundTruthSample(
                    sample_id=sample_id,
                    image=image,
                    image_sha256=image_sha256,
                    language=language,
                    reading_direction=reading_dir,
                    difficulty_tags=tags,
                    blocks=blocks,
                )
            )
    return samples


def load_predictions(path: Path) -> dict[str, PredictionSample]:
    """Load predictions.jsonl keyed by sample_id (rejecting duplicate sample_id rows)."""
    preds: dict[str, PredictionSample] = {}
    with path.open("r", encoding="utf-8") as fh:
        for line_no, raw_line in enumerate(fh, start=1):
            line = raw_line.strip()
            if not line:
                continue
            row = json.loads(line)
            sample_id = str(row.get("sample_id") or row.get("id") or "").strip()
            if not sample_id:
                raise ValueError(f"{path}:{line_no}: missing sample_id")
            if sample_id in preds:
                raise ValueError(f"{path}:{line_no}: duplicate sample_id '{sample_id}'")
            raw_blocks = _extract_raw_blocks(row)
            blocks = tuple(
                sorted(
                    (_parse_block(b, idx) for idx, b in enumerate(raw_blocks)),
                    key=lambda b: b.order,
                )
            )
            preds[sample_id] = PredictionSample(sample_id=sample_id, blocks=blocks)
    return preds


def validate_dataset(ground_truth_path: Path, dataset_root: Path | None = None) -> list[str]:
    """Verify ground_truth.jsonl structural, enum & image-file integrity. Returns list of error strings."""
    errors: list[str] = []
    root = dataset_root or ground_truth_path.parent
    try:
        samples = load_ground_truth(ground_truth_path)
    except Exception as exc:
        return [f"Failed to parse ground truth: {exc}"]

    if not samples:
        errors.append("Dataset contains 0 samples.")
        return errors

    raw_by_id: dict[str, dict[str, Any]] = {}
    with ground_truth_path.open("r", encoding="utf-8") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line:
                continue
            row = json.loads(line)
            sid = str(row.get("sample_id") or row.get("id") or "").strip()
            if sid:
                raw_by_id[sid] = row

    for s in samples:
        if s.language not in ALLOWED_LANGUAGES:
            errors.append(f"{s.sample_id}: unsupported language '{s.language}'")
        if s.reading_direction not in ALLOWED_READING_DIRECTIONS:
            errors.append(f"{s.sample_id}: unsupported reading_direction '{s.reading_direction}'")
        raw_row = raw_by_id.get(s.sample_id, {})
        if "license" in raw_row and raw_row["license"] not in ALLOWED_LICENSES:
            errors.append(f"{s.sample_id}: unsupported license '{raw_row['license']}'")
        if not s.image:
            errors.append(f"{s.sample_id}: missing image path")
        else:
            img_path = (root / s.image).resolve() if not Path(s.image).is_absolute() else Path(s.image)
            alt_path = (ground_truth_path.parent.parent / s.image).resolve()
            resolved_img = img_path if img_path.exists() else (alt_path if alt_path.exists() else None)
            if resolved_img is None:
                errors.append(f"{s.sample_id}: image file not found at '{s.image}'")
            elif s.image_sha256:
                actual_sha = hashlib.sha256(resolved_img.read_bytes()).hexdigest()
                if actual_sha != s.image_sha256:
                    errors.append(
                        f"{s.sample_id}: sha256 mismatch (expected {s.image_sha256}, got {actual_sha})"
                    )
        if not s.blocks:
            errors.append(f"{s.sample_id}: contains 0 ground-truth text blocks")
        if not s.difficulty_tags:
            errors.append(f"{s.sample_id}: missing difficulty_tags")
        else:
            unknown_tags = [t for t in s.difficulty_tags if t not in ALLOWED_DIFFICULTY_TAGS]
            if unknown_tags:
                errors.append(f"{s.sample_id}: unknown difficulty_tags {unknown_tags}")
        non_empty_chars = sum(len(normalize_text(b.text)) for b in s.blocks)
        if non_empty_chars == 0:
            errors.append(f"{s.sample_id}: all blocks have empty normalized text")
    return errors


def match_blocks_greedy(
    gt_blocks: tuple[TextBlock, ...],
    pred_blocks: tuple[TextBlock, ...],
    *,
    unicode_form: str = "NFKC",
    strip_whitespace: bool = True,
    strip_punctuation: bool = False,
    match_cer_threshold: float = 0.5,
) -> list[tuple[int, int, int, int, float]]:
    """Greedily match GT blocks to predicted blocks 1-to-1 by lowest CER <= threshold.

    Returns list of (gt_idx, pred_idx, edit_dist, ref_len, cer) sorted by gt_idx.
    """
    candidates: list[tuple[float, int, int, int, int]] = []
    norm_gt = [
        normalize_text(
            b.text,
            unicode_form=unicode_form,
            strip_whitespace=strip_whitespace,
            strip_punctuation=strip_punctuation,
        )
        for b in gt_blocks
    ]
    norm_pred = [
        normalize_text(
            b.text,
            unicode_form=unicode_form,
            strip_whitespace=strip_whitespace,
            strip_punctuation=strip_punctuation,
        )
        for b in pred_blocks
    ]

    for gi, gtxt in enumerate(norm_gt):
        if not gtxt:
            continue
        for pi, ptxt in enumerate(norm_pred):
            if not ptxt:
                continue
            dist, rlen, cer = compute_cer(gtxt, ptxt)
            if cer <= match_cer_threshold:
                candidates.append((cer, abs(gi - pi), gi, pi, dist))

    candidates.sort(key=lambda x: (x[0], x[1], x[2], x[3]))
    used_gt: set[int] = set()
    used_pred: set[int] = set()
    matches: list[tuple[int, int, int, int, float]] = []
    for cer, _gap, gi, pi, dist in candidates:
        if gi in used_gt or pi in used_pred:
            continue
        used_gt.add(gi)
        used_pred.add(pi)
        matches.append((gi, pi, dist, len(norm_gt[gi]), cer))

    matches.sort(key=lambda x: x[0])
    return matches


def compute_reading_order_metrics(
    matches: list[tuple[int, int, int, int, float]],
    *,
    gt_orders: tuple[int, ...] | list[int] | None = None,
    pred_orders: tuple[int, ...] | list[int] | None = None,
) -> tuple[int, float | None, float | None]:
    """Compute (num_pairs, pairwise_accuracy, kendall_tau) over matched (gt_idx, pred_idx).

    Tied order values (go_i == go_j or po_i == po_j) are excluded from concordant/discordant
    counts rather than counted as concordant.
    """
    n = len(matches)
    if n < 2:
        return 0, None, None
    concordant = 0
    discordant = 0
    for i in range(n):
        gi, pi = matches[i][0], matches[i][1]
        go_i = gt_orders[gi] if gt_orders is not None else gi
        po_i = pred_orders[pi] if pred_orders is not None else pi
        for j in range(i + 1, n):
            gj, pj = matches[j][0], matches[j][1]
            go_j = gt_orders[gj] if gt_orders is not None else gj
            po_j = pred_orders[pj] if pred_orders is not None else pj
            if go_i == go_j or po_i == po_j:
                continue
            if (go_i < go_j and po_i < po_j) or (go_i > go_j and po_i > po_j):
                concordant += 1
            else:
                discordant += 1
    total_pairs = concordant + discordant
    if total_pairs == 0:
        return 0, None, None
    pairwise_acc = concordant / total_pairs
    kendall_tau = (concordant - discordant) / total_pairs
    return total_pairs, pairwise_acc, kendall_tau


def evaluate(
    gt_samples: list[GroundTruthSample],
    predictions: dict[str, PredictionSample],
    *,
    unicode_form: str = "NFKC",
    strip_whitespace: bool = True,
    strip_punctuation: bool = False,
    match_cer_threshold: float = 0.5,
    evaluated_only: bool = False,
) -> EvaluationReport:
    """Evaluate predictions against ground-truth samples and produce a full report."""
    active_gt = (
        [gt for gt in gt_samples if gt.sample_id in predictions]
        if evaluated_only
        else gt_samples
    )
    per_sample_objs: list[SampleMetrics] = []
    raw_cers: list[float] = []
    missing_preds: list[str] = []

    total_ed = 0
    total_ref = 0
    total_ro_pairs = 0
    total_ro_concordant = 0
    ro_taus: list[float] = []

    sfx_total_gt = 0
    sfx_matched_gt = 0
    sfx_total_pred = 0
    sfx_matched_pred_tagged = 0
    any_pred_sfx_annotated = False
    sfx_ed_sum = 0
    sfx_ref_sum = 0

    tag_buckets: dict[str, dict[str, Any]] = {}
    lang_buckets: dict[str, dict[str, Any]] = {}

    for gt in active_gt:
        pred = predictions.get(gt.sample_id)
        if pred is None:
            missing_preds.append(gt.sample_id)
            pred_blocks: tuple[TextBlock, ...] = ()
        else:
            pred_blocks = pred.blocks

        # 1. Full-page concatenated reading-order CER
        ref_full = normalize_text(
            "".join(b.text for b in gt.blocks),
            unicode_form=unicode_form,
            strip_whitespace=strip_whitespace,
            strip_punctuation=strip_punctuation,
        )
        hyp_full = normalize_text(
            "".join(b.text for b in pred_blocks),
            unicode_form=unicode_form,
            strip_whitespace=strip_whitespace,
            strip_punctuation=strip_punctuation,
        )
        ed, rlen, cer = compute_cer(ref_full, hyp_full)
        raw_cers.append(cer)
        total_ed += ed
        total_ref += rlen

        # 2. Block-level alignment for reading-order & SFX metrics
        matches = match_blocks_greedy(
            gt.blocks,
            pred_blocks,
            unicode_form=unicode_form,
            strip_whitespace=strip_whitespace,
            strip_punctuation=strip_punctuation,
            match_cer_threshold=match_cer_threshold,
        )
        ro_pairs, ro_acc, ro_tau = compute_reading_order_metrics(
            matches,
            gt_orders=[b.order for b in gt.blocks],
            pred_orders=[b.order for b in pred_blocks],
        )
        if ro_pairs > 0 and ro_acc is not None and ro_tau is not None:
            total_ro_pairs += ro_pairs
            total_ro_concordant += round(ro_acc * ro_pairs)
            ro_taus.append(ro_tau)

        # 3. Out-of-bubble / borderless SFX recall, optional precision, and CER
        gt_sfx_indices = {i for i, b in enumerate(gt.blocks) if b.is_sfx_or_outside}
        pred_sfx_indices = {i for i, b in enumerate(pred_blocks) if b.is_sfx_or_outside}
        if pred_sfx_indices:
            any_pred_sfx_annotated = True

        matched_by_gt = {gi: (pi, dist, blen) for gi, pi, dist, blen, _ in matches}
        sample_sfx_matched = 0
        sample_sfx_ed = 0
        sample_sfx_ref = 0
        sample_sfx_pred_hit = 0
        for gi in gt_sfx_indices:
            if gi in matched_by_gt:
                pi, dist, blen = matched_by_gt[gi]
                sample_sfx_matched += 1
                sample_sfx_ed += dist
                sample_sfx_ref += blen
                if pi in pred_sfx_indices:
                    sample_sfx_pred_hit += 1

        sfx_total_gt += len(gt_sfx_indices)
        sfx_matched_gt += sample_sfx_matched
        sfx_ed_sum += sample_sfx_ed
        sfx_ref_sum += sample_sfx_ref
        sfx_total_pred += len(pred_sfx_indices)
        sfx_matched_pred_tagged += sample_sfx_pred_hit

        sample_sfx_recall = (
            sample_sfx_matched / len(gt_sfx_indices) if gt_sfx_indices else None
        )
        sample_sfx_precision = (
            sample_sfx_pred_hit / len(pred_sfx_indices) if pred_sfx_indices else None
        )
        sample_sfx_cer = (
            sample_sfx_ed / sample_sfx_ref if sample_sfx_ref > 0 else None
        )

        sm = SampleMetrics(
            sample_id=gt.sample_id,
            language=gt.language,
            difficulty_tags=list(gt.difficulty_tags),
            ref_chars=rlen,
            edit_distance=ed,
            cer=round(cer, 6),
            gt_block_count=len(gt.blocks),
            pred_block_count=len(pred_blocks),
            matched_block_count=len(matches),
            reading_order_pairs=ro_pairs,
            reading_order_pairwise_accuracy=round(ro_acc, 6) if ro_acc is not None else None,
            reading_order_kendall_tau=round(ro_tau, 6) if ro_tau is not None else None,
            gt_sfx_count=len(gt_sfx_indices),
            matched_sfx_count=sample_sfx_matched,
            sfx_recall=round(sample_sfx_recall, 6) if sample_sfx_recall is not None else None,
            pred_sfx_count=len(pred_sfx_indices) if pred_sfx_indices else None,
            sfx_precision=round(sample_sfx_precision, 6) if sample_sfx_precision is not None else None,
            sfx_edit_distance=sample_sfx_ed,
            sfx_ref_chars=sample_sfx_ref,
            sfx_cer=round(sample_sfx_cer, 6) if sample_sfx_cer is not None else None,
        )
        per_sample_objs.append(sm)

        # Accumulate per-tag & per-language buckets
        for tag in gt.difficulty_tags:
            b = tag_buckets.setdefault(tag, {"samples": 0, "edit_distance": 0, "ref_chars": 0, "ro_taus": []})
            b["samples"] += 1
            b["edit_distance"] += ed
            b["ref_chars"] += rlen
            if ro_tau is not None:
                b["ro_taus"].append(ro_tau)

        lb = lang_buckets.setdefault(gt.language, {"samples": 0, "edit_distance": 0, "ref_chars": 0, "ro_taus": []})
        lb["samples"] += 1
        lb["edit_distance"] += ed
        lb["ref_chars"] += rlen
        if ro_tau is not None:
            lb["ro_taus"].append(ro_tau)

    def _finalize_buckets(raw: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for k in sorted(raw):
            b = raw[k]
            rc = b["ref_chars"]
            taus = b["ro_taus"]
            out[k] = {
                "samples": b["samples"],
                "ref_chars": rc,
                "edit_distance": b["edit_distance"],
                "micro_cer": round(b["edit_distance"] / rc, 6) if rc > 0 else None,
                "reading_order_kendall_tau_macro": (
                    round(sum(taus) / len(taus), 6) if taus else None
                ),
            }
        return out

    micro_cer = round(total_ed / total_ref, 6) if total_ref > 0 else None
    macro_cer = (
        round(sum(raw_cers) / len(raw_cers), 6)
        if raw_cers
        else None
    )
    ro_pairwise_micro = (
        round(total_ro_concordant / total_ro_pairs, 6) if total_ro_pairs > 0 else None
    )
    ro_tau_macro = round(sum(ro_taus) / len(ro_taus), 6) if ro_taus else None
    sfx_recall = round(sfx_matched_gt / sfx_total_gt, 6) if sfx_total_gt > 0 else None
    sfx_type_recall = (
        round(sfx_matched_pred_tagged / sfx_total_gt, 6)
        if any_pred_sfx_annotated and sfx_total_gt > 0
        else None
    )
    sfx_precision = (
        round(sfx_matched_pred_tagged / sfx_total_pred, 6)
        if any_pred_sfx_annotated and sfx_total_pred > 0
        else None
    )
    sfx_micro_cer = round(sfx_ed_sum / sfx_ref_sum, 6) if sfx_ref_sum > 0 else None

    return EvaluationReport(
        dataset_samples=len(active_gt),
        evaluated_samples=len(active_gt) - len(missing_preds),
        missing_predictions=missing_preds,
        normalization={
            "unicode_form": unicode_form,
            "strip_whitespace": strip_whitespace,
            "strip_punctuation": strip_punctuation,
        },
        match_cer_threshold=match_cer_threshold,
        micro_cer=micro_cer,
        macro_cer=macro_cer,
        total_edit_distance=total_ed,
        total_ref_chars=total_ref,
        reading_order_evaluated_samples=len(ro_taus),
        reading_order_pairwise_accuracy_micro=ro_pairwise_micro,
        reading_order_kendall_tau_macro=ro_tau_macro,
        sfx_total_gt=sfx_total_gt,
        sfx_matched_gt=sfx_matched_gt,
        sfx_recall=sfx_recall,
        sfx_precision=sfx_precision,
        sfx_micro_cer=sfx_micro_cer,
        by_difficulty_tag=_finalize_buckets(tag_buckets),
        by_language=_finalize_buckets(lang_buckets),
        per_sample=[s.__dict__ for s in per_sample_objs],
        sfx_tagged_matched_gt=sfx_matched_pred_tagged,
        sfx_total_pred=sfx_total_pred,
        sfx_type_recall=sfx_type_recall,
    )


def format_markdown_report(report: EvaluationReport) -> str:
    """Render a clean Markdown summary table from an EvaluationReport."""
    def _fmt(v: float | None, pct: bool = False) -> str:
        if v is None:
            return "N/A"
        return f"{v * 100:.2f}%" if pct else f"{v:.4f}"

    lines = [
        "# Manga-OCR-Bench Evaluation Report",
        "",
        "## Overall Summary",
        "",
        "| Metric | Value |",
        "| :--- | ---: |",
        f"| Samples Evaluated | {report.evaluated_samples} / {report.dataset_samples} |",
        f"| Micro CER (corpus) | {_fmt(report.micro_cer, pct=True)} ({report.total_edit_distance} / {report.total_ref_chars} chars) |",
        f"| Macro CER (mean per page) | {_fmt(report.macro_cer, pct=True)} |",
        f"| Reading-Order Pairwise Accuracy | {_fmt(report.reading_order_pairwise_accuracy_micro, pct=True)} ({report.reading_order_evaluated_samples} pages) |",
        f"| Reading-Order Kendall's τ | {_fmt(report.reading_order_kendall_tau_macro)} |",
        f"| Out-of-Bubble / SFX Text-Recovery Recall | {_fmt(report.sfx_recall, pct=True)} ({report.sfx_matched_gt} / {report.sfx_total_gt}) |",
        f"| Out-of-Bubble / SFX Type Classification Recall | {_fmt(report.sfx_type_recall, pct=True)}{f' ({report.sfx_tagged_matched_gt} / {report.sfx_total_gt})' if report.sfx_type_recall is not None else ''} |",
        f"| Out-of-Bubble / SFX Precision | {_fmt(report.sfx_precision, pct=True)}{f' ({report.sfx_tagged_matched_gt} / {report.sfx_total_pred})' if report.sfx_precision is not None else ''} |",
        f"| Matched SFX Micro CER | {_fmt(report.sfx_micro_cer, pct=True)} |",
        "",
        "## Breakdown by Difficulty Tag",
        "",
        "| Difficulty Tag | Samples | Ref Chars | Micro CER | Kendall's τ |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ]
    for tag, d in report.by_difficulty_tag.items():
        lines.append(
            f"| `{tag}` | {d['samples']} | {d['ref_chars']} | {_fmt(d['micro_cer'], pct=True)} | {_fmt(d['reading_order_kendall_tau_macro'])} |"
        )

    lines.extend(
        [
            "",
            "## Breakdown by Language",
            "",
            "| Language | Samples | Ref Chars | Micro CER | Kendall's τ |",
            "| :--- | ---: | ---: | ---: | ---: |",
        ]
    )
    for lang, d in report.by_language.items():
        lines.append(
            f"| `{lang}` | {d['samples']} | {d['ref_chars']} | {_fmt(d['micro_cer'], pct=True)} | {_fmt(d['reading_order_kendall_tau_macro'])} |"
        )
    return "\n".join(lines) + "\n"


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Evaluate manga/manhwa OCR predictions against Manga-OCR-Bench ground truth."
    )
    p.add_argument("--ground-truth", type=Path, required=True, help="Path to ground_truth.jsonl")
    p.add_argument("--predictions", type=Path, help="Path to predictions.jsonl")
    p.add_argument("--validate-only", action="store_true", help="Validate ground_truth.jsonl and images only")
    p.add_argument("--dataset-root", type=Path, default=None, help="Base directory for relative image paths")
    p.add_argument("--unicode-form", default="NFKC", choices=["NFKC", "NFC", "NONE"], help="Unicode normalization")
    p.add_argument("--keep-whitespace", action="store_true", help="Keep collapsed spaces instead of stripping whitespace")
    p.add_argument("--strip-punctuation", action="store_true", help="Strip Unicode punctuation before CER")
    p.add_argument("--match-cer-threshold", type=float, default=0.5, help="Max block CER for 1-to-1 alignment")
    p.add_argument(
        "--evaluated-only",
        action="store_true",
        help="Score only ground-truth samples present in --predictions (for language-subset baselines).",
    )
    p.add_argument("--report-json", type=Path, default=None, help="Optional path to write JSON report")
    p.add_argument("--report-md", type=Path, default=None, help="Optional path to write Markdown report")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    if args.validate_only:
        errors = validate_dataset(args.ground_truth, args.dataset_root)
        if errors:
            for e in errors:
                print(f"ERROR: {e}", file=sys.stderr)
            return 1
        samples = load_ground_truth(args.ground_truth)
        print(f"OK: validated {len(samples)} samples in {args.ground_truth}")
        return 0

    if not args.predictions:
        print("ERROR: --predictions is required unless --validate-only is set", file=sys.stderr)
        return 2

    gt = load_ground_truth(args.ground_truth)
    preds = load_predictions(args.predictions)
    report = evaluate(
        gt,
        preds,
        unicode_form=args.unicode_form,
        strip_whitespace=not args.keep_whitespace,
        strip_punctuation=args.strip_punctuation,
        match_cer_threshold=args.match_cer_threshold,
        evaluated_only=args.evaluated_only,
    )
    md = format_markdown_report(report)
    print(md)
    if args.report_json:
        args.report_json.parent.mkdir(parents=True, exist_ok=True)
        args.report_json.write_text(
            json.dumps(report.__dict__, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    if args.report_md:
        args.report_md.parent.mkdir(parents=True, exist_ok=True)
        args.report_md.write_text(md, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
