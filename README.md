# Manga-OCR-Bench by MangaTranslate.com

[![Code License: MIT](https://img.shields.io/badge/Code%20License-MIT-blue.svg)](LICENSE)
[![Dataset License: CC0-1.0](https://img.shields.io/badge/Dataset%20License-CC0--1.0-green.svg)](https://creativecommons.org/publicdomain/zero/1.0/)
[![CI](https://github.com/MangaTranslate/manga-ocr-bench/actions/workflows/ci.yml/badge.svg)](https://github.com/MangaTranslate/manga-ocr-bench/actions/workflows/ci.yml)

**Manga-OCR-Bench** (maintained by **[MangaTranslate.com](https://www.mangatranslate.com/)**, operated by Ficory LLC) is an open, copyright-free multilingual evaluation benchmark and zero-dependency Python scoring suite for **single-page manga, manhwa, manhua, and comic OCR pipelines**. It focuses on the comic typography failure modes that standard document OCR benchmarks overlook: vertical Japanese RTL layouts, screentone overlap, aged low-res moiré scans, borderless/curved/gradient sound effects (SFX), handwritten margin notes, sumi brush calligraphy, Traditional Chinese wuxia & sci-fi manhua (both vertical RTL and horizontal LTR), full-color Korean webtoon strips, and Western comic italic captions.

- **Dual Licensing (Unambiguous Reuse)**: All **evaluation code, CLI, schemas, and benchmark scripts** are released under the **[MIT License](LICENSE)**; all **24 benchmark images and manually verified ground-truth annotations** (`dataset/`) are dedicated to the Public Domain under **[CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/)**.
- **Normalization Standard**: All CER and block-matching evaluations apply deterministic Unicode **`NFKC`** normalization (whitespace stripped, punctuation preserved by default).

## Benchmark Composition (v3.2.1 — 24 Single-Page Plates, 109 Regions, 4 Languages)

All **24 single-page plates** (**21 AI-illustrated RGB PNG comic plates** + **3 programmatic Pillow geometric stress-test RGB JPEG plates**: `hard_09`, `hard_11`, `hard_12`) are original copyright-free test artwork with zero real-person likenesses, zero copyrighted characters, zero watermarks, zero EXIF metadata, and zero PII, released under **CC0-1.0**. Ground-truth text and reading order were manually verified region-by-region (**109 annotated text regions**, mean **4.54 regions/page**, **1,280 Unicode NFKC-normalized reference characters**, including **28 out-of-bubble / stylized SFX regions**) across **4 languages** (`ja` × 10, `ko` × 5, `zh-TW` × 5, `en` × 4) and **12 difficulty dimensions**.

| Sample ID | Lang | Reading Direction | Dimensions | Regions (SFX) | Difficulty Tags | Challenge Summary |
| :--- | :---: | :--- | :---: | :---: | :--- | :--- |
| `bench_01_shadow_temple_sfx` | `ja` | `rtl_vertical` | `864×1152` | `5 (2)` | `vertical_jp`, `screentone_overlap`, `borderless_sfx` | B&W dark screentone with stylized diagonal & vertical SFX overlapping artwork |
| `bench_02_magic_tower_manhwa` | `ko` | `ltr_top_to_bottom` | `756×1344` | `4 (1)` | `full_color_manhwa`, `borderless_sfx` | Full-color Korean vertical webtoon strip, translucent narration box, gradient SFX |
| `bench_04_forgotten_gate_borderless` | `ja` | `rtl_vertical` | `864×1152` | `4 (0)` | `vertical_jp`, `screentone_overlap`, `borderless_sfx` | Vertical white-outlined borderless narration directly over intricate gears/chains |
| `bench_05_rooftop_bento_handwritten` | `ja` | `rtl_vertical` | `864×1152` | `7 (1)` | `vertical_jp`, `handwritten_margin`, `borderless_sfx` | Angled handwritten sticky note, borderless margin scrawls, heartbeat SFX |
| `bench_06_moon_shadow_brush` | `ja` | `rtl_vertical` | `864×1152` | `3 (1)` | `vertical_jp`, `screentone_overlap`, `brush_calligraphy`, `borderless_sfx` | Borderless whisper on dark ink clouds and horizontal sumi brush calligraphy over speedlines |
| `hard_09_kr_webtoon_gradient_sfx` | `ko` | `ltr_top_to_bottom` | `756×1344` | `7 (3)` | `full_color_manhwa`, `borderless_sfx`, `gradient_translucent_sfx` | Programmatic Pillow geometric stress plate with opaque white-stroked diagonal SFX and solid dark-blue narration boxes over a vertical dark gradient |
| `hard_11_jp_lowres_noisy_screentone` | `ja` | `rtl_vertical` | `720×960` | `6 (1)` | `vertical_jp`, `lowres_noisy_scan`, `screentone_overlap`, `borderless_sfx` | Programmatic Pillow geometric stress plate simulating a low-res aged tankobon scan with skew, moiré, grain, vertical line occlusion across horizontal `ザーッ…`, and near-full-size small kana `ッ` |
| `hard_12_en_western_comic_curved_sfx` | `en` | `ltr_top_to_bottom` | `864×1152` | `9 (3)` | `western_comic_italic`, `curved_sfx`, `borderless_sfx` | Programmatic Pillow geometric stress plate with multi-panel Western comic bubbles, Ben-Day halftones, italic yellow narration boxes, and curved/angled SFX |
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

1. **Character Error Rate (CER — Unicode `NFKC` Normalization)**:
   - Exact Wagner-Fischer Levenshtein edit distance over **Unicode `NFKC`**-normalized, whitespace-stripped reading-order text (`--unicode-form`, `--keep-whitespace`, `--strip-punctuation` configurable).
   - Reports corpus-level **Micro CER** ($\sum d_i / \sum |r_i|$), unrounded per-page mean **Macro CER**, and breakdowns by `difficulty_tags` and `language`.
   - Pass `--evaluated-only` when scoring language-subset prediction JSONLs (e.g., 19-plate RapidOCR or 10-plate JA-10 `manga-ocr`) so omitted samples are excluded rather than penalized as empty predictions.
2. **Reading-Order Accuracy (Pairwise Accuracy & Kendall's $\tau$ with Matched-Page Denominator)**:
   - Predicted text regions are aligned 1-to-1 to ground-truth regions by lowest normalized block CER ($\le 0.50$ default threshold).
   - Across all matched region pairs $(i, j)$ with $g_i < g_j$, computes **Pairwise Reading-Order Accuracy** ($\text{concordant} / \text{total pairs}$) and **Kendall's $\tau$** ($(\text{concordant} - \text{discordant}) / \text{total pairs} \in [-1, 1]$). Pages with $< 2$ matched regions report `null` rather than fabricating a score, and all summary tables explicitly display `(n=matched/evaluated)`.
3. **Out-of-Bubble / Borderless SFX Text-Recovery Recall, `is_sfx` Classification & CER**:
   - **SFX Text-Recovery Recall** measures how many of the 28 `is_sfx=true` ground-truth regions have their text recovered (matched at block CER $\le 0.50$, regardless of whether the OCR engine emits an `is_sfx` type tag — ensuring fair comparison with generic OCR engines that output no semantic role).
   - When predictions annotate `is_sfx`/`role` (such as `MangaTranslate API v3`), the evaluator also reports strict **`is_sfx` Classification Recall** (`75.00%`, `21/28`), **`is_sfx` Precision** (`84.00%`, `21/25`), and **Matched SFX Micro CER** (`10.64%`).

## Measured 4-Engine OCR Benchmark (v3.2.1)

All numbers below were **directly executed** on the 24 single-page plates (`dataset/ground_truth.jsonl`, 109 regions, 1,280 Unicode `NFKC`-normalized reference chars, 28 SFX) and scored with `manga-ocr-bench v3.2.1`. Raw prediction JSONLs are checked into [`benchmarks/predictions/`](benchmarks/predictions/) and full per-sample/per-tag breakdowns live in [`benchmarks/open_source_baselines.md`](benchmarks/open_source_baselines.md) & [`benchmarks/open_source_baselines.json`](benchmarks/open_source_baselines.json):

- **MangaTranslate Production API v3 (Document v5)**: Measured via live public HTTPS API (`https://www.mangatranslate.com/api/v3/`, `translator="auto"`, `blocks[i].text.source`); independently reproducible via `MANGA_API_KEY=<your-key> python3 benchmarks/run_mangatranslate_api.py`.
- **EasyOCR v1.7.2, RapidOCR ONNX v1.4.4, RapidOCR + `manga-ocr` v0.1.16**: Measured locally on deterministic CPU (`gpu=False` / `force_cpu=True`) via [`benchmarks/run_open_source_baselines.py`](benchmarks/run_open_source_baselines.py) using overlap-aware spatial bubble clustering on both LTR and RTL pages. Default `RapidOCR ONNX (ch_PP-OCRv4)` does not ship a Korean Hangul dictionary and is therefore evaluated strictly on its **19 supported plates** (`ja` + `zh-TW` + `en`, 1,058 ref chars, 21 SFX) using `--evaluated-only`.

### 1. Multilingual Leaderboard (`ja` × 10, `ko` × 5, `zh-TW` × 5, `en` × 4 · 1,280 Ref Chars · 28 SFX)

| Engine / Reference | Execution | Scope | Micro CER ↓ | Macro CER ↓ | Reading Order Acc ↑ | Kendall's $\tau$ ↑ | SFX Text-Recovery Recall ↑ |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| **Oracle Upper Bound** (`dataset/ground_truth.jsonl`) | Reference | `24/24` | `0.00%` (`0/1280`) | `0.00%` | `100.00% (n=24/24)` | `1.0000 (n=24/24)` | `100.00%` (`28/28`) |
| **MangaTranslate Production API v3 (Document v5)** | Production Cloud API | `24/24` | **`2.11%`** (`27/1280`) | **`1.34%`** | **`99.53% (n=24/24)`** | **`0.9977 (n=24/24)`** | **`100.00%`** (`28/28`)\* |
| **Synthetic Bubble-Only Ablation** (`examples/bubble_only_synthetic_demo.jsonl`, drops all 28 SFX) | Reference Ablation | `24/24` | `11.02%` (`141/1280`) | `11.66%` | `100.00% (n=24/24)` | `1.0000 (n=24/24)` | `0.00%` (`0/28`) |
| **EasyOCR (CRAFT + per-lang CRNN, v1.7.2)** | Open-Source CPU | `24/24` | `42.58%` (`545/1280`) | `50.34%` | `99.08% (n=13/24)` | `0.9957 (n=13/24)` | `53.57%` (`15/28`) |
| **RapidOCR ONNX (PP-OCRv4, v1.4.4)** | Open-Source CPU | `19/19 (no KO)` | `34.22%` (`362/1058`) | `42.92%` | `100.00% (n=9/19)` | `1.0000 (n=9/19)` | `38.10%` (`8/21`) |

\* For `MangaTranslate Production API v3`, **SFX Text-Recovery Recall** is `100.00%` (`28/28`, of which `4/28` are `CER=0.500` boundary matches on `bench_01/05/17/20`), while strict **`is_sfx` type classification recall** is `75.00%` (`21/28`), **`is_sfx` precision** is `84.00%` (`21/25`; all 4 unmatched `is_sfx` items are split-SFX fragments rather than dialogue false positives), **matched SFX Micro CER** is `10.64%`, and a single reading-order swap on `hard_12` accounts for `16/27` of all MT edits.

### 2. Japanese 10-Plate Subset (`ja` × 10 · 445 Ref Chars · 10 SFX)

| Pipeline | Execution | Scope | Micro CER ↓ | Macro CER ↓ | Reading Order Acc ↑ | Kendall's $\tau$ ↑ | SFX Text-Recovery Recall ↑ |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| **MangaTranslate Production API v3 (Document v5)** | Production Cloud API | `10/10` | **`1.12%`** (`5/445`) | **`1.26%`** | **`100.00% (n=10/10)`** | **`1.0000 (n=10/10)`** | **`100.00%`** (`10/10`) |
| **RapidOCR Detector + `manga-ocr` Recognizer (v0.1.16)** | Open-Source CPU | `10/10` | `31.01%` (`138/445`) | `30.82%` | `100.00% (n=10/10)` | `1.0000 (n=10/10)` | `20.00%` (`2/10`) |
| **RapidOCR ONNX (PP-OCRv4, v1.4.4)** | Open-Source CPU | `10/10` | `72.13%` (`321/445`) | `72.81%` | `N/A (n=0/10)` | `N/A (n=0/10)` | `10.00%` (`1/10`) |
| **EasyOCR (CRAFT + per-lang CRNN, v1.7.2)** | Open-Source CPU | `10/10` | `96.18%` (`428/445`) | `95.85%` | `N/A (n=0/10)` | `N/A (n=0/10)` | `10.00%` (`1/10`) |

### 3. Per-Language Micro CER Breakdown (All 24 Plates)

| Language | Plates | Ref Chars | MangaTranslate API v3 ↓ | EasyOCR (CPU) ↓ | RapidOCR ONNX (CPU) ↓ |
| :--- | :---: | ---: | ---: | ---: | ---: |
| `en` | 4 | 450 | `3.78%`‡ | `8.00%`‡ | **`3.33%`**‡ |
| `ja` | 10 | 445 | **`1.12%`** | `96.18%` | `72.13%` |
| `ko` | 5 | 222 | **`2.25%`** | `17.57%` | `N/A (no Korean dictionary)` |
| `zh-TW` | 5 | 163 | **`0.00%`** | `25.77%` | `15.95%`† |

† `RapidOCR ONNX (ch_PP-OCRv4)` ships a Simplified-Chinese character dictionary; on `zh-TW` (5 plates, 163 chars), 7 Simplified/Traditional variants + 1 pronoun variant (`牠→它`) account for 8 of its 26 character edits (e.g., `處→处`, `隨→随`).
‡ **English `--keep-whitespace` (`strip_whitespace=False`, 521 chars) sensitivity**: **MangaTranslate `3.26%` (`17/521`)** < EasyOCR `6.91%` (`36/521`) < RapidOCR `7.87%` (`41/521`), because RapidOCR drops 26 inter-word spaces (17 on `bench_26`–`28` + 9 on `hard_12`) and reverses curved `WHOOSH!!` into `iHSOOHM`.

Key empirical takeaways:
- **Horizontal Comics vs. Vertical CJK Manga**: Under default `strip_whitespace=True`, `RapidOCR ONNX` achieves `3.33%` English Micro CER (`0.00%` CER on `bench_26`, `bench_27`, and `bench_28`) and `EasyOCR` achieves `8.00%`; when English inter-word spacing is preserved (`--keep-whitespace`), **MangaTranslate leads at `3.26%` (`17/521`) vs. EasyOCR `6.91%` (`36/521`) vs. RapidOCR `7.87%` (`41/521`)**. Vertical Japanese (`72.13%–96.18%` vs. `1.12%`) and borderless SFX (`10%–53.57%` vs. `100.00%`) remain the decisive failure frontier.
- **Detector Bottleneck in Hybrid Japanese Pipelines**: With RTL vertical column clustering, `RapidOCR + manga-ocr` achieves **`100.00% (n=10/10)` reading-order accuracy** and `31.01%` Micro CER on JA-10, isolating missed borderless SFX (`20.00%` recall) as its dominant error source.
- **SFX Omission Cost**: Even with perfect speech-bubble recognition (synthetic bubble-only ablation), omitting out-of-bubble SFX incurs an **11.02% corpus Micro CER** penalty (`141/1280` missing characters).

## Annotation Scope Policy (Diegetic / Background Props Exclusion)

Manga-OCR-Bench evaluates **translatable narrative text** — speech bubbles, narration boxes, handwritten marginalia, and narrative sound effects (SFX) — and explicitly **excludes non-narrative diegetic background props** that a comic translator would normally leave untouched:

- Excluded background props include the stadium scoreboard numerals on `bench_15_sports_final_shot_ja` (`0:03`, `78`, `79`), cockpit telemetry readouts on `bench_17_mecha_cockpit_alert_ja`, and decorative background neon signage on `bench_13_cyber_alley_neon_ja`.
- **Baseline Transparency**: Because general-purpose OCR detectors do not distinguish narrative text from background props, `RapidOCR` emits **8 extra characters** (`78-19`, `003`) and `RapidOCR + manga-ocr` emits **6 extra characters** (`．．．` / `．．．`) on the `bench_15` stadium scoreboard.
- **Region Granularity Note (`bench_02_magic_tower_manhwa`)**: Manga-OCR-Bench records **4 semantic regions** on `bench_02` (merging the split SFX `"콰아앙!"` into one reading-order unit), whereas the separate 5-plate localization export-codec pilot annotates **5 spatial blocks** (`"콰"` and `"아앙!"` flanking the character on opposite sides of the panel).

## Scope, Fairness & Limitations

To keep benchmark interpretation scientifically honest, please note the following boundaries:

1. **Exact Plate Provenance (`21` AI-Illustrated + `3` Programmatic Stress Plates)**: The 24 single-page plates (`mean 4.54 regions/page`, `109` total regions, `CC0-1.0`) comprise **21 AI-illustrated comic plates** (`dataset/images/*.png`, `generation_method="ai_illustrated_plate"`) and **3 programmatic Pillow geometric stress-test plates** (`hard_09`, `hard_11`, `hard_12` in `dataset/images/*.jpg`, `generation_method="programmatic_stress_plate"`). The separate 5-plate lossless PNG-vs-JPEG export-codec audit was conducted on **5 overlapping seed plates** (`bench_01`, `bench_02`, `bench_04`, `bench_05`, `bench_06`; `5/24` artwork overlap, with distinct SHA-256 checksums due to JPEG vs. EXIF-stripped PNG encoding).
2. **Excluded Layouts**: v3.2.1 intentionally focuses on single-page bubble, vertical/horizontal text, screentone, and SFX recognition; it does **not** include two-page cross-gutter spreads or dense Japanese furigana/ruby glosses (`furigana_ruby`, `overlapping_bubbles`, and `cross_gutter_bleed` are retained in `ground_truth.schema.json` only as reserved enum values for planned future expansion, and `borderless_sfx` is used on `bench_04` to mark borderless white-outlined narration).
3. **Production Cloud API vs. Local Open-Source CPU Baselines**: `MangaTranslate Production API v3` is a commercial cloud multimodal pipeline (evaluated via live public HTTPS API), whereas `EasyOCR`, `RapidOCR`, and `RapidOCR + manga-ocr` are lightweight local CPU open-source engines. Default `RapidOCR (ch_PP-OCRv4)` lacks a Korean dictionary (scored strictly on its 19 supported plates via `--evaluated-only`) and uses a Simplified-Chinese character set (causing 7 S/T variants + 1 pronoun variant `牠→它` among 26 edits on `zh-TW`).
4. **Community Baselines Welcome**: We warmly welcome community pull requests adding reproducible scripts and raw prediction JSONLs for **open-source VLMs** (e.g., Qwen-VL / InternVL) and **comic-specific text detectors** (e.g., `comic-text-detector` + `manga-ocr`) under the exact same `manga-ocr-bench` NFKC scorer.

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

# 3. Re-score full 24-plate predictions (MangaTranslate API v3 or EasyOCR)
manga-ocr-bench \
  --ground-truth dataset/ground_truth.jsonl \
  --predictions benchmarks/predictions/mangatranslate_api_v3.jsonl \
  --report-json reports/eval_report.json \
  --report-md reports/eval_report.md

# 4. Re-score language-subset predictions (RapidOCR 19-plate non-KO / JA-10 manga-ocr)
manga-ocr-bench \
  --ground-truth dataset/ground_truth.jsonl \
  --predictions benchmarks/predictions/rapidocr_onnxruntime.jsonl \
  --evaluated-only

manga-ocr-bench \
  --ground-truth dataset/ground_truth.jsonl \
  --predictions benchmarks/predictions/rapidocr_det_manga_ocr_ja.jsonl \
  --evaluated-only

# 5. Independently reproduce MangaTranslate Production API v3 with your own API key
MANGA_API_KEY=<your-personal-key> python3 benchmarks/run_mangatranslate_api.py --evaluate

# 6. Independently reproduce local CPU open-source baselines (requires optional OCR deps)
python3 benchmarks/run_open_source_baselines.py
```

## Prediction File Format

Each line in `predictions.jsonl` must match [`schemas/predictions.schema.json`](schemas/predictions.schema.json) (accepting either `"regions"` or `"blocks"` via `oneOf`):

```json
{
  "sample_id": "bench_01_shadow_temple_sfx",
  "regions": [
    { "order": 1, "kind": "speech_bubble", "is_sfx": false, "text": "覚悟しろ！" },
    { "order": 2, "kind": "sfx", "is_sfx": true, "text": "ゴゴゴ" }
  ]
}
```

## Repository Layout

```text
manga-ocr-bench/
├── src/manga_ocr_bench/                     # PEP 621 installable Python package & CLI (`manga-ocr-bench`, MIT)
├── eval_ocr.py                              # Zero-dependency Unicode NFKC CLI evaluator (`--evaluated-only`, MIT)
├── dataset/                                 # CC0-1.0 Public Domain dataset
│   ├── ground_truth.jsonl                   # 24 plates, 109 human-verified text regions, 28 SFX regions (CC0-1.0)
│   ├── provenance.json                      # SHA-256 checksums, EXIF-free & copyright-free attestation
│   └── images/                              # 24 EXIF-stripped RGB single-page plates (21 PNG + 3 JPEG, CC0-1.0)
├── benchmarks/
│   ├── run_mangatranslate_api.py            # Zero-dep MIT script to reproduce Production API v3 via MANGA_API_KEY
│   ├── run_open_source_baselines.py         # Reproducible CPU runner (LTR/RTL spatial clustering, RapidOCR 19-plate scope)
│   ├── open_source_baselines.md             # Measured 4-engine benchmark report with RO denominators & SFX breakdown
│   ├── open_source_baselines.json           # Full per-sample, per-language & per-tag JSON metrics
│   └── predictions/                         # Raw prediction JSONLs for all 4 engines (direct re-scoring)
├── examples/
│   └── bubble_only_synthetic_demo.jsonl     # Synthetic bubble-only ablation fixture across all 24 plates
├── schemas/
│   ├── ground_truth.schema.json             # JSON Schema (2020-12) for CC0-1.0 ground truth
│   └── predictions.schema.json              # JSON Schema (2020-12) accepting `regions` or `blocks` (`oneOf`)
├── tests/
│   └── test_eval_ocr.py                     # Pytest suite covering CER, Kendall's tau, clustering, schema, SFX & baselines
├── HF_DATASET_CARD.md                       # Ready-to-upload Hugging Face Datasets card
├── CITATION.cff                             # CFF 1.2.0 citation metadata
├── pyproject.toml
└── LICENSE                                  # MIT License (code & scripts; dataset/ is CC0-1.0)
```

## Citation

If you use **Manga-OCR-Bench** in academic work, evaluation reports, or OCR pipeline benchmarks, please cite (aligned with [`CITATION.cff`](CITATION.cff)):

```bibtex
@dataset{mangatranslate_manga_ocr_bench_2026,
  title     = {Manga OCR Bench: Multilingual Single-Page Manga, Manhwa, Manhua & Borderless SFX Evaluation Benchmark},
  author    = {{MangaTranslate.com Engineering (Ficory LLC)}},
  year      = {2026},
  version   = {3.2.1},
  url       = {https://github.com/MangaTranslate/manga-ocr-bench},
  license   = {CC0-1.0 (dataset) / MIT (code)}
}
```

## Maintainer & Related Open-Source Resources

Maintained by **MangaTranslate ([mangatranslate.com](https://www.mangatranslate.com/))**, operated by **Ficory LLC**.

- **MCP Server & REST API v3 Starter Kit (MIT)**: [`MangaTranslate/mangatranslate-mcp`](https://github.com/MangaTranslate/mangatranslate-mcp)
- **Hugging Face Dataset**: [`MangaTranslate/manga-ocr-bench`](https://huggingface.co/datasets/MangaTranslate/manga-ocr-bench) ([`HF_DATASET_CARD.md`](HF_DATASET_CARD.md))
- **Licensing**: Code & scripts under [MIT License](LICENSE); dataset images & annotations (`dataset/`) under [CC0-1.0 Public Domain](https://creativecommons.org/publicdomain/zero/1.0/).
