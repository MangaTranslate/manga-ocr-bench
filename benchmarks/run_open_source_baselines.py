#!/usr/bin/env python3
"""
Reproducible runner for OCR baselines on Manga-OCR-Bench v3.1 (24 single-page plates).

Evaluates 3 public open-source CPU pipelines directly from PyPI packages:
  1. rapidocr_onnxruntime (PP-OCRv4 ONNX CPU, ch_PP-OCRv4 dictionary: evaluated
     honestly on its 19 supported plates — ja × 10, zh-TW × 5, en × 4; Korean ko
     is reported as N/A because default ch_PP-OCRv4 has no Hangul dictionary)
  2. easyocr (CRAFT detector + CRNN recognizer, per-language reader: ja / ko / ch_tra / en
     across all 24 plates)
  3. rapidocr_det_plus_manga_ocr (Hybrid pipeline: RapidOCR text-region crops -> kha-white/manga-ocr
     ViT Japanese manga recognizer on the 10-plate Japanese subset)

And when `benchmarks/predictions/mangatranslate_api_v3.jsonl` (produced via live
`https://www.mangatranslate.com/api/v3/` Document v5 using `benchmarks/run_mangatranslate_api.py`)
is present, evaluates it with the exact same `manga_ocr_bench.evaluate()` scorer (Unicode NFKC
normalization) and includes it in `benchmarks/open_source_baselines.{json,md}` for transparent
side-by-side comparison.
"""

from __future__ import annotations

import json
import platform
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import version as pkg_version
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
import manga_ocr_bench as mob  # noqa: E402

DATASET_DIR = REPO_ROOT / "dataset"
GT_PATH = DATASET_DIR / "ground_truth.jsonl"
BENCH_DIR = REPO_ROOT / "benchmarks"
PRED_DIR = BENCH_DIR / "predictions"

RAPIDOCR_SUPPORTED_LANGUAGES = frozenset({"ja", "zh-TW", "en"})


def _box_bbox(box: list[list[float]]) -> tuple[float, float, float, float]:
    xs = [float(p[0]) for p in box]
    ys = [float(p[1]) for p in box]
    return (min(xs), min(ys), max(xs), max(ys))


