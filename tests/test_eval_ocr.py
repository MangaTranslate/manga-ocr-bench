"""Unit and CLI regression tests for Manga-OCR-Bench (`eval_ocr.py`)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import eval_ocr as eo


def test_levenshtein_and_cer_cjk_exact_and_edits() -> None:
    assert eo.levenshtein_distance("縦書き漫画", "縦書き漫画") == 0
    assert eo.compute_cer("縦書き漫画", "縦書き漫画") == (0, 5, 0.0)
    # 1 substitution + 1 insertion -> distance 2 over ref_len 4 -> CER 0.5
    dist, rlen, cer = eo.compute_cer("ドゴォン", "ドコォーン")
    assert dist == 2
    assert rlen == 4
    assert cer == pytest.approx(0.5)
    # Korean Hangul
    dist_ko, rlen_ko, cer_ko = eo.compute_cer("웹툰 번역 테스트", "웹툰번역테스트")
    assert dist_ko == 2
    assert rlen_ko == 9
    assert cer_ko == pytest.approx(2 / 9)


def test_normalize_text_unicode_and_whitespace() -> None:
    # Full-width ASCII -> half-width under NFKC, whitespace stripped by default
    assert eo.normalize_text("ＡＢＣ　１２３\n テスト ") == "ABC123テスト"
    assert eo.normalize_text("テスト！", strip_punctuation=True) == "テスト"
    assert eo.normalize_text("テスト！", strip_punctuation=False) == "テスト!"


def test_reading_order_perfect_reversed_and_insufficient_matches() -> None:
    gt = eo.GroundTruthSample(
        sample_id="jp_01",
        image="images/jp_01.png",
        image_sha256=None,
        language="ja",
        reading_direction="rtl",
        difficulty_tags=("vertical_jp", "screentone_overlap"),
        blocks=(
            eo.TextBlock(text="一番目のセリフ", order=0, role="dialogue"),
            eo.TextBlock(text="二番目のセリフ", order=1, role="dialogue"),
            eo.TextBlock(text="ドゴォン", order=2, role="borderless_sfx", outside_bubble=True),
        ),
    )

    # Perfect prediction
    pred_ok = eo.PredictionSample(
        sample_id="jp_01",
        blocks=(
            eo.TextBlock(text="一番目のセリフ", order=0, role="dialogue"),
            eo.TextBlock(text="二番目のセリフ", order=1, role="dialogue"),
            eo.TextBlock(text="ドゴォン", order=2, role="borderless_sfx", outside_bubble=True),
        ),
    )
    rep_ok = eo.evaluate([gt], {"jp_01": pred_ok})
    assert rep_ok.micro_cer == 0.0
    assert rep_ok.macro_cer == 0.0
    assert rep_ok.reading_order_pairwise_accuracy_micro == 1.0
    assert rep_ok.reading_order_kendall_tau_macro == 1.0
    assert rep_ok.sfx_recall == 1.0
    assert rep_ok.sfx_precision == 1.0
    assert rep_ok.sfx_micro_cer == 0.0

    # Completely reversed reading order + missed SFX
    pred_rev = eo.PredictionSample(
        sample_id="jp_01",
        blocks=(
            eo.TextBlock(text="二番目のセリフ", order=0, role="dialogue"),
            eo.TextBlock(text="一番目のセリフ", order=1, role="dialogue"),
        ),
    )
    rep_rev = eo.evaluate([gt], {"jp_01": pred_rev})
    assert rep_rev.reading_order_pairwise_accuracy_micro == 0.0
    assert rep_rev.reading_order_kendall_tau_macro == -1.0
    assert rep_rev.sfx_recall == 0.0
    assert rep_rev.sfx_precision is None  # no pred SFX annotated -> null-honesty
    assert rep_rev.sfx_micro_cer is None

    # Empty prediction -> reading order is None (never faked as 0.0 or 1.0)
    rep_empty = eo.evaluate([gt], {})
    assert rep_empty.missing_predictions == ["jp_01"]
    assert rep_empty.micro_cer == 1.0
    assert rep_empty.reading_order_evaluated_samples == 0
    assert rep_empty.reading_order_kendall_tau_macro is None
    assert rep_empty.sfx_recall == 0.0


def test_cli_validate_and_evaluate_roundtrip(tmp_path: Path) -> None:
    img_dir = tmp_path / "dataset" / "images"
    img_dir.mkdir(parents=True)
    (img_dir / "s1.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    (img_dir / "s2.png").write_bytes(b"\x89PNG\r\n\x1a\n")

    gt_path = tmp_path / "dataset" / "ground_truth.jsonl"
    gt_rows = [
        {
            "sample_id": "s1",
            "image_path": "images/s1.png",
            "language": "ja",
            "reading_direction": "rtl",
            "difficulty_tags": ["vertical_jp", "borderless_sfx"],
            "blocks": [
                {"reading_order": 0, "role": "dialogue", "text": "逃げろ！"},
                {"reading_order": 1, "role": "sfx", "outside_bubble": True, "text": "ゴゴゴ"},
            ],
        },
        {
            "sample_id": "s2",
            "image_path": "images/s2.png",
            "language": "ko",
            "reading_direction": "ltr",
            "difficulty_tags": ["full_color_manhwa"],
            "blocks": [
                {"reading_order": 0, "role": "dialogue", "text": "지금이야!"},
                {"reading_order": 1, "role": "dialogue", "text": "가자!"},
            ],
        },
    ]
    gt_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in gt_rows) + "\n", encoding="utf-8")

    pred_path = tmp_path / "preds.jsonl"
    pred_rows = [
        {
            "sample_id": "s1",
            "blocks": [
                {"reading_order": 0, "role": "dialogue", "text": "逃げろ！"},
                {"reading_order": 1, "role": "sfx", "text": "ゴゴ"},
            ],
        },
        {
            "sample_id": "s2",
            "blocks": [
                {"reading_order": 0, "role": "dialogue", "text": "지금이야!"},
                {"reading_order": 1, "role": "dialogue", "text": "가자!"},
            ],
        },
    ]
    pred_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in pred_rows) + "\n", encoding="utf-8")

    # 1. --validate-only passes
    assert eo.main(["--ground-truth", str(gt_path), "--validate-only"]) == 0

    # 2. Full evaluation writes JSON & Markdown reports
    out_json = tmp_path / "out" / "report.json"
    out_md = tmp_path / "out" / "report.md"
    rc = eo.main(
        [
            "--ground-truth",
            str(gt_path),
            "--predictions",
            str(pred_path),
            "--report-json",
            str(out_json),
            "--report-md",
            str(out_md),
        ]
    )
    assert rc == 0
    rep = json.loads(out_json.read_text(encoding="utf-8"))
    assert rep["dataset_samples"] == 2
    assert rep["evaluated_samples"] == 2
    assert rep["total_edit_distance"] == 1
    assert rep["sfx_recall"] == 1.0
    assert rep["by_language"]["ko"]["micro_cer"] == 0.0
    assert "vertical_jp" in rep["by_difficulty_tag"]
    assert "# Manga-OCR-Bench Evaluation Report" in out_md.read_text(encoding="utf-8")


def test_bundled_dataset_integrity_and_reproducible_metrics() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    gt_path = repo_root / "dataset" / "ground_truth.jsonl"
    demo_path = repo_root / "examples" / "bubble_only_synthetic_demo.jsonl"

    assert eo.validate_dataset(gt_path) == []
    gt = eo.load_ground_truth(gt_path)
    assert len(gt) == 24
    assert sum(len(s.blocks) for s in gt) == 109
    assert sum(sum(1 for b in s.blocks if b.is_sfx_or_outside) for s in gt) == 28

    # Oracle upper bound
    oracle_rep = eo.evaluate(gt, eo.load_predictions(gt_path))
    assert oracle_rep.total_ref_chars == 1280
    assert oracle_rep.micro_cer == 0.0
    assert oracle_rep.reading_order_pairwise_accuracy_micro == 1.0
    assert oracle_rep.reading_order_kendall_tau_macro == 1.0
    assert oracle_rep.sfx_recall == 1.0

    # Synthetic bubble-only ablation (drops all 28 SFX regions -> 141 missing chars / 1280)
    demo_rep = eo.evaluate(gt, eo.load_predictions(demo_path))
    assert demo_rep.evaluated_samples == 24
    assert demo_rep.total_edit_distance == 141
    assert demo_rep.total_ref_chars == 1280
    assert demo_rep.sfx_matched_gt == 0
    assert demo_rep.sfx_total_gt == 28
    assert demo_rep.sfx_recall == 0.0
    assert demo_rep.sfx_precision is None
    assert demo_rep.sfx_micro_cer is None

    # Measured 4-engine prediction JSONLs re-score deterministically
    mt_path = repo_root / "benchmarks" / "predictions" / "mangatranslate_api_v3.jsonl"
    rapid_path = repo_root / "benchmarks" / "predictions" / "rapidocr_onnxruntime.jsonl"
    easy_path = repo_root / "benchmarks" / "predictions" / "easyocr.jsonl"
    mocr_path = repo_root / "benchmarks" / "predictions" / "rapidocr_det_manga_ocr_ja.jsonl"
    assert mt_path.exists() and rapid_path.exists() and easy_path.exists() and mocr_path.exists()

    mt_rep = eo.evaluate(gt, eo.load_predictions(mt_path))
    assert mt_rep.evaluated_samples == 24
    assert mt_rep.total_ref_chars == 1280
    assert mt_rep.total_edit_distance == 27
    assert mt_rep.micro_cer == pytest.approx(round(27 / 1280, 6))
    assert mt_rep.sfx_matched_gt == 28
    assert mt_rep.sfx_total_gt == 28
    assert mt_rep.sfx_recall == 1.0
    assert mt_rep.reading_order_pairwise_accuracy_micro == pytest.approx(0.995327, abs=1e-5)

    prov = json.loads((repo_root / "dataset" / "provenance.json").read_text(encoding="utf-8"))
    assert prov["version"] == "3.1.0"
    assert prov["dataset_license"] == "CC0-1.0"
    assert prov["code_license"] == "MIT"
    assert prov["sample_count"] == 24
    assert len(prov["samples"]) == 24

    # Ground truth rows declare CC0-1.0 dataset license
    gt_raw_rows = [
        json.loads(line)
        for line in gt_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert all(row.get("license") == "CC0-1.0" for row in gt_raw_rows)

    # RapidOCR is evaluated strictly on its 19 dictionary-supported non-Korean plates
    gt_rapid = [s for s in gt if s.language != "ko"]
    assert len(gt_rapid) == 19
    rapid_preds = eo.load_predictions(rapid_path)
    assert len(rapid_preds) == 19
    rapid_rep = eo.evaluate(gt_rapid, rapid_preds)
    assert rapid_rep.evaluated_samples == 19
    assert rapid_rep.total_ref_chars == 1058
    # Multi-line bubble clustering yields 0.00% CER on bench_26, bench_27, bench_28
    rapid_by_sid = {ps["sample_id"]: ps for ps in rapid_rep.per_sample}
    for en_sid in (
        "bench_26_noir_rain_detective_en",
        "bench_27_starship_bridge_alert_en",
        "bench_28_mountain_rescue_blizzard_en",
    ):
        assert rapid_by_sid[en_sid]["edit_distance"] == 0
        assert rapid_by_sid[en_sid]["cer"] == 0.0

    easy_rep = eo.evaluate(gt, eo.load_predictions(easy_path))
    assert easy_rep.evaluated_samples == 24
    assert easy_rep.total_ref_chars == 1280
    gt_ja = [s for s in gt if s.language == "ja"]
    assert len(gt_ja) == 10
    mocr_rep = eo.evaluate(gt_ja, eo.load_predictions(mocr_path))
    assert mocr_rep.evaluated_samples == 10
    assert mocr_rep.total_ref_chars == 445


def test_sort_boxes_reading_order_clusters_multiline_english_bubbles() -> None:
    import importlib.util

    repo_root = Path(__file__).resolve().parent.parent
    script_path = repo_root / "benchmarks" / "run_open_source_baselines.py"
    spec = importlib.util.spec_from_file_location("run_open_source_baselines", script_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # Regression for English multi-line bubble inversion (wider top line, narrower bottom line)
    items = [
        ([[82, 77], [256, 77], [256, 103], [82, 103]], "THE RAIN NEVER"),
        ([[83, 101], [236, 101], [236, 124], [83, 124]], "WASHES AWAY"),
        ([[83, 124], [204, 124], [204, 147], [83, 147]], "THE TRUTH."),
        ([[353, 803], [524, 803], [524, 917], [353, 917]], "KRACK!"),
        ([[562, 791], [679, 791], [679, 820], [562, 820]], "CHECK THE"),
        ([[573, 816], [669, 816], [669, 840], [573, 840]], "HARBOR"),
        ([[573, 839], [667, 839], [667, 860], [573, 860]], "LOCKER!"),
    ]
    ordered = mod.sort_boxes_reading_order(items, "ltr_top_to_bottom", 864, 1152)
    assert ordered == [
        "THE RAIN NEVER\nWASHES AWAY\nTHE TRUTH.",
        "KRACK!",
        "CHECK THE\nHARBOR\nLOCKER!",
    ]


def test_run_mangatranslate_api_document_v5_extraction() -> None:
    import importlib.util

    repo_root = Path(__file__).resolve().parent.parent
    script_path = repo_root / "benchmarks" / "run_mangatranslate_api.py"
    spec = importlib.util.spec_from_file_location("run_mangatranslate_api", script_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    sample_doc = {
        "document": {
            "blocks": [
                {"block_type": "dialogue", "visible": True, "text": {"source": "覚悟しろ！", "translated": "Prepare yourself!"}},
                {"block_type": "sfx", "visible": True, "text": {"source": "ゴゴゴ", "translated": "Rumble"}},
                {"block_type": "dialogue", "visible": False, "text": {"source": "hidden"}},
                {"block_type": "dialogue", "visible": True, "text": {"source": "   "}},
            ]
        }
    }
    regions = mod.extract_regions_from_document(sample_doc)
    assert regions == [
        {"order": 1, "kind": "ocr_box", "is_sfx": False, "text": "覚悟しろ！"},
        {"order": 2, "kind": "sfx", "is_sfx": True, "text": "ゴゴゴ"},
    ]
    assert "raw_secret_xyz" not in mod._redact_secrets("echo raw_secret_xyz failed", token="raw_secret_xyz")
    assert mod._redact_secrets("Authorization: Bearer tok_abc", token="tok_abc") == "Authorization: Bearer [REDACTED]"

    import os
    old_key = os.environ.get("MANGA_API_KEY")
    os.environ["MANGA_API_KEY"] = "dummy_key_for_cli_validation"
    try:
        assert mod.main(["--poll-interval", "0"]) == 2
        assert mod.main(["--poll-timeout", "-1"]) == 2
    finally:
        if old_key is None:
            os.environ.pop("MANGA_API_KEY", None)
        else:
            os.environ["MANGA_API_KEY"] = old_key


def test_package_public_api_and_cli_module_roundtrip() -> None:
    import manga_ocr_bench as mob
    from manga_ocr_bench import cli

    assert isinstance(mob.__version__, str) and mob.__version__ == "3.1.0"
    assert mob.compute_cer("漫画翻訳", "漫画翻訳") == (0, 4, 0.0)
    repo_root = Path(__file__).resolve().parent.parent
    gt_path = repo_root / "dataset" / "ground_truth.jsonl"
    assert cli.main(["--ground-truth", str(gt_path), "--validate-only"]) == 0
