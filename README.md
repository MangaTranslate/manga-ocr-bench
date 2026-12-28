# Manga-OCR-Bench by MangaTranslate.com

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![CI](https://github.com/MangaTranslate/manga-ocr-bench/actions/workflows/ci.yml/badge.svg)](https://github.com/MangaTranslate/manga-ocr-bench/actions/workflows/ci.yml)

**Manga-OCR-Bench** (maintained by **[MangaTranslate.com](https://www.mangatranslate.com/)**, operated by Ficory LLC) is an open, copyright-free multilingual evaluation benchmark and zero-dependency Python scoring suite for **manga, manhwa, manhua, and comic OCR pipelines**. It targets the failure modes that standard document OCR benchmarks miss: vertical Japanese RTL layouts, dense furigana/ruby annotations, overlapping split bubbles & cross-gutter text, screentone overlap, aged low-res moiré scans, borderless/angled/curved/gradient sound effects (SFX), handwritten margin notes, sumi brush calligraphy, Traditional Chinese wuxia verticals, full-color Korean webtoon strips, and Western comic italic captions.

![Manga-OCR-Bench v1 6-plate contact sheet](assets/bench_contact_sheet.png)

![Manga-OCR-Bench v2 6-plate multilingual contact sheet](assets/bench_v2_contact_sheet.png)

## Benchmark Composition (v2.0 — 12 Plates, 82 Regions, 4 Languages)

All **12 plates** (6 v1 RGB PNG plates + 6 v2 RGB JPEG plates) are original, copyright-free, EXIF-stripped images with zero real-person likenesses, zero copyrighted characters, zero watermarks, and zero PII, released under the **MIT License**. Ground-truth text and reading order were manually verified region-by-region (**82 annotated text regions**, **1,153 normalized reference characters**, including **18 out-of-bubble / stylized SFX regions**) across **4 languages** (`ja` × 8, `ko` × 2, `zh-TW` × 1, `en` × 1) and **14 difficulty dimensions**.

| Sample ID | Lang | Reading Direction | Dimensions | Regions (SFX) | Difficulty Tags | Challenge Summary |
| :--- | :---: | :--- | :---: | :---: | :--- | :--- |
| `bench_01_shadow_temple_sfx` | `ja` | `rtl_vertical` | `864×1152` | `5 (2)` | `vertical_jp`, `screentone_overlap`, `borderless_sfx` | B&W dark screentone with stylized diagonal & vertical SFX overlapping artwork |
| `bench_02_magic_tower_manhwa` | `ko` | `ltr_top_to_bottom` | `756×1344` | `4 (1)` | `full_color_manhwa`, `borderless_sfx` | Full-color Korean vertical webtoon strip, translucent narration box, gradient SFX |
| `bench_03_protocol_zero_dense_jp` | `ja` | `rtl_vertical` | `1600×1200` | `17 (4)` | `vertical_jp`, `screentone_overlap`, `borderless_sfx` | 2-page RTL spread with station sign, tilted smartphone HUD, dark monologue, battle SFX |
| `bench_04_forgotten_gate_borderless` | `ja` | `rtl_vertical` | `864×1152` | `4 (0)` | `vertical_jp`, `screentone_overlap`, `borderless_sfx` | Vertical white-outlined borderless narration directly over intricate gears/chains |
| `bench_05_rooftop_bento_handwritten` | `ja` | `rtl_vertical` | `864×1152` | `7 (1)` | `vertical_jp`, `handwritten_margin`, `borderless_sfx` | Angled handwritten sticky note, borderless margin scrawls, heartbeat SFX |
| `bench_06_moon_shadow_brush` | `ja` | `rtl_vertical` | `864×1152` | `3 (1)` | `vertical_jp`, `brush_calligraphy`, `borderless_sfx` | Borderless whisper on dark ink clouds and horizontal sumi brush calligraphy over speedlines |
| `hard_07_jp_furigana_ruby_vertical` | `ja` | `rtl_vertical` | `864×1152` | `6 (0)` | `vertical_jp`, `furigana_ruby`, `screentone_overlap` | Dense ruby/furigana phonetic glosses beside vertical kanji (tests base-text vs. ruby disambiguation) |
| `hard_08_jp_overlapping_split_bubbles` | `ja` | `rtl_vertical` | `864×1152` | `8 (1)` | `vertical_jp`, `overlapping_bubbles`, `cross_gutter_bleed`, `borderless_sfx` | Figure-eight joined twin bubbles and exclamation bubbles bleeding across horizontal & vertical panel gutters |
| `hard_09_kr_webtoon_gradient_sfx` | `ko` | `ltr_top_to_bottom` | `756×1344` | `7 (3)` | `full_color_manhwa`, `borderless_sfx`, `gradient_translucent_sfx` | Full-color Korean webtoon with semi-transparent outlined SFX over multi-stop color gradients |
| `hard_10_zh_manhua_traditional_vertical` | `zh-TW` | `rtl_vertical` | `864×1152` | `6 (1)` | `traditional_zh_vertical`, `brush_calligraphy`, `borderless_sfx` | Traditional Chinese classical wuxia vertical serif bubbles, scroll boxes, and horizontal sword-technique title |
| `hard_11_jp_lowres_noisy_screentone` | `ja` | `rtl_vertical` | `720×960` | `6 (1)` | `vertical_jp`, `lowres_noisy_scan`, `screentone_overlap`, `borderless_sfx` | Lower-resolution aged tankobon scan with paper yellowing, 0.6° skew, dual-grid moiré, grain, and JPEG compression |
| `hard_12_en_western_comic_curved_sfx` | `en` | `ltr_top_to_bottom` | `864×1152` | `9 (3)` | `western_comic_italic`, `curved_sfx`, `borderless_sfx` | Full-color LTR Western comic with Ben-Day halftones, italic yellow narration boxes, and arc-curved SFX |

Full SHA-256 checksums and provenance attestations live in [`dataset/provenance.json`](dataset/provenance.json).

## Evaluation Metrics (`manga-ocr-bench` / `eval_ocr.py`)

`eval_ocr.py` / `manga-ocr-bench` uses **Python ≥ 3.10 standard library only** (zero third-party runtime dependencies) and reports three complementary metric families:

1. **Character Error Rate (CER)**:
   - Exact Wagner-Fischer Levenshtein edit distance over NFKC-normalized, whitespace-stripped reading-order text (`--unicode-form`, `--keep-whitespace`, `--strip-punctuation` configurable).
   - Reports corpus-level **Micro CER** ($\sum d_i / \sum |r_i|$), page-mean **Macro CER**, and breakdowns by `difficulty_tags` and `language`.
2. **Reading-Order Accuracy (Pairwise Accuracy & Kendall's $\tau$)**:
   - Predicted text regions are aligned 1-to-1 to ground-truth regions by lowest normalized block CER ($\le 0.50$ default threshold).
   - Across all matched region pairs $(i, j)$ with $g_i < g_j$, computes **Pairwise Reading-Order Accuracy** ($\text{concordant} / \text{total pairs}$) and **Kendall's $\tau$** ($(\text{concordant} - \text{discordant}) / \text{total pairs} \in [-1, 1]$). Pages with $< 2$ matched regions report `null` rather than fabricating a score.
3. **Out-of-Bubble / Borderless SFX Recall, Precision & CER**:
   - Measures detection/recognition **Recall** across the 18 `is_sfx=true` regions, optional **Precision** when predictions annotate `is_sfx`/`role`, and **Matched SFX Micro CER**.

## Measured Open-Source OCR Baselines (v2.0)

All numbers below were **directly executed** on CPU using public PyPI packages via [`benchmarks/run_open_source_baselines.py`](benchmarks/run_open_source_baselines.py) and scored with `manga-ocr-bench` (zero commercial or unmeasured numbers; raw prediction JSONLs are checked into [`benchmarks/predictions/`](benchmarks/predictions/) and full breakdown in [`benchmarks/open_source_baselines.md`](benchmarks/open_source_baselines.md) & [`benchmarks/open_source_baselines.json`](benchmarks/open_source_baselines.json)):

### Full 12-Plate Multilingual Benchmark (`ja` × 8, `ko` × 2, `zh-TW` × 1, `en` × 1 · 1,153 Ref Chars · 18 SFX)

| Run / Open-Source Engine | Scope | Micro CER ↓ | Macro CER ↓ | Pairwise Order Acc ↑ | Kendall's $\tau$ ↑ | SFX Recall ↑ |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| **Oracle Upper Bound** (`dataset/ground_truth.jsonl`) | `12/12` | `0.00%` (`0/1153`) | `0.00%` | `100.00%` | `1.0000` | `100.00%` (`18/18`) |
| **Synthetic Bubble-Only Ablation** (`examples/bubble_only_synthetic_demo.jsonl`, drops all SFX) | `12/12` | `9.11%` (`105/1153`) | `10.90%` | `100.00%` | `1.0000` | `0.00%` (`0/18`) |
| **RapidOCR ONNX (PP-OCRv4, v1.4.4)** | `12/12` | `70.08%` (`808/1153`) | `72.60%` | `100.00%` | `1.0000` | `22.22%` (`4/18`) |
| **EasyOCR (CRAFT + per-lang CRNN, v1.7.2)** | `12/12` | `76.41%` (`881/1153`) | `80.53%` | `94.74%` | `0.6667` | `38.89%` (`7/18`) |

### Japanese 8-Plate Subset (`ja` × 8 · 756 Ref Chars · 10 SFX)

| Open-Source Pipeline | Scope | Micro CER ↓ | Macro CER ↓ | Pairwise Order Acc ↑ | Kendall's $\tau$ ↑ | SFX Recall ↑ |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| **RapidOCR Detector + `manga-ocr` Recognizer (v0.1.16)** | `8/8` | `53.97%` (`408/756`) | `37.57%` | `89.23%` | `0.8452` | `20.00%` (`2/10`) |
| **RapidOCR ONNX (PP-OCRv4, v1.4.4)** | `8/8` | `74.87%` (`566/756`) | `74.25%` | `100.00%` | `1.0000` | `20.00%` (`2/10`) |
| **EasyOCR (CRAFT + per-lang CRNN, v1.7.2)** | `8/8` | `93.52%` (`707/756`) | `95.06%` | `33.33%` | `-0.3333` | `10.00%` (`1/10`) |

Key findings from our real CPU runs:
- Even with **perfect** speech-bubble recognition (synthetic bubble-only ablation), omitting out-of-bubble SFX incurs a **9.11% corpus CER** penalty overall—rising to **17.71% CER** on `brush_calligraphy` and **15.85% CER** on `gradient_translucent_sfx`.
- General-purpose document OCR engines (`RapidOCR`, `EasyOCR`) achieve much lower CER on horizontal English (`32.04%–48.06%`) and Korean (`38.21%` EasyOCR) than on vertical Japanese manga (`74.87%–93.52%`).
- Swapping in the manga-specialized `kha-white/manga-ocr` recognizer cuts Japanese Macro CER roughly in half (`74.25% → 37.57%`), while revealing that a general-purpose text detector still misses vertical columns and stylized SFX (`20.00%` SFX recall).

## Installation & Quick Start

Install the zero-dependency Python package directly from source (PEP 621 / `pyproject.toml`, Python ≥ 3.10):

```bash
pip install "git+https://github.com/MangaTranslate/manga-ocr-bench.git"
# Or from a local clone:
pip install -e .
```

The dataset plates and annotations are also mirrored on Hugging Face Datasets: [`MangaTranslate/manga-ocr-bench`](https://huggingface.co/datasets/MangaTranslate/manga-ocr-bench).

```bash
# 1. Validate dataset integrity (files, schema fields, and SHA-256 checksums)
manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --validate-only
# Equivalent standalone script invocation:
python3 eval_ocr.py --ground-truth dataset/ground_truth.jsonl --validate-only

# 2. Run unit & dataset regression tests
pytest -q

# 3. Evaluate any OCR predictions JSONL (e.g., bundled RapidOCR baseline)
manga-ocr-bench \
  --ground-truth dataset/ground_truth.jsonl \
  --predictions benchmarks/predictions/rapidocr_onnxruntime.jsonl \
  --report-json reports/eval_report.json \
  --report-md reports/eval_report.md
```

## Prediction File Format

Each line in `predictions.jsonl` must match [`schemas/predictions.schema.json`](schemas/predictions.schema.json):

```json
{
  "sample_id": "bench_01_shadow_temple_sfx",
  "regions": [
    { "order": 1, "kind": "speech_bubble", "is_sfx": false, "text": "覚悟しろ！" },
    { "order": 2, "kind": "sfx", "is_sfx": true, "text": "ゴゴゴ" }
  ]
}
```

Both `"regions"` and `"blocks"` keys are accepted by `eval_ocr.py`.

## Repository Layout

```text
manga-ocr-bench/
├── src/manga_ocr_bench/                     # PEP 621 installable Python package & CLI (`manga-ocr-bench`)
├── eval_ocr.py                              # Zero-dependency CLI evaluator (CER, reading order, SFX recall)
├── dataset/
│   ├── ground_truth.jsonl                   # 12 plates, 82 human-verified text regions, 18 SFX regions
│   ├── provenance.json                      # SHA-256 checksums, EXIF-free & copyright-free attestation
│   └── images/                              # 12 EXIF-stripped RGB test plates (6 PNG v1 + 6 JPEG v2)
├── benchmarks/
│   ├── run_open_source_baselines.py         # Reproducible CPU runner for RapidOCR, EasyOCR, and manga-ocr
│   ├── open_source_baselines.md             # Measured baseline report with exact versions & CLI commands
│   ├── open_source_baselines.json           # Full per-sample & per-tag baseline JSON metrics
│   └── predictions/                         # Raw prediction JSONLs for direct re-scoring
├── examples/
│   └── bubble_only_synthetic_demo.jsonl     # Synthetic ablation fixture across all 12 plates
├── schemas/
│   ├── ground_truth.schema.json             # JSON Schema (2020-12) for ground truth
│   └── predictions.schema.json              # JSON Schema (2020-12) for predictions
├── tests/
│   └── test_eval_ocr.py                     # Pytest suite covering CER, Kendall's tau, SFX, and SHA-256
├── assets/
│   ├── bench_contact_sheet.png              # v1 3×2 visual overview (plates 01–06)
│   └── bench_v2_contact_sheet.png           # v2 3×2 visual overview (plates 07–12)
├── HF_DATASET_CARD.md                       # Ready-to-upload Hugging Face Datasets card
├── pyproject.toml
└── LICENSE                                  # MIT License
```

## Citation

If you use **Manga-OCR-Bench** in academic work, evaluation reports, or OCR pipeline benchmarks, please cite:

```bibtex
@dataset{mangatranslate_manga_ocr_bench_2026,
  title     = {Manga-OCR-Bench: An Open Copyright-Free Multilingual Benchmark for Vertical Manga, Furigana, Screentone, Borderless SFX, and Reading-Order OCR},
  author    = {{MangaTranslate Engineering} and {Ficory LLC}},
  year      = {2026},
  version   = {2.0.0},
  url       = {https://github.com/MangaTranslate/manga-ocr-bench},
  license   = {MIT}
}
```

## Maintainer & Related Open-Source Resources

Maintained by **MangaTranslate ([mangatranslate.com](https://www.mangatranslate.com/))**, operated by **Ficory LLC**.

- **MCP Server & REST API v3 Starter Kit (MIT)**: [`MangaTranslate/mangatranslate-mcp`](https://github.com/MangaTranslate/mangatranslate-mcp)
- **Hugging Face Dataset**: [`MangaTranslate/manga-ocr-bench`](https://huggingface.co/datasets/MangaTranslate/manga-ocr-bench) ([`HF_DATASET_CARD.md`](HF_DATASET_CARD.md))
- **License**: [MIT License](LICENSE)