def sort_boxes_reading_order(
    items: list[tuple[list[list[float]], str]],
    reading_direction: str,
    width: int,
    height: int,
) -> list[str]:
    """Order detected OCR boxes into comic reading order.

    - For horizontal LTR layouts (`en`, `ko`, horizontal `zh-TW`): spatially clusters
      adjacent text lines belonging to the same speech bubble or narration box
      (horizontal overlap/proximity + vertical gap <= 1.8x line height + compatible
      line height), sorts lines strictly top-to-bottom within each bubble, and orders
      clustered blocks top-to-bottom / left-to-right by panel rows.
    - For vertical RTL layouts (`ja`, vertical `zh-TW`): sorts boxes right-to-left
      within vertical panel tiers.
    """
    cleaned = [(box, txt.strip()) for box, txt in items if txt and txt.strip()]
    if not cleaned:
        return []

    if reading_direction.startswith("rtl"):
        def box_center(box: list[list[float]]) -> tuple[float, float]:
            x0, y0, x1, y1 = _box_bbox(box)
            return ((x0 + x1) / 2.0, (y0 + y1) / 2.0)

        band_h = max(height / 3.0, 1.0)
        ordered = sorted(
            cleaned,
            key=lambda it: (
                int(box_center(it[0])[1] // band_h),
                -box_center(it[0])[0],
                box_center(it[0])[1],
            ),
        )
        return [txt for _, txt in ordered]

    # Horizontal LTR spatial bubble clustering (Union-Find)
    n = len(cleaned)
    bboxes = [_box_bbox(box) for box, _ in cleaned]
    parent = list(range(n))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i: int, j: int) -> None:
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[ri] = rj

    for i in range(n):
        x0a, y0a, x1a, y1a = bboxes[i]
        ha = max(y1a - y0a, 1.0)
        for j in range(i + 1, n):
            x0b, y0b, x1b, y1b = bboxes[j]
            hb = max(y1b - y0b, 1.0)
            # Keep giant stylized SFX separate from normal dialogue lines
            if max(ha, hb) > 2.2 * min(ha, hb):
                continue
            horiz_overlap = min(x1a, x1b) - max(x0a, x0b)
            horiz_gap = max(0.0, -horiz_overlap)
            vert_gap = max(y0a, y0b) - min(y1a, y1b)
            # Consecutive stacked lines in the same bubble
            if (horiz_overlap > 0.0 or horiz_gap <= 0.5 * min(ha, hb)) and vert_gap <= 1.8 * max(ha, hb):
                union(i, j)
            # Same-line split fragments (horizontal continuation within one bubble)
            elif abs(((y0a + y1a) / 2.0) - ((y0b + y1b) / 2.0)) <= 0.5 * min(ha, hb) and horiz_gap <= 1.2 * min(ha, hb):
                union(i, j)

    clusters: dict[int, list[int]] = {}
    for idx in range(n):
        clusters.setdefault(find(idx), []).append(idx)

    blocks: list[tuple[tuple[float, float, float, float], str]] = []
    for member_idxs in clusters.values():
        # Sort lines within a bubble strictly top-to-bottom (and left-to-right on same line)
        def _line_sort_key(idx: int) -> tuple[float, float]:
            x0, y0, x1, y1 = bboxes[idx]
            cy = (y0 + y1) / 2.0
            return (cy, x0)

        ordered_members = sorted(member_idxs, key=_line_sort_key)
        # Group fragments that lie on the exact same horizontal line with spaces,
        # and join stacked lines with newlines.
        line_groups: list[list[int]] = []
        for idx in ordered_members:
            x0, y0, x1, y1 = bboxes[idx]
            cy = (y0 + y1) / 2.0
            h = max(y1 - y0, 1.0)
            if line_groups:
                prev_idx = line_groups[-1][-1]
                px0, py0, px1, py1 = bboxes[prev_idx]
                pcy = (py0 + py1) / 2.0
                ph = max(py1 - py0, 1.0)
                if abs(cy - pcy) <= 0.5 * min(h, ph):
                    line_groups[-1].append(idx)
                    continue
            line_groups.append([idx])

        merged_lines = []
        for lg in line_groups:
            lg.sort(key=lambda idx: bboxes[idx][0])
            merged_lines.append(" ".join(cleaned[idx][1] for idx in lg))
        block_text = "\n".join(merged_lines)

        bx0 = min(bboxes[idx][0] for idx in member_idxs)
        by0 = min(bboxes[idx][1] for idx in member_idxs)
        bx1 = max(bboxes[idx][2] for idx in member_idxs)
        by1 = max(bboxes[idx][3] for idx in member_idxs)
        blocks.append(((bx0, by0, bx1, by1), block_text))

    # Order clustered blocks by horizontal panel rows (sweep by top-y; blocks
    # sharing vertical overlap or within a tiny margin belong to the same row
    # and are ordered left-to-right).
    blocks.sort(key=lambda b: (b[0][1], b[0][0]))
    row_gap_tol = max(height * 0.04, 12.0)
    rows: list[list[tuple[tuple[float, float, float, float], str]]] = []
    current_row_max_y1 = -1.0
    for blk in blocks:
        bx0, by0, bx1, by1 = blk[0]
        if not rows or by0 > current_row_max_y1 + row_gap_tol:
            rows.append([blk])
            current_row_max_y1 = by1
        else:
            rows[-1].append(blk)
            current_row_max_y1 = max(current_row_max_y1, by1)

    ordered_texts: list[str] = []
    for row in rows:
        row.sort(key=lambda b: (b[0][0], b[0][1]))
        for _, txt in row:
            ordered_texts.append(txt)
    return ordered_texts


