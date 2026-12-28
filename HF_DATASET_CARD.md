---
license: cc0-1.0
task_categories:
  - image-to-text
language:
  - ja
  - ko
  - zh
  - en
tags:
  - ocr
  - manga
  - comic
  - manhwa
  - manhua
  - benchmark
  - vertical-text
  - screentone
  - sfx
  - reading-order
pretty_name: Manga-OCR-Bench
size_categories:
  - n<1K
---

# Dataset Card for Manga-OCR-Bench (v3.2.1)

## Dataset Summary

**Manga-OCR-Bench** is a compact, copyright-free multilingual single-page evaluation dataset for manga, manhwa, manhua, and comic OCR pipelines, curated by **MangaTranslate.com ([mangatranslate.com](https://www.mangatranslate.com/)) / Ficory LLC**.

- **Dual License**: The **24 benchmark images and manually verified annotations (`dataset/`)** are dedicated to the Public Domain under **CC0-1.0**; the accompanying **evaluator CLI and benchmark scripts** are released under the **MIT License**.
- **Normalization**: All character error rate (CER) and block-matching metrics use deterministic Unicode **`NFKC`** normalization (whitespace stripped, punctuation preserved by default).

v3.2.1 comprises **24 EXIF-stripped RGB single-page plates** — **21 AI-illustrated comic plates (PNG)** + **3 programmatic Pillow geometric stress-test plates (`hard_09`, `hard_11`, `hard_12`, JPEG)** — (**109 manually verified text regions**, mean **4.54 regions/page**, **1,280 Unicode NFKC-normalized reference characters**, **28 out-of-bubble / stylized SFX regions**) across **4 languages** (`ja` × 10, `ko` × 5, `zh-TW` × 5, `en` × 4) and **12 challenge dimensions**:

- `vertical_jp`: Right-to-left vertical Japanese speech bubbles and narrations
- `screentone_overlap`: Dense monochrome halftones, rain streaks, speedlines, and dark ink backgrounds behind text
- `lowres_noisy_scan`: Lower-resolution aged scan with paper yellowing, skew, dual-grid moiré, and JPEG noise
- `borderless_sfx`, `gradient_translucent_sfx` & `curved_sfx`: Stylized diagonal, vertical, translucent gradient, and curved arc SFX
- `handwritten_margin`: Angled handwritten sticky notes and margin scrawls
- `brush_calligraphy`: Sumi brush calligraphy and martial-arts titles over speedlines/ink wash
- `full_color_manhwa`: Vertical full-color Korean webtoon strips with translucent narration boxes
- `traditional_zh_manhua` & `traditional_zh_vertical`: Full-color Traditional Chinese wuxia/xianxia/sci-fi manhua (both horizontal LTR and classical vertical RTL layouts)
- `western_comic_italic`: Full-color LTR Western comics with italic narration boxes and Ben-Day halftones

## Supported Tasks, Metrics & 4-Engine Measured Benchmarks (v3.2.1)

The companion zero-dependency evaluator [`eval_ocr.py`](https://github.com/MangaTranslate/manga-ocr-bench/blob/main/eval_ocr.py) (`manga-ocr-bench` CLI, Unicode **NFKC**, `--evaluated-only` for language-subset runs) evaluates:

- **Micro & Macro Character Error Rate (CER)** via exact Levenshtein edit distance (with per-tag and per-language breakdowns)
- **Reading-Order Pairwise Accuracy & Kendall's $\tau$** over 1-to-1 matched text regions, always reporting exact matched-page denominators `(n=matched/evaluated)`
- **SFX Text-Recovery Recall** (whether ground-truth SFX text is recovered at block CER $\le 0.50$, plus strict `is_sfx` type classification recall, precision, and matched SFX Micro CER when role tags are emitted)

Directly measured 4-engine results (`benchmarks/predictions/*.jsonl` and `benchmarks/open_source_baselines.{md,json}`, with overlap-aware LTR/RTL spatial bubble clustering on open-source runs):

- **MangaTranslate Production API v3 (Document v5, live public cloud API)** — 24/24 plates: Micro CER `2.11%` (`27/1280`; a single order swap on `hard_12` accounts for `16/27` edits), Macro CER `1.34%`, Reading Order `99.53% (n=24/24)` ($\tau = 0.9977$), **SFX Text-Recovery Recall `100.00%` (`28/28`; `4/28` are `CER=0.500` boundary matches on `bench_01/05/17/20`)** (strict `is_sfx` type classification recall `75.00%` `21/28`, `is_sfx` precision `84.00%` `21/25` where the 4 unmatched items are split-SFX fragments rather than dialogue false positives, matched SFX Micro CER `10.64%`); JA-10 Micro CER `1.12%` (`5/445`), SFX Text-Recovery Recall `100.00%` (`10/10`); per-language Micro CER: `en 3.78%` (`3.26%` with `--keep-whitespace`) / `ja 1.12%` / `ko 2.25%` / `zh-TW 0.00%`. Reproducible via `MANGA_API_KEY=<your-key> python3 benchmarks/run_mangatranslate_api.py`.
- **EasyOCR (CRAFT + per-lang CRNN, v1.7.2, local CPU)** — 24/24 plates: Micro CER `42.58%` (`545/1280`), Macro CER `50.34%`, Reading Order `99.08% (n=13/24)` ($\tau = 0.9957$), SFX Text-Recovery Recall `53.57%` (`15/28`); per-language: `en 8.00%` (`6.91%` with `--keep-whitespace`) / `ja 96.18%` / `ko 17.57%` / `zh-TW 25.77%`.
- **RapidOCR ONNX (PP-OCRv4, v1.4.4, local CPU)** — 19/19 supported plates (`--evaluated-only`; `ja` + `zh-TW` + `en`; Korean `ko` reported as `N/A (no Korean dictionary)`): Micro CER `34.22%` (`362/1058`), Macro CER `42.92%`, Reading Order `100.00% (n=9/19)` ($\tau = 1.0000$), SFX Text-Recovery Recall `38.10%` (`8/21`); per-language: `en 3.33%` (`0.00%` on `bench_26/27/28`; `7.87%` with `--keep-whitespace` due to 26 dropped inter-word spaces — 17 on `bench_26`–`28` + 9 on `hard_12` — and reversed `WHOOSH!!` → `iHSOOHM`) / `ja 72.13%` / `zh-TW 15.95%` (Simplified-Chinese `ch_PP-OCRv4` dictionary causes 7 S/T variants + 1 pronoun variant `牠→它` among 26 edits).
- **RapidOCR Detector + `manga-ocr` Recognizer (v0.1.16, local CPU)** — JA-10 subset (`--evaluated-only`): Micro CER `31.01%` (`138/445`), Macro CER `30.82%`, Reading Order `100.00% (n=10/10)` ($\tau = 1.0000$), SFX Text-Recovery Recall `20.00%` (`2/10`).

## Annotation Scope Policy (Diegetic / Background Props Exclusion)

- Manga-OCR-Bench evaluates **translatable narrative text** (speech bubbles, narration boxes, handwritten marginalia, narrative SFX) and excludes non-narrative background props (`bench_15` stadium scoreboard `0:03`/`78`/`79`, `bench_17` cockpit telemetry, `bench_13` decorative neon). On the `bench_15` scoreboard, `RapidOCR` emits `8` extra chars (`78-19`, `003`) and `RapidOCR + manga-ocr` emits `6` extra chars (`．．．`/`．．．`).
- **Region Granularity (`bench_02_magic_tower_manhwa`)**: Annotated as **4 merged regions** (`"콰아앙!"`) here vs. **5 spatial blocks** (`"콰"` + `"아앙!"` flanking the character) in the separate 5-plate localization pilot.

## Scope, Fairness & Limitations

- **Exact Corpus Composition**: **21 AI-illustrated comic plates (PNG, `generation_method="ai_illustrated_plate"`)** + **3 programmatic Pillow geometric stress-test plates (`hard_09`, `hard_11`, `hard_12`, JPEG, `generation_method="programmatic_stress_plate"`)** (mean `4.54` regions/page) created specifically for clean CC0-1.0 redistribution. The separate 5-plate lossless PNG-vs-JPEG export-codec audit was conducted on **5 overlapping seed plates** (`bench_01`, `bench_02`, `bench_04`, `bench_05`, `bench_06`; `5/24` artwork overlap, with distinct SHA-256 hashes due to JPEG vs. EXIF-stripped PNG encoding).
- **Excluded Layouts**: Does not include double-page cross-gutter spreads or Japanese furigana/ruby gloss annotations.
- **Model Class Transparency**: `MangaTranslate API v3` is a production cloud multimodal API, whereas `EasyOCR`, `RapidOCR`, and `RapidOCR + manga-ocr` are lightweight local CPU baselines. Community PRs adding open-source VLMs (e.g., Qwen-VL) and comic-specific text detectors (`comic-text-detector`) are welcome on GitHub.

## Dataset Structure

Each line in `dataset/ground_truth.jsonl` contains:

- `sample_id`: Unique plate identifier (`bench_01_*`, `bench_02_*`, `bench_04_*`–`bench_06_*`, `hard_09_*`, `hard_11_*`, `hard_12_*`, `bench_13_*`–`bench_28_*`)
- `image_path` & `image_sha256`: Relative image path (`images/*.png` / `images/*.jpg`) and SHA-256 integrity hash
- `width`, `height`: Pixel dimensions
- `language`: `"ja"` (10 plates), `"ko"` (5 plates), `"zh-TW"` (5 plates), or `"en"` (4 plates)
- `reading_direction`: `"rtl_vertical"` or `"ltr_top_to_bottom"`
- `generation_method`: `"ai_illustrated_plate"` (21 PNG plates) or `"programmatic_stress_plate"` (3 Pillow geometric JPEG plates: `hard_09`, `hard_11`, `hard_12`)
- `difficulty_tags`: Non-empty list from the 12 standardized challenge tags
- `license`: `"CC0-1.0"`
- `regions`: Ordered list of ground-truth regions (`region_id`, `order`, `panel`, `kind`, `is_sfx`, `orientation`, `tags`, `text`)
- `full_text_ordered`: Concatenated ground-truth text in canonical reading order

## Provenance, Copyright & Privacy

- **Copyright-Free (`CC0-1.0`)**: All 24 plates are original synthetic test artwork owned and curated by Ficory LLC and dedicated to the Public Domain under CC0-1.0.
- **Zero PII & Zero EXIF**: Every plate has been stripped of EXIF metadata and visually audited to confirm fictional artwork only (no real persons, no personal contact details, no third-party watermarks).

## Citation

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
