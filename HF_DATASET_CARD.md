---
license: mit
task_categories:
  - image-to-text
language:
  - ja
  - ko
tags:
  - ocr
  - manga
  - comic
  - manhwa
  - benchmark
  - vertical-text
  - screentone
  - sfx
  - reading-order
pretty_name: Manga-OCR-Bench
size_categories:
  - n<1K
---

# Dataset Card for Manga-OCR-Bench

## Dataset Summary

**Manga-OCR-Bench** is a compact, copyright-free evaluation dataset for Japanese manga and Korean manhwa OCR pipelines, curated by **MangaTranslate ([mangatranslate.com](https://www.mangatranslate.com/)) / Ficory LLC** under the **MIT License**.

It comprises **6 high-difficulty EXIF-stripped RGB PNG plates** (**40 manually verified text regions**, **527 normalized reference characters**, **9 out-of-bubble / stylized SFX regions**) specifically designed to stress-test:

- `vertical_jp`: Right-to-left vertical Japanese speech bubbles and narrations
- `screentone_overlap`: Dense monochrome halftones, dark ink backgrounds, and intricate line art behind text
- `borderless_sfx`: Stylized diagonal, vertical, and gradient sound effects outside speech bubbles
- `handwritten_margin`: Angled handwritten sticky notes and margin scrawls
- `brush_calligraphy`: Sumi brush calligraphy overlaid on dense action speedlines
- `full_color_manhwa`: Vertical full-color Korean webtoon strips with translucent narration boxes

## Supported Tasks and Metrics

The companion zero-dependency evaluator [`eval_ocr.py`](https://github.com/MangaTranslate/manga-ocr-bench/blob/main/eval_ocr.py) evaluates:

- **Micro & Macro Character Error Rate (CER)** via exact Levenshtein edit distance (with per-tag and per-language breakdowns)
- **Reading-Order Pairwise Accuracy & Kendall's $\tau$** over 1-to-1 matched text regions
- **Out-of-Bubble / Borderless SFX Recall, Precision, and Matched SFX CER**

## Dataset Structure

Each line in `dataset/ground_truth.jsonl` contains:

- `sample_id`: Unique plate identifier (`bench_01_shadow_temple_sfx` .. `bench_06_moon_shadow_brush`)
- `image_path` & `image_sha256`: Relative PNG path and SHA-256 integrity hash
- `width`, `height`: Pixel dimensions (`864×1152`, `756×1344`, `1600×1200`)
- `language`: `"ja"` (5 plates, 486 ref chars) or `"ko"` (1 plate, 41 ref chars)
- `reading_direction`: `"rtl_vertical"` or `"ltr_top_to_bottom"`
- `difficulty_tags`: Non-empty list from the 6 standardized challenge tags
- `regions`: Ordered list of ground-truth regions (`region_id`, `order`, `panel`, `kind`, `is_sfx`, `orientation`, `tags`, `text`)
- `full_text_ordered`: Concatenated ground-truth text in canonical reading order

## Provenance, Copyright & Privacy

- **Copyright-Free**: All 6 plates are original test artwork owned and curated by Ficory LLC and released under the MIT License.
- **Zero PII & Zero EXIF**: Every PNG plate has been stripped of EXIF metadata and visually audited to confirm fictional artwork only (no real persons, no personal contact details, no third-party watermarks).

## Citation

```bibtex
@dataset{mangatranslate_manga_ocr_bench_2026,
  title     = {Manga-OCR-Bench: An Open Copyright-Free Benchmark for Vertical Manga, Screentone, Borderless SFX, and Reading-Order OCR},
  author    = {{MangaTranslate Engineering} and {Ficory LLC}},
  year      = {2026},
  url       = {https://github.com/MangaTranslate/manga-ocr-bench},
  license   = {MIT}
}
```