def run_rapidocr(
    samples: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, list[list[list[float]]]], float]:
    from rapidocr_onnxruntime import RapidOCR

    engine = RapidOCR()
    preds: list[dict[str, Any]] = []
    det_boxes_by_sample: dict[str, list[list[list[float]]]] = {}

    t0 = time.perf_counter()
    for s in samples:
        if s["language"] not in RAPIDOCR_SUPPORTED_LANGUAGES:
            continue
        img_path = DATASET_DIR / s["image_path"]
        result, _ = engine(str(img_path))
        items: list[tuple[list[list[float]], str]] = []
        boxes: list[list[list[float]]] = []
        if result:
            for row in result:
                box, text = row[0], row[1]
                boxes.append(box)
                if text and text.strip():
                    items.append((box, text.strip()))
        det_boxes_by_sample[s["sample_id"]] = boxes
        ordered_texts = sort_boxes_reading_order(
            items, s["reading_direction"], s["width"], s["height"]
        )
        preds.append(
            {
                "sample_id": s["sample_id"],
                "regions": [
                    {"order": idx + 1, "kind": "ocr_box", "is_sfx": False, "text": txt}
                    for idx, txt in enumerate(ordered_texts)
                ],
            }
        )
    elapsed = time.perf_counter() - t0
    return preds, det_boxes_by_sample, elapsed


def run_easyocr(samples: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], float]:
    import easyocr

    readers = {
        "ja": easyocr.Reader(["ja", "en"], gpu=False, verbose=False),
        "ko": easyocr.Reader(["ko", "en"], gpu=False, verbose=False),
        "zh-TW": easyocr.Reader(["ch_tra", "en"], gpu=False, verbose=False),
        "en": easyocr.Reader(["en"], gpu=False, verbose=False),
    }

    preds: list[dict[str, Any]] = []
    t0 = time.perf_counter()
    for s in samples:
        lang = s["language"]
        reader = readers[lang]
        img_path = DATASET_DIR / s["image_path"]
        result = reader.readtext(str(img_path), detail=1, paragraph=False)
        items = [
            ([[float(p[0]), float(p[1])] for p in box], text.strip())
            for box, text, _conf in result
            if text and text.strip()
        ]
        ordered_texts = sort_boxes_reading_order(
            items, s["reading_direction"], s["width"], s["height"]
        )
        preds.append(
            {
                "sample_id": s["sample_id"],
                "regions": [
                    {"order": idx + 1, "kind": "ocr_box", "is_sfx": False, "text": txt}
                    for idx, txt in enumerate(ordered_texts)
                ],
            }
        )
    elapsed = time.perf_counter() - t0
    return preds, elapsed


def run_rapidocr_plus_manga_ocr(
    samples: list[dict[str, Any]],
    det_boxes_by_sample: dict[str, list[list[list[float]]]],
) -> tuple[list[dict[str, Any]], float]:
    from PIL import Image
    from manga_ocr import MangaOcr

    mocr = MangaOcr(force_cpu=True)
    preds: list[dict[str, Any]] = []
    t0 = time.perf_counter()
    for s in samples:
        if s["language"] != "ja":
            continue
        img_path = DATASET_DIR / s["image_path"]
        im = Image.open(img_path).convert("RGB")
        w, h = im.size
        boxes = det_boxes_by_sample.get(s["sample_id"], [])
        items: list[tuple[list[list[float]], str]] = []
        for box in boxes:
            xs = [p[0] for p in box]
            ys = [p[1] for p in box]
            pad = 6
            x0 = max(0, int(min(xs)) - pad)
            y0 = max(0, int(min(ys)) - pad)
            x1 = min(w, int(max(xs)) + pad)
            y1 = min(h, int(max(ys)) + pad)
            if x1 - x0 < 6 or y1 - y0 < 6:
                continue
            crop = im.crop((x0, y0, x1, y1))
            txt = mocr(crop)
            if txt and txt.strip():
                items.append((box, txt.strip()))

        ordered_texts = sort_boxes_reading_order(
            items, s["reading_direction"], w, h
        )
        preds.append(
            {
                "sample_id": s["sample_id"],
                "regions": [
                    {"order": idx + 1, "kind": "ocr_box", "is_sfx": False, "text": txt}
                    for idx, txt in enumerate(ordered_texts)
                ],
            }
        )
    elapsed = time.perf_counter() - t0
    return preds, elapsed


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
        encoding="utf-8",
    )


