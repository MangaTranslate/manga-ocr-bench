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
  - furigana
  - screentone
  - sfx
  - reading-order
pretty_name: Manga-OCR-Bench
size_categories:
  - n<1K
---

# Dataset Card for Manga-OCR-Bench (v2.0)

## Dataset Summary

**Manga-OCR-Bench** is a compact, copyright-free multilingual evaluation dataset for manga, manhwa, manhua, and comic OCR pipelines, curated by **MangaTranslate.com ([mangatranslate.com](https://www.mangatranslate.com/)) / Ficory LLC** under the **MIT License**.

v2.0 comprises **12 high-difficulty EXIF-stripped RGB test plates** (**82 manually verified text regions**, **1,153 normalized reference characters**, **18 out-of-bubble / stylized SFX regions**) across **4 languages** (`ja` × 8, `ko` × 2, `zh-TW` × 1, `en` × 1) and **14 challenge dimensions**:

- `vertical_jp`: Right-to-left vertical Japanese speech bubbles and narrations
- `furigana_ruby`: Dense ruby/furigana annotations beside vertical kanji
- `overlapping_bubbles` & `cross_gutter_bleed`: Figure-eight joined twin bubbles and dialogue/SFX crossing panel gutters
- `screentone_overlap`: Dense monochrome halftones, dark ink backgrounds, and intricate line art behind text
- `lowres_noisy_scan`: Lower-resolution aged scan with paper yellowing, skew, dual-grid moiré, and JPEG noise
- `borderless_sfx`, `gradient_translucent_sfx` & `curved_sfx`: Stylized diagonal, vertical, translucent gradient, and curved arc SFX
- `handwritten_margin`: Angled handwritten sticky notes and margin scrawls
- `brush_calligraphy`: Sumi brush calligraphy and martial-arts titles over speedlines/ink wash
- `full_color_manhwa`: Vertical full-color Korean webtoon strips with translucent narration boxes
- `traditional_zh_vertical`: Traditional Chinese classical wuxia vertical serif layouts
- `western_comic_italic`: Full-color LTR Western comics with italic narration boxes and Ben-Day halftones

## Supported Tasks, Metrics & Open-Source Baselines

The companion zero-dependency evaluator [`eval_ocr.py`](https://github.com/MangaTranslate/manga-ocr-bench/blob/main/eval_ocr.py) (`manga-ocr-bench` CLI) evaluates:

- **Micro & Macro Character Error Rate (CER)** via exact Levenshtein edit distance (with per-tag and per-language breakdowns)
- **Reading-Order Pairwise Accuracy & Kendall's $\tau$** over 1-to-1 matched text regions
- **Out-of-Bubble / Borderless SFX Recall, Precision, and Matched SFX CER**

Directly measured CPU open-source baselines (raw predictions and scripts in `benchmarks/`):
- **RapidOCR ONNX (PP-OCRv4, v1.4.4)** — 12-plate Micro CER `70.08%`, SFX Recall `22.22%` (`4/18`)
- **EasyOCR (CRAFT + per-lang CRNN, v1.7.2)** — 12-plate Micro CER `76.41%`, SFX Recall `38.89%` (`7/18`)
- **RapidOCR Detector + `manga-ocr` Recognizer (v0.1.16)** — JA-8 Micro CER `53.97%` (Macro CER `37.57%`), SFX Recall `20.00%` (`2/10`)

## Dataset Structure

Each line in `dataset/ground_truth.jsonl` contains:

- `sample_id`: Unique plate identifier (`bench_01_*` .. `bench_06_*`, `hard_07_*` .. `hard_12_*`)
- `image_path` & `image_sha256`: Relative image path (`images/*.png` / `images/*.jpg`) and SHA-256 integrity hash
- `width`, `height`: Pixel dimensions
- `language`: `"ja"` (8 plates), `"ko"` (2 plates), `"zh-TW"` (1 plate), or `"en"` (1 plate)
- `reading_direction`: `"rtl_vertical"` or `"ltr_top_to_bottom"`
- `difficulty_tags`: Non-empty list from the 14 standardized challenge tags
- `regions`: Ordered list of ground-truth regions (`region_id`, `order`, `panel`, `kind`, `is_sfx`, `orientation`, `tags`, `text`)
- `full_text_ordered`: Concatenated ground-truth text in canonical reading order

## Provenance, Copyright & Privacy

- **Copyright-Free**: All 12 plates are original test artwork owned and curated by Ficory LLC and released under the MIT License.
- **Zero PII & Zero EXIF**: Every plate has been stripped of EXIF metadata and visually audited to confirm fictional artwork only (no real persons, no personal contact details, no third-party watermarks).

## Citation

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
