# OCR Benchmark Results on Manga-OCR-Bench v3.2.1 (24 Single-Page Plates)

All numbers below were **directly executed** on the 24 copyright-free (`CC0-1.0`) single-page plates (`dataset/ground_truth.jsonl`, 109 regions, 1,280 Unicode **NFKC**-normalized reference characters, 28 out-of-bubble SFX regions) and scored with the identical `manga-ocr-bench` v3.2.1 evaluator. Open-source engines ran locally on deterministic CPU with overlap-aware spatial bubble clustering on both LTR and RTL layouts; **MangaTranslate Production API v3** ran against the live public `https://www.mangatranslate.com/api/v3/` endpoint (`Document v5` `text.source`) and is 100% independently reproducible via `benchmarks/run_mangatranslate_api.py`.

## Execution Environment & Package Versions

- **Timestamp (UTC)**: `2026-12-28T10:35:41Z`
- **Runtime**: Python `3.12.3` on `Linux x86_64`
- **Normalization**: `Unicode NFKC, whitespace stripped, punctuation preserved`
- **Open-Source Packages**: `rapidocr-onnxruntime==1.4.4`, `onnxruntime==1.32.0`, `easyocr==1.7.2`, `manga-ocr==0.1.16`, `torch==2.16.0+cpu`, `transformers==5.27.1`
- **Reproduce**:
  ```bash
  python3 benchmarks/run_open_source_baselines.py
  MANGA_API_KEY=<your-key> python3 benchmarks/run_mangatranslate_api.py
  # Full 24-plate engines (MangaTranslate API v3 / EasyOCR):
  manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --predictions benchmarks/predictions/mangatranslate_api_v3.jsonl
  # Language-subset engines (RapidOCR 19-plate non-KO / RapidOCR+manga-ocr JA-10):
  manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --predictions benchmarks/predictions/rapidocr_onnxruntime.jsonl --evaluated-only
  manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --predictions benchmarks/predictions/rapidocr_det_manga_ocr_ja.jsonl --evaluated-only
  ```

## 1. Multilingual Benchmark (`ja` × 10, `ko` × 5, `zh-TW` × 5, `en` × 4)

> **Fairness, SFX Metric & Denominator Note**: Reading-order metrics require ≥ 2 matched blocks on a page and always display their exact matched-page denominator `(n=matched/evaluated)`. **SFX Text-Recovery Recall** measures whether ground-truth SFX text is recovered (matched at block CER ≤ 0.50 regardless of predicted label). For `MangaTranslate API v3`, 4/28 SFX are `CER=0.500` boundary matches (`bench_01/05/17/20`); strict `is_sfx` type classification recall is **`75.00%` (21/28)**, `is_sfx` precision is **`84.00%` (21/25; the 4 unmatched `is_sfx` items are split-SFX fragments rather than dialogue false positives)**, matched SFX Micro CER is **`10.64%`**, and a single order swap on `hard_12` accounts for `16/27` of all MT edits. Default `RapidOCR ONNX (ch_PP-OCRv4)` does not ship a Korean Hangul dictionary and is evaluated strictly on its **19 supported plates** (`ja` + `zh-TW` + `en`, 1,058 ref chars, 21 SFX) using `--evaluated-only`.

| Engine | Type | Evaluated | Micro CER ↓ | Macro CER ↓ | Reading Order Acc ↑ | Kendall's τ ↑ | SFX Text-Recovery Recall ↑ |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| **MangaTranslate Production API v3 (Document v5)** | Production Cloud API | `24/24` | `2.11%` (27/1280) | `1.34%` | `99.53% (n=24/24)` | `0.9977 (n=24/24)` | `100.00%` (28/28) |
| **EasyOCR (CRAFT + per-lang CRNN, v1.7.2)** | Open-Source CPU | `24/24` | `42.58%` (545/1280) | `50.34%` | `99.08% (n=13/24)` | `0.9957 (n=13/24)` | `53.57%` (15/28) |
| **RapidOCR ONNX (PP-OCRv4, v1.4.4)** | Open-Source CPU | `19/19 (no KO)` | `34.22%` (362/1058) | `42.92%` | `100.00% (n=9/19)` | `1.0000 (n=9/19)` | `38.10%` (8/21) |

