# Manga-OCR-Bench by MangaTranslate.com

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![CI](https://github.com/MangaTranslate/manga-ocr-bench/actions/workflows/ci.yml/badge.svg)](https://github.com/MangaTranslate/manga-ocr-bench/actions/workflows/ci.yml)

**Manga-OCR-Bench** (maintained by **[MangaTranslate.com](https://www.mangatranslate.com/)**, operated by Ficory LLC) is an open, copyright-free multilingual evaluation benchmark and zero-dependency Python scoring suite for **single-page manga, manhwa, manhua, and comic OCR pipelines**. It focuses on the real-world comic typography failure modes that standard document OCR benchmarks overlook: vertical Japanese RTL layouts, screentone overlap, aged low-res moiré scans, borderless/curved/gradient sound effects (SFX), handwritten margin notes, sumi brush calligraphy, Traditional Chinese wuxia & sci-fi manhua (both vertical RTL and horizontal LTR), full-color Korean webtoon strips, and Western comic italic captions.

> **Scope & Transparency Note**: Manga-OCR-Bench v3.0 is intentionally scoped as a compact, pixel-verified **single-page multilingual benchmark** (24 plates across Japanese, Korean, Traditional Chinese, and English) emphasizing speech bubbles, borderless/stylized SFX, vertical text, screentone, and full-color manhwa/manhua/Western comics. All open-source baselines ran locally on deterministic CPU; **MangaTranslate Production API v3** ran against the live public `https://www.mangatranslate.com/api/v3/` endpoint and is independently reproducible by any third party using [`benchmarks/run_mangatranslate_api.py`](benchmarks/run_mangatranslate_api.py).

## Benchmark Composition (v3.0 — 24 Single-Page Plates, 109 Regions, 4 Languages)

All **24 single-page plates** (21 RGB PNG plates + 3 RGB JPEG plates) are original, copyright-free, EXIF-stripped images with zero real-person likenesses, zero copyrighted characters, zero watermarks, and zero PII, released under the **MIT License**. Ground-truth text and reading order were manually verified region-by-region (**109 annotated text regions**, **1,280 normalized reference characters**, including **28 out-of-bubble / stylized SFX regions**) across **4 languages** (`ja` × 10, `ko` × 5, `zh-TW` × 5, `en` × 4) and **12 difficulty dimensions**.

| Sample ID | Lang | Reading Direction | Dimensions | Regions (SFX) | Difficulty Tags | Challenge Summary |
| :--- | :---: | :--- | :---: | :---: | :--- | :--- |
| `bench_01_shadow_temple_sfx` | `ja` | `rtl_vertical` | `864×1152` | `5 (2)` | `vertical_jp`, `screentone_overlap`, `borderless_sfx` | B&W dark screentone with stylized diagonal & vertical SFX overlapping artwork |
| `bench_02_magic_tower_manhwa` | `ko` | `ltr_top_to_bottom` | `756×1344` | `4 (1)` | `full_color_manhwa`, `borderless_sfx` | Full-color Korean vertical webtoon strip, translucent narration box, gradient SFX |
| `bench_04_forgotten_gate_borderless` | `ja` | `rtl_vertical` | `864×1152` | `4 (0)` | `vertical_jp`, `screentone_overlap`, `borderless_sfx` | Vertical white-outlined borderless narration directly over intricate gears/chains |
| `bench_05_rooftop_bento_handwritten` | `ja` | `rtl_vertical` | `864×1152` | `7 (1)` | `vertical_jp`, `handwritten_margin`, `borderless_sfx` | Angled handwritten sticky note, borderless margin scrawls, heartbeat SFX |
| `bench_06_moon_shadow_brush` | `ja` | `rtl_vertical` | `864×1152` | `3 (1)` | `vertical_jp`, `brush_calligraphy`, `borderless_sfx` | Borderless whisper on dark ink clouds and horizontal sumi brush calligraphy over speedlines |
| `hard_09_kr_webtoon_gradient_sfx` | `ko` | `ltr_top_to_bottom` | `756×1344` | `7 (3)` | `full_color_manhwa`, `borderless_sfx`, `gradient_translucent_sfx` | Full-color Korean webtoon with semi-transparent outlined SFX over multi-stop color gradients |
| `hard_11_jp_lowres_noisy_screentone` | `ja` | `rtl_vertical` | `720×960` | `6 (1)` | `vertical_jp`, `lowres_noisy_scan`, `screentone_overlap`, `borderless_sfx` | Lower-resolution aged tankobon scan with paper yellowing, 0.6° skew, dual-grid moiré, grain, and JPEG compression |
| `hard_12_en_western_comic_curved_sfx` | `en` | `ltr_top_to_bottom` | `864×1152` | `9 (3)` | `western_comic_italic`, `curved_sfx`, `borderless_sfx` | Full-color LTR Western comic with Ben-Day halftones, italic yellow narration boxes, and arc-curved SFX |
| `bench_13_cyber_alley_neon_ja` | `ja` | `rtl_vertical` | `864×1152` | `4 (1)` | `vertical_jp`, `screentone_overlap`, `borderless_sfx` | B&W cyberpunk rain alley with vertical RTL speech bubbles and diagonal katakana SFX |
| `bench_14_shrine_spirit_fox_ja` | `ja` | `rtl_vertical` | `864×1152` | `4 (1)` | `vertical_jp`, `screentone_overlap`, `borderless_sfx` | Nighttime torii shrine with white-outlined borderless vertical narration and floating SFX |
| `bench_15_sports_final_shot_ja` | `ja` | `rtl_vertical` | `864×1152` | `4 (1)` | `vertical_jp`, `screentone_overlap`, `borderless_sfx` | B&W shonen sports buzzer-beater with speedlines, jagged shout bubble, and sumi sneaker-stop SFX |
| `bench_16_snow_mountain_samurai_ja` | `ja` | `rtl_vertical` | `864×1152` | `4 (1)` | `vertical_jp`, `brush_calligraphy`, `borderless_sfx` | Ink-wash snowy mountain samurai duel with sumi calligraphy blade-clash SFX |
| `bench_17_mecha_cockpit_alert_ja` | `ja` | `rtl_vertical` | `864×1152` | `4 (1)` | `vertical_jp`, `screentone_overlap`, `borderless_sfx` | High-contrast B&W mecha cockpit launch with speedlines and wide-span roaring thruster SFX |
| `bench_18_martial_murim_sword_ko` | `ko` | `ltr_top_to_bottom` | `756×1344` | `4 (1)` | `full_color_manhwa`, `borderless_sfx`, `gradient_translucent_sfx` | Full-color Korean murim martial-arts strip with dark-framed narration and glowing golden sword-slash SFX |
| `bench_19_scifi_academy_gate_ko` | `ko` | `ltr_top_to_bottom` | `756×1344` | `4 (1)` | `full_color_manhwa`, `borderless_sfx`, `gradient_translucent_sfx` | Full-color Korean sci-fi academy webtoon with glowing cyan HUD caption and holographic resonance SFX |
| `bench_20_cafe_rain_confession_ko` | `ko` | `ltr_top_to_bottom` | `864×1152` | `4 (1)` | `full_color_manhwa`, `borderless_sfx` | Full-color Korean romance webtoon with cream narration box and vertical hand-drawn window rain SFX |
| `bench_21_wuxia_bamboo_duel_zhtw` | `zh-TW` | `ltr_top_to_bottom` | `864×1152` | `4 (1)` | `traditional_zh_manhua`, `brush_calligraphy`, `borderless_sfx` | Full-color ink-wash Traditional Chinese wuxia manhua with metallic gold brushstroke sword-clash SFX |
| `bench_22_xianxia_cloud_palace_zhtw` | `zh-TW` | `ltr_top_to_bottom` | `864×1152` | `4 (1)` | `traditional_zh_manhua`, `borderless_sfx`, `gradient_translucent_sfx` | Full-color xianxia Traditional Chinese manhua with gilded narration plaque and glowing thunder SFX |
| `bench_23_mecha_harbor_defense_zhtw` | `zh-TW` | `ltr_top_to_bottom` | `864×1152` | `4 (1)` | `traditional_zh_manhua`, `borderless_sfx` | Full-color Traditional Chinese sci-fi mecha manhua with crimson-outlined impact SFX |
| `bench_24_tea_house_jianghu_zhtw` | `zh-TW` | `rtl_vertical` | `864×1152` | `4 (1)` | `traditional_zh_vertical`, `borderless_sfx` | Classical vertical RTL Traditional Chinese wuxia manhua with ornate scroll narration and teacup SFX |
| `bench_25_alchemist_scroll_lab_zhtw` | `zh-TW` | `ltr_top_to_bottom` | `864×1152` | `4 (1)` | `traditional_zh_manhua`, `borderless_sfx`, `gradient_translucent_sfx` | Full-color fantasy alchemy Traditional Chinese manhua with emerald resonance SFX over mist |
| `bench_26_noir_rain_detective_en` | `en` | `ltr_top_to_bottom` | `864×1152` | `4 (1)` | `western_comic_italic`, `borderless_sfx` | Inked noir detective Western comic with angled italic caption box and door-breach SFX |
| `bench_27_starship_bridge_alert_en` | `en` | `ltr_top_to_bottom` | `864×1152` | `4 (1)` | `western_comic_italic`, `curved_sfx`, `borderless_sfx` | Retro sci-fi Western comic with italic yellow caption box and curved space-thruster SFX |
| `bench_28_mountain_rescue_blizzard_en` | `en` | `ltr_top_to_bottom` | `864×1152` | `4 (1)` | `western_comic_italic`, `borderless_sfx` | Alpine blizzard rescue Western comic with radio bubbles and iced jagged thunder SFX |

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
   - Measures detection/recognition **Recall** across the 28 `is_sfx=true` regions, optional **Precision** when predictions annotate `is_sfx`/`role`, and **Matched SFX Micro CER**.

## Measured 4-Engine OCR Benchmark (v3.0)

All numbers below were **directly executed** on the exact same 24 plates (`dataset/ground_truth.jsonl`, 109 regions, 1,280 normalized reference chars, 28 SFX) and scored with the identical `manga-ocr-bench` evaluator. Raw prediction JSONLs are checked into [`benchmarks/predictions/`](benchmarks/predictions/) and full per-sample/per-tag breakdowns live in [`benchmarks/open_source_baselines.md`](benchmarks/open_source_baselines.md) & [`benchmarks/open_source_baselines.json`](benchmarks/open_source_baselines.json):

- **MangaTranslate Production API v3 (Document v5)**: Measured via live public HTTPS API (`https://www.mangatranslate.com/api/v3/`, `translator="auto"`, `blocks[i].text.source`); independently reproducible via `MANGA_API_KEY=<your-key> python3 benchmarks/run_mangatranslate_api.py`.
- **EasyOCR v1.7.2, RapidOCR ONNX v1.4.4, RapidOCR + `manga-ocr` v0.1.16**: Measured locally on deterministic CPU (`gpu=False` / `force_cpu=True`) via [`benchmarks/run_open_source_baselines.py`](benchmarks/run_open_source_baselines.py).

### 1. Full 24-Plate Multilingual Leaderboard (`ja` × 10, `ko` × 5, `zh-TW` × 5, `en` × 4 · 1,280 Ref Chars · 28 SFX)

| Engine / Reference | Execution | Scope | Micro CER ↓ | Macro CER ↓ | Pairwise Order Acc ↑ | Kendall's $\tau$ ↑ | SFX Recall ↑ |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| **Oracle Upper Bound** (`dataset/ground_truth.jsonl`) | Reference | `24/24` | `0.00%` (`0/1280`) | `0.00%` | `100.00%` | `1.0000` | `100.00%` (`28/28`) |
| **MangaTranslate Production API v3 (Document v5)** | Public HTTPS API | `24/24` | **`2.11%`** (`27/1280`) | **`1.34%`** | **`99.53%`** | **`0.9977`** | **`100.00%`** (`28/28`) |
| **Synthetic Bubble-Only Ablation** (`examples/bubble_only_synthetic_demo.jsonl`, drops all 28 SFX) | Reference Ablation | `24/24` | `11.02%` (`141/1280`) | `11.66%` | `100.00%` | `1.0000` | `0.00%` (`0/28`) |
| **EasyOCR (CRAFT + per-lang CRNN, v1.7.2)** | Open-Source CPU | `24/24` | `57.50%` (`736/1280`) | `63.51%` | `100.00%`\* | `1.0000`\* | `53.57%` (`15/28`) |
| **RapidOCR ONNX (PP-OCRv4, v1.4.4)** | Open-Source CPU | `24/24` | `62.42%` (`799/1280`) | `64.97%` | `100.00%`\* | `1.0000`\* | `28.57%` (`8/28`) |

\* Reading-order metrics are only defined on pages with $\ge 2$ matched regions (`null`/excluded otherwise): MangaTranslate matched $\ge 2$ regions on all `24/24` plates, whereas `EasyOCR` and `RapidOCR` matched $\ge 2$ regions only on a subset of horizontal plates (and `0/10` on Japanese vertical plates).

### 2. Japanese 10-Plate Subset (`ja` × 10 · 445 Ref Chars · 10 SFX)

| Pipeline | Execution | Scope | Micro CER ↓ | Macro CER ↓ | Pairwise Order Acc ↑ | Kendall's $\tau$ ↑ | SFX Recall ↑ |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| **MangaTranslate Production API v3 (Document v5)** | Public HTTPS API | `10/10` | **`1.12%`** (`5/445`) | **`1.26%`** | **`100.00%`** | **`1.0000`** | **`100.00%`** (`10/10`) |
| **RapidOCR Detector + `manga-ocr` Recognizer (v0.1.16)** | Open-Source CPU | `10/10` | `33.71%` (`150/445`) | `33.75%` | `96.30%` | `0.9259` | `20.00%` (`2/10`) |
| **RapidOCR ONNX (PP-OCRv4, v1.4.4)** | Open-Source CPU | `10/10` | `73.03%` (`325/445`) | `73.72%` | `N/A` | `N/A` | `10.00%` (`1/10`) |
| **EasyOCR (CRAFT + per-lang CRNN, v1.7.2)** | Open-Source CPU | `10/10` | `96.18%` (`428/445`) | `95.85%` | `N/A` | `N/A` | `10.00%` (`1/10`) |

### 3. Per-Language Micro CER Breakdown (All 24 Plates)

| Language | Plates | Ref Chars | MangaTranslate API v3 ↓ | RapidOCR ONNX ↓ | EasyOCR ↓ |
| :--- | :---: | ---: | ---: | ---: | ---: |
| `en` | 4 | 450 | **`3.78%`** | `45.78%` | `31.33%` |
| `ja` | 10 | 445 | **`1.12%`** | `73.03%` | `96.18%` |
| `ko` | 5 | 222 | **`2.25%`** | `96.40%` | `40.09%` |
| `zh-TW` | 5 | 163 | **`0.00%`** | `33.13%` | `47.85%` |

Key empirical takeaways:
- Even with **perfect** speech-bubble recognition (synthetic bubble-only ablation), omitting out-of-bubble SFX incurs an **11.02% corpus Micro CER** penalty (`141/1280` missing characters).
- Across all 24 multilingual single-page plates, **MangaTranslate Production API v3** achieves **2.11% Micro CER** (`1.34%` Macro CER), **99.53% reading-order accuracy** ($\tau = 0.9977$), and **100.00% SFX Recall (28/28)** — including **1.12% Micro CER** on JA-10 and **0.00% Micro CER** on ZH-TW-5.
- General-purpose horizontal OCR engines (`RapidOCR`, `EasyOCR`) struggle heavily on vertical Japanese columns and stylized SFX; pairing RapidOCR detection with `kha-white/manga-ocr` drops JA-10 Micro CER from `73.03%` to `33.71%`, exposing text detection & borderless SFX (`20.00%` recall) as the primary bottleneck.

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

# 3. Re-score any bundled prediction JSONL (e.g., MangaTranslate API v3 or RapidOCR)
manga-ocr-bench \
  --ground-truth dataset/ground_truth.jsonl \
  --predictions benchmarks/predictions/mangatranslate_api_v3.jsonl \
  --report-json reports/eval_report.json \
  --report-md reports/eval_report.md

# 4. Independently reproduce MangaTranslate Production API v3 with your own API key
MANGA_API_KEY=<your-personal-key> python3 benchmarks/run_mangatranslate_api.py --evaluate

# 5. Independently reproduce local CPU open-source baselines (requires optional OCR deps)
python3 benchmarks/run_open_source_baselines.py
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
│   ├── ground_truth.jsonl                   # 24 plates, 109 human-verified text regions, 28 SFX regions
│   ├── provenance.json                      # SHA-256 checksums, EXIF-free & copyright-free attestation
│   └── images/                              # 24 EXIF-stripped RGB single-page plates (21 PNG + 3 JPEG)
├── benchmarks/
│   ├── run_mangatranslate_api.py            # Zero-dep MIT script to reproduce Production API v3 via MANGA_API_KEY
│   ├── run_open_source_baselines.py         # Reproducible CPU runner for RapidOCR, EasyOCR, and manga-ocr
│   ├── open_source_baselines.md             # Measured 4-engine benchmark report with exact versions & CLI commands
│   ├── open_source_baselines.json           # Full per-sample, per-language & per-tag JSON metrics
│   └── predictions/                         # Raw prediction JSONLs for all 4 engines (direct re-scoring)
├── examples/
│   └── bubble_only_synthetic_demo.jsonl     # Synthetic bubble-only ablation fixture across all 24 plates
├── schemas/
│   ├── ground_truth.schema.json             # JSON Schema (2020-12) for ground truth
│   └── predictions.schema.json              # JSON Schema (2020-12) for predictions
├── tests/
│   └── test_eval_ocr.py                     # Pytest suite covering CER, Kendall's tau, SFX, SHA-256 & baselines
├── HF_DATASET_CARD.md                       # Ready-to-upload Hugging Face Datasets card
├── CITATION.cff                             # CFF 1.2.0 citation metadata
├── pyproject.toml
└── LICENSE                                  # MIT License
```

## Citation

If you use **Manga-OCR-Bench** in academic work, evaluation reports, or OCR pipeline benchmarks, please cite:

```bibtex
@dataset{mangatranslate_manga_ocr_bench_2026,
  title     = {Manga-OCR-Bench: An Open Copyright-Free Multilingual Benchmark for Single-Page Manga, Manhwa, Manhua, Borderless SFX, and Reading-Order OCR},
  author    = {{MangaTranslate Engineering} and {Ficory LLC}},
  year      = {2026},
  version   = {3.0.0},
  url       = {https://github.com/MangaTranslate/manga-ocr-bench},
  license   = {MIT}
}
```

## Maintainer & Related Open-Source Resources

Maintained by **MangaTranslate ([mangatranslate.com](https://www.mangatranslate.com/))**, operated by **Ficory LLC**.

- **MCP Server & REST API v3 Starter Kit (MIT)**: [`MangaTranslate/mangatranslate-mcp`](https://github.com/MangaTranslate/mangatranslate-mcp)
- **Hugging Face Dataset**: [`MangaTranslate/manga-ocr-bench`](https://huggingface.co/datasets/MangaTranslate/manga-ocr-bench) ([`HF_DATASET_CARD.md`](HF_DATASET_CARD.md))
- **License**: [MIT License](LICENSE)
