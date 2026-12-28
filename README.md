# Manga-OCR-Bench by MangaTranslate.com

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![CI](https://github.com/MangaTranslate/manga-ocr-bench/actions/workflows/ci.yml/badge.svg)](https://github.com/MangaTranslate/manga-ocr-bench/actions/workflows/ci.yml)

**Manga-OCR-Bench** (maintained by **[MangaTranslate.com](https://www.mangatranslate.com/)**, operated by Ficory LLC) is an open, copyright-free evaluation benchmark and zero-dependency Python scoring suite for **manga and manhwa OCR pipelines**. It targets the failure modes that standard document OCR benchmarks miss: vertical Japanese RTL layouts, dense screentone overlap, borderless/angled sound effects (SFX), handwritten margin notes, sumi brush calligraphy over speedlines, and full-color Korean vertical webtoon strips.

![Manga-OCR-Bench 6-plate contact sheet](assets/bench_contact_sheet.png)

## Benchmark Composition

All 6 plates are original, copyright-free, EXIF-stripped RGB PNG images with zero real-person likenesses, zero watermarks, and zero PII, released under the **MIT License**. Ground-truth text and reading order were manually verified region-by-region (**40 annotated text regions**, **527 normalized reference characters**, including **9 out-of-bubble / stylized SFX regions**).

| Sample ID | Lang | Reading Direction | Dimensions | Regions (SFX) | Difficulty Tags | Challenge Summary |
| :--- | :---: | :--- | :---: | :---: | :--- | :--- |
| `bench_01_shadow_temple_sfx` | `ja` | `rtl_vertical` | `864×1152` | `5 (2)` | `vertical_jp`, `screentone_overlap`, `borderless_sfx` | B&W dark screentone with stylized diagonal & vertical SFX overlapping artwork |
| `bench_02_magic_tower_manhwa` | `ko` | `ltr_top_to_bottom` | `756×1344` | `4 (1)` | `full_color_manhwa`, `borderless_sfx` | Full-color Korean vertical webtoon strip, translucent narration box, gradient SFX |
| `bench_03_protocol_zero_dense_jp` | `ja` | `rtl_vertical` | `1600×1200` | `17 (4)` | `vertical_jp`, `screentone_overlap`, `borderless_sfx` | 2-page RTL spread with station sign, tilted smartphone HUD, dark monologue, battle SFX |
| `bench_04_forgotten_gate_borderless` | `ja` | `rtl_vertical` | `864×1152` | `4 (0)` | `vertical_jp`, `screentone_overlap`, `borderless_sfx` | Vertical white-outlined borderless narration directly over intricate gears/chains |
| `bench_05_rooftop_bento_handwritten` | `ja` | `rtl_vertical` | `864×1152` | `7 (1)` | `vertical_jp`, `handwritten_margin`, `borderless_sfx` | Angled handwritten sticky note, borderless margin scrawls, heartbeat SFX |
| `bench_06_moon_shadow_brush` | `ja` | `rtl_vertical` | `864×1152` | `3 (1)` | `vertical_jp`, `brush_calligraphy`, `borderless_sfx` | Borderless whisper on dark ink clouds and horizontal sumi brush calligraphy over speedlines |

Full SHA-256 checksums and provenance attestations live in [`dataset/provenance.json`](dataset/provenance.json).

## Evaluation Metrics (`eval_ocr.py`)

`eval_ocr.py` uses **Python ≥ 3.10 standard library only** (zero third-party runtime dependencies) and reports three complementary metric families:

1. **Character Error Rate (CER)**:
   - Exact Wagner-Fischer Levenshtein edit distance over NFKC-normalized, whitespace-stripped reading-order text (`--unicode-form`, `--keep-whitespace`, `--strip-punctuation` configurable).
   - Reports corpus-level **Micro CER** ($\sum d_i / \sum |r_i|$), page-mean **Macro CER**, and breakdowns by `difficulty_tags` and `language`.
2. **Reading-Order Accuracy (Pairwise Accuracy & Kendall's $\tau$)**:
   - Predicted text regions are aligned 1-to-1 to ground-truth regions by lowest normalized block CER ($\le 0.50$ default threshold).
   - Across all matched region pairs $(i, j)$ with $g_i < g_j$, computes **Pairwise Reading-Order Accuracy** ($\text{concordant} / \text{total pairs}$) and **Kendall's $\tau$** ($(\text{concordant} - \text{discordant}) / \text{total pairs} \in [-1, 1]$). Pages with $< 2$ matched regions report `null` rather than fabricating a score.
3. **Out-of-Bubble / Borderless SFX Recall, Precision & CER**:
   - Measures detection/recognition **Recall** across the 9 `is_sfx=true` regions, optional **Precision** when predictions annotate `is_sfx`/`role`, and **Matched SFX Micro CER**.

## Installation & Quick Start

Install the zero-dependency Python package directly from source (PEP 621 / `pyproject.toml`, Python ≥ 3.10):

```bash
pip install "git+https://github.com/MangaTranslate/manga-ocr-bench.git"
# Or from a local clone:
pip install -e .
```

The dataset plates and annotations are also mirrored on Hugging Face Datasets: [`MangaTranslate/manga-ocr-bench`](https://huggingface.co/datasets/MangaTranslate/manga-ocr-bench).

```bash
# 1. Validate dataset integrity (via installed CLI or standalone eval_ocr.py)
manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --validate-only
# (Equivalent backward-compatible script invocation:)
# 1. Validate dataset integrity (files, schema fields, and SHA-256 checksums)
python3 eval_ocr.py --ground-truth dataset/ground_truth.jsonl --validate-only

# 2. Run unit & dataset regression tests
pytest -q

# 3. Evaluate your OCR predictions JSONL and export JSON + Markdown reports
python3 eval_ocr.py \
  --ground-truth dataset/ground_truth.jsonl \
  --predictions path/to/your_predictions.jsonl \
  --report-json reports/eval_report.json \
  --report-md reports/eval_report.md
```

### Reference Sanity & Synthetic Ablation Runs

The table below lists **only directly executed `eval_ocr.py` runs** on this repository (no third-party or unmeasured model claims are reported here; contributors are welcome to submit reproducible prediction JSONL files via PR):

| Run / Fixture | Command | Micro CER | Macro CER | Pairwise Order Acc | Kendall's $\tau$ | SFX Recall |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| **Oracle Upper Bound** (`dataset/ground_truth.jsonl`) | `python3 eval_ocr.py --ground-truth dataset/ground_truth.jsonl --predictions dataset/ground_truth.jsonl` | `0.00%` (`0/527`) | `0.00%` | `100.00%` | `1.0000` | `100.00%` (`9/9`) |
| **Synthetic Bubble-Only Ablation** (`examples/bubble_only_synthetic_demo.jsonl`, drops all `is_sfx=true` regions) | `python3 eval_ocr.py --ground-truth dataset/ground_truth.jsonl --predictions examples/bubble_only_synthetic_demo.jsonl` | `8.92%` (`47/527`) | `12.90%` | `100.00%` | `1.0000` | `0.00%` (`0/9`) |

Notice that even with **perfect** speech-bubble recognition, omitting out-of-bubble SFX incurs an **8.92% corpus CER** penalty overall—rising to **32.14% CER** on `brush_calligraphy` (`bench_06`) and **9.76% CER** on `full_color_manhwa` (`bench_02`).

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
│   ├── ground_truth.jsonl                   # 6 plates, 40 human-verified text regions, 9 SFX regions
│   ├── provenance.json                      # SHA-256 checksums, EXIF-free & copyright-free attestation
│   └── images/                              # 6 EXIF-stripped RGB PNG test plates
├── examples/
│   └── bubble_only_synthetic_demo.jsonl     # Synthetic ablation fixture for CLI demonstration
├── schemas/
│   ├── ground_truth.schema.json             # JSON Schema (2020-12) for ground truth
│   └── predictions.schema.json              # JSON Schema (2020-12) for predictions
├── tests/
│   └── test_eval_ocr.py                     # Pytest suite covering CER, Kendall's tau, SFX, and SHA-256
├── assets/
│   └── bench_contact_sheet.png              # 3×2 visual overview of all 6 benchmark plates
├── HF_DATASET_CARD.md                       # Ready-to-upload Hugging Face Datasets card
├── pyproject.toml
└── LICENSE                                  # MIT License
```

## Citation

If you use **Manga-OCR-Bench** in academic work, evaluation reports, or OCR pipeline benchmarks, please cite:

```bibtex
@dataset{mangatranslate_manga_ocr_bench_2026,
  title     = {Manga-OCR-Bench: An Open Copyright-Free Benchmark for Vertical Manga, Screentone, Borderless SFX, and Reading-Order OCR},
  author    = {{MangaTranslate Engineering} and {Ficory LLC}},
  year      = {2026},
  url       = {https://github.com/MangaTranslate/manga-ocr-bench},
  license   = {MIT}
}
```

## Maintainer & Related Open-Source Resources

Maintained by **MangaTranslate ([mangatranslate.com](https://www.mangatranslate.com/))**, operated by **Ficory LLC**.

- **MCP Server & REST API v3 Starter Kit (MIT)**: [`MangaTranslate/mangatranslate-mcp`](https://github.com/MangaTranslate/mangatranslate-mcp)
- **Hugging Face Dataset**: [`MangaTranslate/manga-ocr-bench`](https://huggingface.co/datasets/MangaTranslate/manga-ocr-bench) ([`HF_DATASET_CARD.md`](HF_DATASET_CARD.md))
- **License**: [MIT License](LICENSE)