## 2. Japanese 10-Plate Subset (`ja` × 10, 445 Reference Chars, 10 SFX Regions)

Because `manga-ocr` (`kha-white/manga-ocr`) is a Japanese-specific VisionEncoderDecoder recognizer, we report all four pipelines side-by-side on the exact same 10 Japanese plates:

| Pipeline | Evaluated | Micro CER ↓ | Macro CER ↓ | Reading Order Acc ↑ | Kendall's τ ↑ | SFX Text-Recovery Recall ↑ |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| **MangaTranslate Production API v3 (Document v5)** | `10/10` | `1.12%` (5/445) | `1.26%` | `100.00% (n=10/10)` | `1.0000 (n=10/10)` | `100.00%` (10/10) |
| **RapidOCR Detector + manga-ocr Recognizer (v0.1.16)** | `10/10` | `31.01%` (138/445) | `30.82%` | `100.00% (n=10/10)` | `1.0000 (n=10/10)` | `20.00%` (2/10) |
| **RapidOCR ONNX (PP-OCRv4, v1.4.4)** | `10/10` | `72.13%` (321/445) | `72.81%` | `N/A (n=0/10)` | `N/A (n=0/10)` | `10.00%` (1/10) |
| **EasyOCR (CRAFT + per-lang CRNN, v1.7.2)** | `10/10` | `96.18%` (428/445) | `95.85%` | `N/A (n=0/10)` | `N/A (n=0/10)` | `10.00%` (1/10) |

## 3. Per-Language Micro CER Breakdown (All 24 Plates)

| Language | Plates | Ref Chars | MangaTranslate API v3 ↓ | EasyOCR (CPU) ↓ | RapidOCR ONNX (CPU) ↓ |
| :--- | :---: | ---: | ---: | ---: | ---: |
| `en` | 4 | 450 | `3.78%` | `8.00%` | **`3.33%`** |
| `ja` | 10 | 445 | **`1.12%`** | `96.18%` | `72.13%` |
| `ko` | 5 | 222 | **`2.25%`** | `17.57%` | `N/A (no Korean dictionary)` |
| `zh-tw` | 5 | 163 | **`0.00%`** | `25.77%` | `15.95%`† |

† `RapidOCR ONNX (ch_PP-OCRv4)` ships a Simplified-Chinese character dictionary; on `zh-TW` (5 plates, 163 chars), 7 Simplified/Traditional variants + 1 pronoun variant (`牠→它`) account for 8 of its 26 character edits (e.g., `處→处`, `隨→随`).
‡ **English `--keep-whitespace` (`strip_whitespace=False`, 521 chars) sensitivity**: **MangaTranslate `3.26%` (17/521)** < EasyOCR `6.91%` (36/521) < RapidOCR `7.87%` (41/521), because RapidOCR drops 26 inter-word spaces (17 on `bench_26`–`28` + 9 on `hard_12`) and reverses curved `WHOOSH!!` into `iHSOOHM`.

## 4. Key Empirical Takeaways

- **Horizontal Western Comics vs. Vertical CJK Manga**: Under default `strip_whitespace=True`, `RapidOCR ONNX` achieves `3.33%` EN Micro CER (`0.00%` on `bench_26/27/28`) and `EasyOCR` achieves `8.00%`; when English inter-word spaces are preserved (`--keep-whitespace`), **MangaTranslate leads at `3.26%` vs. EasyOCR `6.91%` vs. RapidOCR `7.87%`**. Vertical Japanese (`72.13%`–`96.18%`) and borderless stylized SFX remain the decisive domain gap.
- **Comic-Native Layout + Multimodal Pipeline**: Across all 24 plates (`JA`/`KO`/`ZH-TW`/`EN`), MangaTranslate Production API v3 achieves **2.11% Micro CER**, **99.53% (n=24/24) reading-order accuracy**, and **100.00% SFX Text-Recovery Recall (28/28)** (`is_sfx` classification recall `75.00%`, precision `84.00%`, matched SFX Micro CER `10.64%`).
- **Full Reproducibility & Open Community Baselines**: Code & scripts are MIT-licensed; the 24 original images and annotations are released under `CC0-1.0` (Public Domain). Community PRs adding open-source VLMs (e.g., Qwen-VL) and comic-specific detectors (`comic-text-detector`) are warmly welcomed.