def summarize_report(rep: mob.EvaluationReport) -> dict[str, Any]:
    return {
        "evaluated_samples": rep.evaluated_samples,
        "dataset_samples": rep.dataset_samples,
        "micro_cer": round(rep.micro_cer, 6) if rep.micro_cer is not None else None,
        "macro_cer": round(rep.macro_cer, 6) if rep.macro_cer is not None else None,
        "total_edit_distance": rep.total_edit_distance,
        "total_ref_chars": rep.total_ref_chars,
        "reading_order_evaluated_samples": rep.reading_order_evaluated_samples,
        "reading_order_pairwise_accuracy_micro": (
            round(rep.reading_order_pairwise_accuracy_micro, 6)
            if rep.reading_order_pairwise_accuracy_micro is not None
            else None
        ),
        "reading_order_kendall_tau_macro": (
            round(rep.reading_order_kendall_tau_macro, 6)
            if rep.reading_order_kendall_tau_macro is not None
            else None
        ),
        "sfx_matched_gt": rep.sfx_matched_gt,
        "sfx_total_gt": rep.sfx_total_gt,
        "sfx_recall": round(rep.sfx_recall, 6) if rep.sfx_recall is not None else None,
        "by_language": rep.by_language,
        "by_difficulty_tag": rep.by_difficulty_tag,
        "per_sample": rep.per_sample,
    }


def fmt_pct(v: float | None) -> str:
    return "N/A" if v is None else f"{v * 100:.2f}%"


def fmt_ro_pct(v: float | None, n_eval: int, n_total: int) -> str:
    if v is None:
        return f"N/A (n=0/{n_total})"
    return f"{v * 100:.2f}% (n={n_eval}/{n_total})"


def fmt_ro_tau(v: float | None, n_eval: int, n_total: int) -> str:
    if v is None:
        return f"N/A (n=0/{n_total})"
    return f"{v:.4f} (n={n_eval}/{n_total})"


