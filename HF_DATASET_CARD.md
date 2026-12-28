---
license: mit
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

# Dataset Card for Manga-OCR-Bench (v3.0)

## Dataset Summary

**Manga-OCR-Bench** is a compact, copyright-free multilingual single-page evaluation dataset for manga, manhwa, manhua, and comic OCR pipelines, curated by **MangaTranslate.com ([mangatranslate.com](https://www.mangatranslate.com/)) / Ficory LLC** under the **MIT License**.

v3.0 comprises **24 high-difficulty EXIF-stripped RGB single-page plates** (**109 manually verified text regions**, **1,280 normalized reference characters**, **28 out-of-bubble / stylized SFX regions**) across **4 languages** (`ja` × 10, `ko` × 5, `zh-TW` × 5, `en` × 4) and **12 challenge dimensions**:

- `vertical_jp`: Right-to-left vertical Japanese speech bubbles and narrations
- `screentone_overlap`: Dense monochrome halftones, rain streaks, speedlines, and dark ink backgrounds behind text
- `lowres_noisy_scan`: Lower-resolution aged scan with paper yellowing, skew, dual-grid moiré, and JPEG noise
- `borderless_sfx`, `gradient_translucent_sfx` & `curved_sfx`: Stylized diagonal, vertical, translucent gradient, and curved arc SFX
- `handwritten_margin`: Angled handwritten sticky notes and margin scrawls
- `brush_calligraphy`: Sumi brush calligraphy and martial-arts titles over speedlines/ink wash
- `full_color_manhwa`: Vertical full-color Korean webtoon strips with translucent narration boxes
- `traditional_zh_manhua` & `traditional_zh_vertical`: Full-color Traditional Chinese wuxia/xianxia/sci-fi manhua (both horizontal LTR and classical vertical RTL layouts)
- `western_comic_italic`: Full-color LTR Western comics with italic narration boxes and Ben-Day halftones

> **Scope Note**: This benchmark specifically targets single-page multilingual bubbles, borderless/stylized SFX, vertical/screentone manga, full-color Korean manhwa, Traditional Chinese manhua, and Western comic pages.

## Supported Tasks, Metrics & 4-Engine Measured Benchmarks

The companion zero-dependency evaluator [`eval_ocr.py`](https://github.com/MangaTranslate/manga-ocr-bench/blob/main/eval_ocr.py) (`manga-ocr-bench` CLI) evaluates:

- **Micro & Macro Character Error Rate (CER)** via exact Levenshtein edit distance (with per-tag and per-language breakdowns)
- **Reading-Order Pairwise Accuracy & Kendall's $\tau$** over 1-to-1 matched text regions
- **Out-of-Bubble / Borderless SFX Recall, Precision, and Matched SFX CER**

Directly measured 4-engine results on all 24 plates (`benchmarks/predictions/*.jsonl` and `benchmarks/open_source_baselines.{md,json}`):

- **MangaTranslate Production API v3 (Document v5, public HTTPS API)** — 24-plate Micro CER `2.11%` (`27/1280`), Macro CER `1.34%`, Reading Order `99.53%` ($\tau = 0.9977$), SFX Recall `100.00%` (`28/28`); JA-10 Micro CER `1.12%` (`5/445`), SFX Recall `100.00%` (`10/10`); per-language Micro CER: `ja 1.12%` / `ko 2.25%` / `zh-TW 0.00%` / `en 3.78%`. Reproducible with `MANGA_API_KEY=<your-key> python3 benchmarks/run_mangatranslate_api.py`.
- **EasyOCR (CRAFT + per-lang CRNN, v1.7.2, local CPU)** — 24-plate Micro CER `57.50%` (`736/1280`), SFX Recall `53.57%` (`15/28`); JA-10 Micro CER `96.18%`.
- **RapidOCR ONNX (PP-OCRv4, v1.4.4, local CPU)** — 24-plate Micro CER `62.42%` (`799/1280`), SFX Recall `28.57%` (`8/28`); JA-10 Micro CER `73.03%`.
- **RapidOCR Detector + `manga-ocr` Recognizer (v0.1.16, local CPU)** — JA-10 Micro CER `33.71%` (`150/445`), Macro CER `33.75%`, Reading Order `96.30%` ($\tau = 0.9259$), SFX Recall `20.00%` (`2/10`).

## Dataset Structure

Each line in `dataset/ground_truth.jsonl` contains:

- `sample_id`: Unique plate identifier (`bench_01_*`, `bench_02_*`, `bench_04_*`–`bench_06_*`, `hard_09_*`, `hard_11_*`, `hard_12_*`, `bench_13_*`–`bench_28_*`)
- `image_path` & `image_sha256`: Relative image path (`images/*.png` / `images/*.jpg`) and SHA-256 integrity hash
- `width`, `height`: Pixel dimensions
- `language`: `"ja"` (10 plates), `"ko"` (5 plates), `"zh-TW"` (5 plates), or `"en"` (4 plates)
- `reading_direction`: `"rtl_vertical"` or `"ltr_top_to_bottom"`
- `difficulty_tags`: Non-empty list from the 12 standardized challenge tags
- `regions`: Ordered list of ground-truth regions (`region_id`, `order`, `panel`, `kind`, `is_sfx`, `orientation`, `tags`, `text`)
- `full_text_ordered`: Concatenated ground-truth text in canonical reading order

## Provenance, Copyright & Privacy

- **Copyright-Free**: All 24 plates are original test artwork owned and curated by Ficory LLC and released under the MIT License.
- **Zero PII & Zero EXIF**: Every plate has been stripped of EXIF metadata and visually audited to confirm fictional artwork only (no real persons, no personal contact details, no third-party watermarks).

## Citation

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
