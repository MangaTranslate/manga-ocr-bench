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

    # Measured 6-engine core + 4-engine PD scanned prediction JSONLs re-score deterministically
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
    assert prov["version"] == "3.3.0"
    assert prov["dataset_license"] == "CC0-1.0"
    assert prov["code_license"] == "MIT"
    assert prov["sample_count"] == 24
    assert len(prov["samples"]) == 24

    # Ground truth rows declare CC0-1.0 dataset license & bench_06 includes screentone_overlap
    gt_raw_rows = [
        json.loads(line)
        for line in gt_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert all(row.get("license") == "CC0-1.0" for row in gt_raw_rows)
    gen_methods = [row.get("generation_method") for row in gt_raw_rows]
    assert gen_methods.count("ai_illustrated_plate") == 21
    assert gen_methods.count("programmatic_stress_plate") == 3
    by_sid_raw = {row["sample_id"]: row for row in gt_raw_rows}
    for jsid in (
        "hard_09_kr_webtoon_gradient_sfx",
        "hard_11_jp_lowres_noisy_screentone",
        "hard_12_en_western_comic_curved_sfx",
    ):
        assert by_sid_raw[jsid]["generation_method"] == "programmatic_stress_plate"
    h11_r02 = next(r for r in by_sid_raw["hard_11_jp_lowres_noisy_screentone"]["regions"] if r["region_id"] == "r02")
    assert h11_r02["orientation"] == "horizontal"
    assert "glassmorphic" not in by_sid_raw["hard_09_kr_webtoon_gradient_sfx"]["notes"].lower()
    assert "semi-transparent" not in by_sid_raw["hard_09_kr_webtoon_gradient_sfx"]["notes"].lower()
    b06 = by_sid_raw["bench_06_moon_shadow_brush"]
    assert "screentone_overlap" in b06["difficulty_tags"]

    # RapidOCR is evaluated strictly on its 19 dictionary-supported non-Korean plates (--evaluated-only)
    rapid_preds = eo.load_predictions(rapid_path)
    assert len(rapid_preds) == 19
    rapid_rep = eo.evaluate(gt, rapid_preds, evaluated_only=True)
    assert rapid_rep.dataset_samples == 19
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
    assert rapid_rep.by_language["en"]["micro_cer"] <= 0.04

    easy_rep = eo.evaluate(gt, eo.load_predictions(easy_path))
    assert easy_rep.evaluated_samples == 24
    assert easy_rep.total_ref_chars == 1280
    easy_by_sid = {ps["sample_id"]: ps for ps in easy_rep.per_sample}
    assert easy_by_sid["hard_12_en_western_comic_curved_sfx"]["cer"] <= 0.15
    assert easy_by_sid["hard_09_kr_webtoon_gradient_sfx"]["cer"] <= 0.20
    assert easy_rep.by_language["en"]["micro_cer"] <= 0.10

    mocr_rep = eo.evaluate(gt, eo.load_predictions(mocr_path), evaluated_only=True)
    assert mocr_rep.dataset_samples == 10
    assert mocr_rep.evaluated_samples == 10
    assert mocr_rep.total_ref_chars == 445
    assert mocr_rep.reading_order_evaluated_samples == 10
    assert mocr_rep.reading_order_pairwise_accuracy_micro == 1.0
    mocr_by_sid = {ps["sample_id"]: ps for ps in mocr_rep.per_sample}
    assert mocr_by_sid["bench_01_shadow_temple_sfx"]["reading_order_pairwise_accuracy"] == 1.0

    # Strict is_sfx type recall & precision on MangaTranslate API v3
    assert mt_rep.sfx_tagged_matched_gt == 21
    assert mt_rep.sfx_total_pred == 25
    assert mt_rep.sfx_type_recall == pytest.approx(0.75)
    assert mt_rep.sfx_precision == pytest.approx(0.84)

    # v3.3.0 Colab GPU SOTA baselines (Qwen2.5-VL-7B-Instruct 24/24 + CTD+manga-ocr JA-10)
    qwen_path = repo_root / "benchmarks" / "predictions" / "qwen25_vl_7b.jsonl"
    ctd_path = repo_root / "benchmarks" / "predictions" / "ctd_manga_ocr_ja.jsonl"
    assert qwen_path.exists() and ctd_path.exists()

    qwen_rep = eo.evaluate(gt, eo.load_predictions(qwen_path))
    assert qwen_rep.evaluated_samples == 24
    assert qwen_rep.total_ref_chars == 1280
    assert qwen_rep.total_edit_distance == 179
    assert qwen_rep.micro_cer == pytest.approx(round(179 / 1280, 6))
    assert qwen_rep.sfx_matched_gt == 26
    assert qwen_rep.sfx_tagged_matched_gt == 25
    assert qwen_rep.sfx_total_pred == 26
    assert qwen_rep.by_language["ko"]["micro_cer"] == pytest.approx(round(3 / 222, 6))

    ctd_rep = eo.evaluate(gt, eo.load_predictions(ctd_path), evaluated_only=True)
    assert ctd_rep.dataset_samples == 10
    assert ctd_rep.evaluated_samples == 10
    assert ctd_rep.total_ref_chars == 445
    assert ctd_rep.total_edit_distance == 64
    assert ctd_rep.micro_cer == pytest.approx(round(64 / 445, 6))
    assert ctd_rep.sfx_matched_gt == 2

    # v3.3.0 Public-Domain Golden Age Scanned Comic Supplement (6 pages, 57 regions, 2,979 stripped chars)
    pd_gt_path = repo_root / "dataset" / "pd_scanned_supplement" / "ground_truth_pd_scanned.jsonl"
    assert eo.validate_dataset(pd_gt_path, pd_gt_path.parent) == []
    pd_gt = eo.load_ground_truth(pd_gt_path)
    assert len(pd_gt) == 6
    pd_pred_dir = repo_root / "benchmarks" / "predictions" / "pd_scanned"
    for fname, expected_edits in (
        ("qwen25_vl_7b_pd.jsonl", 248),
        ("mangatranslate_api_v3_pd.jsonl", 388),
        ("rapidocr_onnxruntime_pd.jsonl", 663),
        ("easyocr_pd.jsonl", 1619),
    ):
        rep = eo.evaluate(pd_gt, eo.load_predictions(pd_pred_dir / fname))
        assert rep.evaluated_samples == 6
        assert rep.total_ref_chars == 2979
        assert rep.total_edit_distance == expected_edits


def test_all_prediction_files_conform_to_predictions_schema() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    schema = json.loads((repo_root / "schemas" / "predictions.schema.json").read_text(encoding="utf-8"))
    gt_schema = json.loads((repo_root / "schemas" / "ground_truth.schema.json").read_text(encoding="utf-8"))
    assert "oneOf" in schema
    assert {"required": ["regions"]} in schema["oneOf"]
    assert {"required": ["blocks"]} in schema["oneOf"]

    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        Draft202012Validator = None  # type: ignore[assignment]

    if Draft202012Validator is not None:
        gt_val = Draft202012Validator(gt_schema)
        for gt_file in (
            repo_root / "dataset" / "ground_truth.jsonl",
            repo_root / "dataset" / "pd_scanned_supplement" / "ground_truth_pd_scanned.jsonl",
        ):
            for line in gt_file.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    gt_val.validate(json.loads(line))

    pred_val = Draft202012Validator(schema) if Draft202012Validator is not None else None
    pred_files = [
        repo_root / "benchmarks" / "predictions" / "mangatranslate_api_v3.jsonl",
        repo_root / "benchmarks" / "predictions" / "qwen25_vl_7b.jsonl",
        repo_root / "benchmarks" / "predictions" / "easyocr.jsonl",
        repo_root / "benchmarks" / "predictions" / "rapidocr_onnxruntime.jsonl",
        repo_root / "benchmarks" / "predictions" / "ctd_manga_ocr_ja.jsonl",
        repo_root / "benchmarks" / "predictions" / "rapidocr_det_manga_ocr_ja.jsonl",
        repo_root / "benchmarks" / "predictions" / "pd_scanned" / "mangatranslate_api_v3_pd.jsonl",
        repo_root / "benchmarks" / "predictions" / "pd_scanned" / "qwen25_vl_7b_pd.jsonl",
        repo_root / "benchmarks" / "predictions" / "pd_scanned" / "easyocr_pd.jsonl",
        repo_root / "benchmarks" / "predictions" / "pd_scanned" / "rapidocr_onnxruntime_pd.jsonl",
    ]
    for pf in pred_files:
        rows = [json.loads(line) for line in pf.read_text(encoding="utf-8").splitlines() if line.strip()]
        assert rows, f"{pf.name} is empty"
        for row in rows:
            if pred_val is not None:
                pred_val.validate(row)
            assert isinstance(row.get("sample_id"), str) and row["sample_id"]
            has_regions = "regions" in row
            has_blocks = "blocks" in row
            assert has_regions ^ has_blocks, f"{pf.name}: expected exactly one of regions/blocks"
            items = row["regions"] if has_regions else row["blocks"]
            assert isinstance(items, list)
            for item in items:
                assert isinstance(item, dict)
                assert isinstance(item.get("text"), str)
                if "order" in item:
                    assert isinstance(item["order"], int) and item["order"] >= 0
                if "is_sfx" in item:
                    assert isinstance(item["is_sfx"], bool)
                if "kind" in item:
                    assert isinstance(item["kind"], str)


def test_cli_evaluated_only_flag_for_subset_predictions(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parent.parent
    gt_path = repo_root / "dataset" / "ground_truth.jsonl"
    rapid_path = repo_root / "benchmarks" / "predictions" / "rapidocr_onnxruntime.jsonl"
    out_json = tmp_path / "rapid_eval_only.json"
    rc = eo.main(
        [
            "--ground-truth",
            str(gt_path),
            "--predictions",
            str(rapid_path),
            "--evaluated-only",
            "--report-json",
            str(out_json),
        ]
    )
    assert rc == 0
    rep = json.loads(out_json.read_text(encoding="utf-8"))
    assert rep["dataset_samples"] == 19
    assert rep["evaluated_samples"] == 19
    assert rep["missing_predictions"] == []


def test_sort_boxes_reading_order_clusters_ltr_and_rtl_bubbles() -> None:
    import importlib.util

    repo_root = Path(__file__).resolve().parent.parent
    script_path = repo_root / "benchmarks" / "run_open_source_baselines.py"
    spec = importlib.util.spec_from_file_location("run_open_source_baselines", script_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # 1. LTR: multi-line English bubbles stay grouped; distant SFX do not merge across panels
    items_ltr = [
        ([[82, 77], [256, 77], [256, 103], [82, 103]], "THE RAIN NEVER"),
        ([[83, 101], [236, 101], [236, 124], [83, 124]], "WASHES AWAY"),
        ([[83, 124], [204, 124], [204, 147], [83, 147]], "THE TRUTH."),
        ([[143, 146], [518, 146], [518, 319], [143, 319]], "WHOOSH!"),
        ([[53, 502], [388, 502], [388, 634], [53, 634]], "KRAKOOM!"),
        ([[562, 791], [679, 791], [679, 820], [562, 820]], "CHECK THE"),
        ([[573, 816], [669, 816], [669, 840], [573, 840]], "HARBOR"),
        ([[573, 839], [667, 839], [667, 860], [573, 860]], "LOCKER!"),
    ]
    ordered_ltr = mod.sort_boxes_reading_order(items_ltr, "ltr_top_to_bottom", 864, 1152)
    assert ordered_ltr == [
        "THE RAIN NEVER\nWASHES AWAY\nTHE TRUTH.",
        "WHOOSH!",
        "KRAKOOM!",
        "CHECK THE\nHARBOR\nLOCKER!",
    ]

    # 2. RTL: vertical Japanese columns in the same bubble merge right-to-left without height/3 split
    items_rtl = [
        ([[659, 96], [696, 96], [696, 254], [659, 254]], "覚悟しろ！"),
        ([[162, 693], [193, 693], [193, 827], [162, 827]], "この一撃で"),
        ([[131, 694], [161, 694], [161, 846], [131, 846]], "終わらせる！"),
        ([[713, 883], [743, 883], [743, 978], [713, 978]], "まさか…"),
        ([[685, 883], [717, 883], [717, 964], [685, 964]], "封印が"),
        ([[658, 882], [692, 882], [692, 1027], [658, 1027]], "解けたのか！？"),
    ]
    ordered_rtl = mod.sort_boxes_reading_order(items_rtl, "rtl_vertical", 864, 1152)
    assert ordered_rtl == [
        "覚悟しろ！",
        "この一撃で\n終わらせる！",
        "まさか…\n封印が\n解けたのか！？",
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


def test_load_predictions_rejects_duplicates_and_reading_order_handles_ties(tmp_path: Path) -> None:
    dup_path = tmp_path / "dup.jsonl"
    dup_path.write_text(
        '{"sample_id": "s1", "regions": [{"order": 1, "text": "A"}]}\n'
        '{"sample_id": "s1", "regions": [{"order": 1, "text": "B"}]}\n',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="duplicate sample_id"):
        eo.load_predictions(dup_path)

    # Tied pred order values are excluded rather than falsely counted as concordant
    gt = eo.GroundTruthSample(
        sample_id="tie_01",
        image="images/tie.png",
        image_sha256=None,
        language="ja",
        reading_direction="rtl_vertical",
        difficulty_tags=("vertical_jp",),
        blocks=(
            eo.TextBlock(text="一番", order=1),
            eo.TextBlock(text="二番", order=2),
        ),
    )
    pred_tied = eo.PredictionSample(
        sample_id="tie_01",
        blocks=(
            eo.TextBlock(text="一番", order=1),
            eo.TextBlock(text="二番", order=1),
        ),
    )
    rep = eo.evaluate([gt], {"tie_01": pred_tied})
    assert rep.reading_order_evaluated_samples == 0
    assert rep.reading_order_pairwise_accuracy_micro is None
    assert rep.reading_order_kendall_tau_macro is None

    # validate_dataset rejects unsupported enum values
    bad_gt = tmp_path / "bad_gt.jsonl"
    (tmp_path / "img.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    bad_gt.write_text(
        json.dumps(
            {
                "sample_id": "bad_1",
                "image_path": "img.png",
                "language": "fr",
                "reading_direction": "diagonal",
                "difficulty_tags": ["not_a_real_tag"],
                "license": "Proprietary",
                "regions": [{"order": 1, "text": "Bonjour"}],
            }
        )
        + "\n",
        encoding="utf-8",
    )
    errs = eo.validate_dataset(bad_gt, tmp_path)
    assert any("unsupported language" in e for e in errs)
    assert any("unsupported reading_direction" in e for e in errs)
    assert any("unsupported license" in e for e in errs)
    assert any("unknown difficulty_tags" in e for e in errs)


def test_package_public_api_and_cli_module_roundtrip() -> None:
    import manga_ocr_bench as mob
    from manga_ocr_bench import cli

    assert isinstance(mob.__version__, str) and mob.__version__ == "3.3.0"
    assert eo.__version__ == "3.3.0"
    assert mob.compute_cer("漫画翻訳", "漫画翻訳") == (0, 4, 0.0)
    repo_root = Path(__file__).resolve().parent.parent
    gt_path = repo_root / "dataset" / "ground_truth.jsonl"
    assert cli.main(["--ground-truth", str(gt_path), "--validate-only"]) == 0