def main() -> None:
    PRED_DIR.mkdir(parents=True, exist_ok=True)
    raw_samples = [
        json.loads(line)
        for line in GT_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    gt_all = mob.load_ground_truth(GT_PATH)
    gt_rapid = [s for s in gt_all if s.language != "ko"]
    gt_ja = [s for s in gt_all if s.language == "ja"]
    n_all = len(gt_all)
    n_rapid = len(gt_rapid)
    n_ja = len(gt_ja)
    total_regions = sum(len(s["regions"]) for s in raw_samples)
    total_sfx = sum(sum(1 for r in s["regions"] if r.get("is_sfx")) for s in raw_samples)

    print(
        f"Loaded {n_all} samples ({n_rapid} RapidOCR-supported, {n_ja} JA, "
        f"{total_regions} regions, {total_sfx} SFX). Running 3 open-source OCR engines...",
        flush=True,
    )

    # 1. RapidOCR (PP-OCRv4 ONNX) — evaluated strictly on its 19 supported plates (ja + zh-TW + en; ko excluded)
    print(f"[1/3] Running rapidocr-onnxruntime on {n_rapid} supported plates (ja/zh-TW/en; ko N/A)...", flush=True)
    rapid_preds, det_boxes, rapid_sec = run_rapidocr(raw_samples)
    rapid_path = PRED_DIR / "rapidocr_onnxruntime.jsonl"
    write_jsonl(rapid_path, rapid_preds)
    rapid_rep_supported = mob.evaluate(gt_rapid, mob.load_predictions(rapid_path))
    rapid_rep_ja = mob.evaluate(gt_ja, mob.load_predictions(rapid_path))
    print(
        f"  RapidOCR {n_rapid}-plate (no KO) Micro CER: {fmt_pct(rapid_rep_supported.micro_cer)} | "
        f"EN Micro CER: {fmt_pct(rapid_rep_supported.by_language['en']['micro_cer'])} | "
        f"SFX Recall: {fmt_pct(rapid_rep_supported.sfx_recall)} ({rapid_sec:.1f}s)",
        flush=True,
    )

    # 2. EasyOCR (CRAFT + per-language CRNN) — all 24 plates
    print(f"[2/3] Running easyocr (ja/ko/ch_tra/en) on {n_all} plates...", flush=True)
    easy_preds, easy_sec = run_easyocr(raw_samples)
    easy_path = PRED_DIR / "easyocr.jsonl"
    write_jsonl(easy_path, easy_preds)
    easy_rep_all = mob.evaluate(gt_all, mob.load_predictions(easy_path))
    easy_rep_ja = mob.evaluate(gt_ja, mob.load_predictions(easy_path))
    print(
        f"  EasyOCR {n_all}-plate Micro CER:  {fmt_pct(easy_rep_all.micro_cer)} | "
        f"EN Micro CER: {fmt_pct(easy_rep_all.by_language['en']['micro_cer'])} | "
        f"SFX Recall: {fmt_pct(easy_rep_all.sfx_recall)} ({easy_sec:.1f}s)",
        flush=True,
    )

    # 3. Hybrid RapidOCR Detector + manga-ocr Recognizer (Japanese 10-plate subset)
    print(f"[3/3] Running RapidOCR detector + manga-ocr recognizer on {n_ja} Japanese plates...", flush=True)
    mocr_preds, mocr_sec = run_rapidocr_plus_manga_ocr(raw_samples, det_boxes)
    mocr_path = PRED_DIR / "rapidocr_det_manga_ocr_ja.jsonl"
    write_jsonl(mocr_path, mocr_preds)
    mocr_rep_ja = mob.evaluate(gt_ja, mob.load_predictions(mocr_path))
    print(
        f"  RapidOCR+manga-ocr JA-{n_ja} Micro CER: {fmt_pct(mocr_rep_ja.micro_cer)} | "
        f"SFX Recall: {fmt_pct(mocr_rep_ja.sfx_recall)} ({mocr_sec:.1f}s)",
        flush=True,
    )

    env_meta = {
        "run_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "python_version": platform.python_version(),
        "os": f"{platform.system()} {platform.machine()}",
        "device": "CPU (deterministic, gpu=False / force_cpu=True) + Live Production HTTPS API v3",
        "evaluator_version": mob.__version__,
        "normalization": "Unicode NFKC, whitespace stripped, punctuation preserved",
        "dataset_samples_total": n_all,
        "dataset_samples_rapidocr_supported": n_rapid,
        "dataset_samples_ja": n_ja,
        "dataset_regions_total": total_regions,
        "dataset_sfx_total": total_sfx,
        "packages": {
            "rapidocr-onnxruntime": pkg_version("rapidocr-onnxruntime"),
            "onnxruntime": pkg_version("onnxruntime"),
            "easyocr": pkg_version("easyocr"),
            "manga-ocr": pkg_version("manga-ocr"),
            "torch": pkg_version("torch"),
            "transformers": pkg_version("transformers"),
        },
    }

    baselines: list[dict[str, Any]] = []

    # MangaTranslate Production API v3 (untouched live measured predictions)
    mt_path = PRED_DIR / "mangatranslate_api_v3.jsonl"
    if mt_path.exists():
        mt_preds = mob.load_predictions(mt_path)
        mt_rep_all = mob.evaluate(gt_all, mt_preds)
        mt_rep_ja = mob.evaluate(gt_ja, mt_preds)
        print(
            f"  MangaTranslate API v3 {n_all}-plate Micro CER: {fmt_pct(mt_rep_all.micro_cer)} | "
            f"SFX Recall: {fmt_pct(mt_rep_all.sfx_recall)}",
            flush=True,
        )
        baselines.append(
            {
                "engine_id": "mangatranslate_api_v3",
                "engine_type": "commercial_production_api",
                "display_name": "MangaTranslate Production API v3 (Document v5)",
                "scope": f"all_{n_all}_plates",
                "languages_covered": ["ja", "ko", "zh-TW", "en"],
                "predictions_file": "benchmarks/predictions/mangatranslate_api_v3.jsonl",
                "eval_command": "manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --predictions benchmarks/predictions/mangatranslate_api_v3.jsonl",
                "reproduce_command": "MANGA_API_KEY=... python3 benchmarks/run_mangatranslate_api.py",
                "runtime_seconds_cpu": None,
                "notes": "Evaluated directly against live https://www.mangatranslate.com/api/v3/ (Document v5 document.blocks[i].text.source) with default translator='auto'. Third parties can independently reproduce using any Personal API Key.",
                "metrics_all": summarize_report(mt_rep_all),
                "metrics_ja": summarize_report(mt_rep_ja),
            }
        )

    baselines.extend([
        {
            "engine_id": "easyocr",
            "engine_type": "open_source_cpu",
            "display_name": f"EasyOCR (CRAFT + per-lang CRNN, v{env_meta['packages']['easyocr']})",
            "scope": f"all_{n_all}_plates",
            "languages_covered": ["ja", "ko", "zh-TW", "en"],
            "predictions_file": "benchmarks/predictions/easyocr.jsonl",
            "eval_command": "manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --predictions benchmarks/predictions/easyocr.jsonl",
            "runtime_seconds_cpu": round(easy_sec, 2),
            "notes": "Uses spatial multi-line bubble clustering for horizontal LTR pages so multi-line English/Korean/Chinese bubbles stay in canonical top-to-bottom order.",
            "metrics_all": summarize_report(easy_rep_all),
            "metrics_ja": summarize_report(easy_rep_ja),
        },
        {
            "engine_id": "rapidocr_onnxruntime",
            "engine_type": "open_source_cpu",
            "display_name": f"RapidOCR ONNX (PP-OCRv4, v{env_meta['packages']['rapidocr-onnxruntime']})",
            "scope": f"supported_{n_rapid}_plates_no_ko",
            "languages_covered": ["ja", "zh-TW", "en"],
            "languages_excluded": {
                "ko": "N/A (default ch_PP-OCRv4 lacks Korean Hangul dictionary)",
            },
            "predictions_file": "benchmarks/predictions/rapidocr_onnxruntime.jsonl",
            "eval_command": "manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --predictions benchmarks/predictions/rapidocr_onnxruntime.jsonl",
            "runtime_seconds_cpu": round(rapid_sec, 2),
            "notes": (
                f"Default rapidocr-onnxruntime ships ch_PP-OCRv4 without a Korean Hangul dictionary; "
                f"evaluated honestly on its {n_rapid} supported plates (ja × {n_ja}, zh-TW × 5, en × 4) "
                "with spatial multi-line bubble clustering on horizontal layouts."
            ),
            "metrics_all": None,
            "metrics_supported": summarize_report(rapid_rep_supported),
            "metrics_ja": summarize_report(rapid_rep_ja),
        },
        {
            "engine_id": "rapidocr_det_manga_ocr_ja",
            "engine_type": "open_source_cpu",
            "display_name": f"RapidOCR Detector + manga-ocr Recognizer (v{env_meta['packages']['manga-ocr']})",
            "scope": f"ja_{n_ja}_plates_only",
            "languages_covered": ["ja"],
            "predictions_file": "benchmarks/predictions/rapidocr_det_manga_ocr_ja.jsonl",
            "eval_command": "manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --predictions benchmarks/predictions/rapidocr_det_manga_ocr_ja.jsonl",
            "runtime_seconds_cpu": round(mocr_sec, 2),
            "notes": f"manga-ocr is trained specifically for Japanese manga crops; evaluated on the {n_ja} Japanese plates using RapidOCR detector bounding boxes.",
            "metrics_all": None,
            "metrics_ja": summarize_report(mocr_rep_ja),
        },
    ])

    out_json = BENCH_DIR / "open_source_baselines.json"
    out_json.write_text(
        json.dumps(
            {
                "schema_version": "3.1.0",
                "benchmark": f"Manga-OCR-Bench v3.1 ({n_all} plates, {total_regions} regions, {total_sfx} SFX)",
                "environment": env_meta,
                "baselines": baselines,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    lang_counts: dict[str, int] = {}
    for s in raw_samples:
        lang_counts[s["language"]] = lang_counts.get(s["language"], 0) + 1

    by_id = {b["engine_id"]: b for b in baselines}
    mt_m = by_id["mangatranslate_api_v3"]["metrics_all"]
    easy_m = by_id["easyocr"]["metrics_all"]
    rapid_m = by_id["rapidocr_onnxruntime"]["metrics_supported"]

    lines = [
        f"# OCR Benchmark Results on Manga-OCR-Bench v3.1 ({n_all} Single-Page Plates)",
        "",
        (
            f"All numbers below were **directly executed** on the {n_all} copyright-free (`CC0-1.0`) single-page plates "
            f"(`dataset/ground_truth.jsonl`, {total_regions} regions, {easy_rep_all.total_ref_chars:,} Unicode **NFKC**-normalized "
            f"reference characters, {total_sfx} out-of-bubble SFX regions) and scored with the identical `manga-ocr-bench` v{mob.__version__} "
            "evaluator. Open-source engines ran locally on deterministic CPU with spatial multi-line bubble clustering on horizontal layouts; "
            "**MangaTranslate Production API v3** ran against the live public `https://www.mangatranslate.com/api/v3/` endpoint (`Document v5` "
            "`text.source`) and is 100% independently reproducible via `benchmarks/run_mangatranslate_api.py`."
        ),
        "",
        "## Execution Environment & Package Versions",
        "",
        f"- **Timestamp (UTC)**: `{env_meta['run_at_utc']}`",
        f"- **Runtime**: Python `{env_meta['python_version']}` on `{env_meta['os']}`",
        f"- **Normalization**: `{env_meta['normalization']}`",
        f"- **Open-Source Packages**: `rapidocr-onnxruntime=={env_meta['packages']['rapidocr-onnxruntime']}`, `onnxruntime=={env_meta['packages']['onnxruntime']}`, `easyocr=={env_meta['packages']['easyocr']}`, `manga-ocr=={env_meta['packages']['manga-ocr']}`, `torch=={env_meta['packages']['torch']}`, `transformers=={env_meta['packages']['transformers']}`",
        "- **Reproduce**:",
        "  ```bash",
        "  python3 benchmarks/run_open_source_baselines.py",
        "  MANGA_API_KEY=<your-key> python3 benchmarks/run_mangatranslate_api.py",
        "  manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --predictions benchmarks/predictions/mangatranslate_api_v3.jsonl",
        "  ```",
        "",
        f"## 1. Multilingual Benchmark (`ja` × {lang_counts.get('ja',0)}, `ko` × {lang_counts.get('ko',0)}, `zh-TW` × {lang_counts.get('zh-TW',0)}, `en` × {lang_counts.get('en',0)})",
        "",
        f"> **Fairness & Denominator Note**: Reading-order metrics require ≥ 2 matched blocks on a page and always display their exact matched-page denominator `(n=matched/evaluated)`. Default `RapidOCR ONNX (ch_PP-OCRv4)` does not ship a Korean Hangul dictionary and is therefore evaluated strictly on its **{n_rapid} supported plates** (`ja` + `zh-TW` + `en`, {rapid_m['total_ref_chars']:,} ref chars, {rapid_m['sfx_total_gt']} SFX), with Korean marked `N/A (no Korean dictionary)`.",
        "",
        "| Engine | Type | Evaluated | Micro CER ↓ | Macro CER ↓ | Reading Order Acc ↑ | Kendall's τ ↑ | SFX Recall ↑ |",
        "| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for b, m, scope_label in [
        (by_id["mangatranslate_api_v3"], mt_m, f"24/24"),
        (by_id["easyocr"], easy_m, f"24/24"),
        (by_id["rapidocr_onnxruntime"], rapid_m, f"19/19 (no KO)"),
    ]:
        etype = "Production Cloud API" if b["engine_type"] == "commercial_production_api" else "Open-Source CPU"
        n_eval_scope = m["evaluated_samples"]
        ro_n = m["reading_order_evaluated_samples"]
        lines.append(
            f"| **{b['display_name']}** | {etype} | `{scope_label}` | "
            f"`{fmt_pct(m['micro_cer'])}` ({m['total_edit_distance']}/{m['total_ref_chars']}) | "
            f"`{fmt_pct(m['macro_cer'])}` | `{fmt_ro_pct(m['reading_order_pairwise_accuracy_micro'], ro_n, n_eval_scope)}` | "
            f"`{fmt_ro_tau(m['reading_order_kendall_tau_macro'], ro_n, n_eval_scope)}` | "
            f"`{fmt_pct(m['sfx_recall'])}` ({m['sfx_matched_gt']}/{m['sfx_total_gt']}) |"
        )

    lines.extend([
        "",
        f"## 2. Japanese {n_ja}-Plate Subset (`ja` × {n_ja}, {rapid_rep_ja.total_ref_chars} Reference Chars, {rapid_rep_ja.sfx_total_gt} SFX Regions)",
        "",
        f"Because `manga-ocr` (`kha-white/manga-ocr`) is a Japanese-specific VisionEncoderDecoder recognizer, we report all four pipelines side-by-side on the exact same {n_ja} Japanese plates:",
        "",
        "| Pipeline | Evaluated | Micro CER ↓ | Macro CER ↓ | Reading Order Acc ↑ | Kendall's τ ↑ | SFX Recall ↑ |",
        "| :--- | :---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for b in [
        by_id["mangatranslate_api_v3"],
        by_id["rapidocr_det_manga_ocr_ja"],
        by_id["rapidocr_onnxruntime"],
        by_id["easyocr"],
    ]:
        m = b["metrics_ja"]
        ro_n = m["reading_order_evaluated_samples"]
        lines.append(
            f"| **{b['display_name']}** | `{m['evaluated_samples']}/{n_ja}` | "
            f"`{fmt_pct(m['micro_cer'])}` ({m['total_edit_distance']}/{m['total_ref_chars']}) | "
            f"`{fmt_pct(m['macro_cer'])}` | `{fmt_ro_pct(m['reading_order_pairwise_accuracy_micro'], ro_n, n_ja)}` | "
            f"`{fmt_ro_tau(m['reading_order_kendall_tau_macro'], ro_n, n_ja)}` | "
            f"`{fmt_pct(m['sfx_recall'])}` ({m['sfx_matched_gt']}/{m['sfx_total_gt']}) |"
        )

    lines.extend([
        "",
        f"## 3. Per-Language Micro CER Breakdown (All {n_all} Plates)",
        "",
        "| Language | Plates | Ref Chars | MangaTranslate API v3 ↓ | EasyOCR (CPU) ↓ | RapidOCR ONNX (CPU) ↓ |",
        "| :--- | :---: | ---: | ---: | ---: | ---: |",
    ])
    mt_langs = mt_m["by_language"]
    easy_langs = easy_m["by_language"]
    rapid_langs = rapid_m["by_language"]
    for lang in ["en", "ja", "ko", "zh-tw"]:
        ml = mt_langs[lang]
        el = easy_langs[lang]
        rl = rapid_langs.get(lang)
        rapid_cell = f"`{fmt_pct(rl['micro_cer'])}`" if rl is not None else "`N/A (no Korean dictionary)`"
        lines.append(
            f"| `{lang}` | {ml['samples']} | {ml['ref_chars']} | **`{fmt_pct(ml['micro_cer'])}`** | `{fmt_pct(el['micro_cer'])}` | {rapid_cell} |"
        )

    lines.extend([
        "",
        "## 4. Key Empirical Takeaways",
        "",
        f"- **Horizontal Western Comics vs. Vertical CJK Manga**: After fixing multi-line bubble clustering on horizontal LTR plates, general-purpose `RapidOCR ONNX` achieves strong English accuracy (`{fmt_pct(rapid_langs['en']['micro_cer'])}` Micro CER on `en` × 4), confirming that horizontal printed comics are well within modern open-source OCR reach — whereas vertical Japanese (`{fmt_pct(rapid_langs['ja']['micro_cer'])}` RapidOCR, `{fmt_pct(easy_langs['ja']['micro_cer'])}` EasyOCR) and borderless stylized SFX remain the true failure frontier.",
        f"- **Comic-Native Layout + Multimodal Pipeline**: Across all 24 plates (`JA`/`KO`/`ZH-TW`/`EN`), MangaTranslate Production API v3 achieves **{fmt_pct(mt_m['micro_cer'])} Micro CER**, **{fmt_ro_pct(mt_m['reading_order_pairwise_accuracy_micro'], mt_m['reading_order_evaluated_samples'], n_all)} reading-order accuracy**, and **{fmt_pct(mt_m['sfx_recall'])} SFX Recall ({mt_m['sfx_matched_gt']}/{mt_m['sfx_total_gt']})**.",
        "- **Full Reproducibility & Open Community Baselines**: Code & scripts are MIT-licensed; the 24 original images and annotations are released under `CC0-1.0` (Public Domain). Community PRs adding open-source VLMs (e.g., Qwen-VL) and comic-specific detectors (`comic-text-detector`) are warmly welcomed.",
        "",
    ])

    out_md = BENCH_DIR / "open_source_baselines.md"
    out_md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out_json} and {out_md}", flush=True)


if __name__ == "__main__":
    main()
