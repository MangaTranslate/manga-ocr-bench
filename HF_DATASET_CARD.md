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

# Dataset Card for Manga-OCR-Bench (v3.3.0)

## Dataset Summary

**Manga-OCR-Bench** is a compact, copyright-free multilingual single-page evaluation dataset for manga, manhwa, manhua, and comic OCR pipelines, curated by **MangaTranslate.com ([mangatranslate.com](https://www.mangatranslate.com/)) / Ficory LLC**.

- **Dual License**: The **24 benchmark images and manually verified annotations (`dataset/`)** are dedicated to the Public Domain under **CC0-1.0**; the accompanying **evaluator CLI and benchmark scripts** are released under the **MIT License**.
- **Normalization**: All character error rate (CER) and block-matching metrics use deterministic Unicode **`NFKC`** normalization (whitespace stripped, punctuation preserved by default).

v3.3.0 comprises **24 EXIF-stripped RGB single-page CC0-1.0 core plates** — **21 AI-illustrated comic plates (PNG)** + **3 programmatic Pillow geometric stress-test plates (`hard_09`, `hard_11`, `hard_12`, JPEG)** — (**109 manually verified text regions**, mean **4.54 regions/page**, **1,280 Unicode NFKC-normalized reference characters**, **28 out-of-bubble / stylized SFX regions**) across **4 languages** (`ja` × 10, `ko` × 5, `zh-TW` × 5, `en` × 4) and **12 challenge dimensions**, PLUS a **6-page Public-Domain (`PD-US-not-renewed`) Golden Age scanned comic ecological-validity supplement** (`dataset/pd_scanned_supplement/`, 1941–1953, **57 regions, 3 borderless SFX, 2,979 stripped / 3,533 keep-whitespace chars**):

- `vertical_jp`: Right-to-left vertical Japanese speech bubbles and narrations
- `screentone_overlap`: Dense monochrome halftones, rain streaks, speedlines, and dark ink backgrounds behind text
- `lowres_noisy_scan`: Lower-resolution aged scan with paper yellowing, skew, dual-grid moiré, and JPEG noise
- `borderless_sfx`, `gradient_translucent_sfx` & `curved_sfx`: Stylized diagonal, vertical, translucent gradient, and curved arc SFX
- `handwritten_margin`: Angled handwritten sticky notes and margin scrawls
- `brush_calligraphy`: Sumi brush calligraphy and martial-arts titles over speedlines/ink wash
- `full_color_manhwa`: Vertical full-color Korean webtoon strips with translucent narration boxes
- `traditional_zh_manhua` & `traditional_zh_vertical`: Full-color Traditional Chinese wuxia/xianxia/sci-fi manhua (both horizontal LTR and classical vertical RTL layouts)
- `western_comic_italic`: Full-color LTR Western comics with italic narration boxes and Ben-Day halftones

## Supported Tasks, Metrics & 6-Engine Measured Benchmarks (v3.3.0)

The companion zero-dependency evaluator [`eval_ocr.py`](https://github.com/MangaTranslate/manga-ocr-bench/blob/main/eval_ocr.py) (`manga-ocr-bench` CLI, Unicode **NFKC**, `--evaluated-only` for language-subset runs) evaluates:

- **Micro & Macro Character Error Rate (CER)** via exact Levenshtein edit distance (with per-tag and per-language breakdowns)
- **Reading-Order Pairwise Accuracy & Kendall's $\tau$** over 1-to-1 matched text regions, always reporting exact matched-page denominators `(n=matched/evaluated)`
- **SFX Text-Recovery Recall** (whether ground-truth SFX text is recovered at block CER $\le 0.50$, plus strict `is_sfx` type classification recall, precision, and matched SFX Micro CER when role tags are emitted)

Directly measured 6-engine core results (`benchmarks/predictions/*.jsonl` and `benchmarks/open_source_baselines.{md,json}`):

- **MangaTranslate Production API v3 (Document v5, live public cloud API)** — 24/24 plates: Micro CER `2.11%` (`27/1280`), Macro CER `1.34%`, Reading Order `99.53% (n=24/24)` ($\tau = 0.9977$), **SFX Text-Recovery Recall `100.00%` (`28/28`)** (strict `is_sfx` recall `75.00%`, precision `84.00%`, matched SFX Micro CER `10.64%`); JA-10 Micro CER `1.12%` (`5/445`); per-language: `en 3.78%` (`3.26%` `--keep-whitespace`) / `ja 1.12%` / `ko 2.25%` / `zh-TW 0.00%`.
- **`Qwen/Qwen2.5-VL-7B-Instruct` (open-weights 7B VLM, Tesla T4 GPU, `LLM.int8()` + `fp32` visual tower)** — 24/24 plates: Micro CER `13.98%` (`179/1280`), Macro CER `13.29%`, Reading Order `93.63% (n=24/24)` ($\tau = 0.8973$), **SFX Text-Recovery Recall `92.86%` (`26/28`)** (strict `is_sfx` recall `89.29%`, precision `96.15%`, F1 `92.59%`, matched SFX CER `8.21%`); per-language: `ko 1.35%` / `en 6.22%` (`5.37%` `--keep-whitespace`) / `zh-TW 10.43%` (`0.00%` on 4 horizontal, `53.12%` on vertical `bench_24`) / `ja 29.44%`.
- **`comic-text-detector` + `manga-ocr` (`v0.1.16`, Tesla T4 GPU)** — JA-10 subset (`--evaluated-only`): Micro CER `14.38%` (`64/445`), Macro CER `15.82%`, Reading Order `98.28% (n=10/10)` ($\tau = 0.9905$), SFX Text-Recovery Recall `20.00%` (`2/10`).
- **RapidOCR Detector + `manga-ocr` Recognizer (`v0.1.16`, local CPU)** — JA-10 subset (`--evaluated-only`): Micro CER `31.01%` (`138/445`), Macro CER `30.82%`, Reading Order `100.00% (n=10/10)` ($\tau = 1.0000$), SFX Text-Recovery Recall `20.00%` (`2/10`).
- **RapidOCR ONNX (`PP-OCRv4`, `v1.4.4`, local CPU)** — 19/19 supported plates (`--evaluated-only`, no Korean dictionary): Micro CER `34.22%` (`362/1058`), Macro CER `42.92%`, Reading Order `100.00% (n=9/19)`, SFX Text-Recovery Recall `38.10%` (`8/21`); per-language: `en 3.33%` (`7.87%` `--keep-whitespace`) / `ja 72.13%` / `zh-TW 15.95%`.
- **EasyOCR (`CRAFT + per-lang CRNN`, `v1.7.2`, local CPU)** — 24/24 plates: Micro CER `42.58%` (`545/1280`), Macro CER `50.34%`, Reading Order `99.08% (n=13/24)`, SFX Text-Recovery Recall `53.57%` (`15/28`); per-language: `en 8.00%` (`6.91%` `--keep-whitespace`) / `ja 96.18%` / `ko 17.57%` / `zh-TW 25.77%`.

### Ecological-Validity Supplement (`dataset/pd_scanned_supplement/` — 6 Real 1941–1953 Public-Domain Golden Age Scans)

- **6 real `PD-US-not-renewed` archival halftone scans** (`57` regions, `3` borderless SFX, `2,979` stripped / `3,533` keep-whitespace chars): **`Qwen2.5-VL-7B-Instruct` (`max_new_tokens=2048`)** `8.32%` strip-ws / `9.51%` keep-ws (`SFX 3/3`), **MangaTranslate API v3** `13.02%` / `13.42%` (`SFX 2/3`), **RapidOCR ONNX** `22.26%` / `28.28%` (`SFX 3/3`), **EasyOCR** `54.35%` / `50.98%` (`SFX 1/3`). All 4 engines follow geometric top-to-bottom order on `pd_04` (*Mysta*) (`~54%` CER vs. narrative-first GT); full provenance in `dataset/pd_scanned_supplement/provenance_pd_scanned.json`.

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
  version   = {3.3.0},
  url       = {https://github.com/MangaTranslate/manga-ocr-bench},
  license   = {CC0-1.0 (dataset) / MIT (code)}
}
```
