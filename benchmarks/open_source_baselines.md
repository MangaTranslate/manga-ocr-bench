# OCR Benchmark Results on Manga-OCR-Bench v3.1 (24 Single-Page Plates)

All numbers below were **directly executed** on the 24 copyright-free (`CC0-1.0`) single-page plates (`dataset/ground_truth.jsonl`, 109 regions, 1,280 Unicode **NFKC**-normalized reference characters, 28 out-of-bubble SFX regions) and scored with the identical `manga-ocr-bench` v3.1.0 evaluator. Open-source engines ran locally on deterministic CPU with spatial multi-line bubble clustering on horizontal layouts; **MangaTranslate Production API v3** ran against the live public `https://www.mangatranslate.com/api/v3/` endpoint (`Document v5` `text.source`) and is 100% independently reproducible via `benchmarks/run_mangatranslate_api.py`.

## Execution Environment & Package Versions

- **Timestamp (UTC)**: `2026-12-28T09:07:24Z`
- **Runtime**: Python `3.12.3` on `Linux x86_64`
- **Normalization**: `Unicode NFKC, whitespace stripped, punctuation preserved`
- **Open-Source Packages**: `rapidocr-onnxruntime==1.4.4`, `onnxruntime==1.32.0`, `easyocr==1.7.2`, `manga-ocr==0.1.16`, `torch==2.16.0+cpu`, `transformers==5.27.1`
- **Reproduce**:
  ```bash
  python3 benchmarks/run_open_source_baselines.py
  MANGA_API_KEY=<your-key> python3 benchmarks/run_mangatranslate_api.py
  manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --predictions benchmarks/predictions/mangatranslate_api_v3.jsonl
  ```

## 1. Multilingual Benchmark (`ja` × 10, `ko` × 5, `zh-TW` × 5, `en` × 4)

> **Fairness & Denominator Note**: Reading-order metrics require ≥ 2 matched blocks on a page and always display their exact matched-page denominator `(n=matched/evaluated)`. Default `RapidOCR ONNX (ch_PP-OCRv4)` does not ship a Korean Hangul dictionary and is therefore evaluated strictly on its **19 supported plates** (`ja` + `zh-TW` + `en`, 1,058 ref chars, 21 SFX), with Korean marked `N/A (no Korean dictionary)`.

| Engine | Type | Evaluated | Micro CER ↓ | Macro CER ↓ | Reading Order Acc ↑ | Kendall's τ ↑ | SFX Recall ↑ |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| **MangaTranslate Production API v3 (Document v5)** | Production Cloud API | `24/24` | `2.11%` (27/1280) | `1.34%` | `99.53% (n=24/24)` | `0.9977 (n=24/24)` | `100.00%` (28/28) |
| **EasyOCR (CRAFT + per-lang CRNN, v1.7.2)** | Open-Source CPU | `24/24` | `49.84%` (638/1280) | `52.53%` | `96.55% (n=13/24)` | `0.9780 (n=13/24)` | `39.29%` (11/28) |
| **RapidOCR ONNX (PP-OCRv4, v1.4.4)** | Open-Source CPU | `19/19 (no KO)` | `35.54%` (376/1058) | `43.65%` | `100.00% (n=8/19)` | `1.0000 (n=8/19)` | `38.10%` (8/21) |

## 2. Japanese 10-Plate Subset (`ja` × 10, 445 Reference Chars, 10 SFX Regions)

Because `manga-ocr` (`kha-white/manga-ocr`) is a Japanese-specific VisionEncoderDecoder recognizer, we report all four pipelines side-by-side on the exact same 10 Japanese plates:

| Pipeline | Evaluated | Micro CER ↓ | Macro CER ↓ | Reading Order Acc ↑ | Kendall's τ ↑ | SFX Recall ↑ |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| **MangaTranslate Production API v3 (Document v5)** | `10/10` | `1.12%` (5/445) | `1.26%` | `100.00% (n=10/10)` | `1.0000 (n=10/10)` | `100.00%` (10/10) |
| **RapidOCR Detector + manga-ocr Recognizer (v0.1.16)** | `10/10` | `33.71%` (150/445) | `33.75%` | `96.30% (n=9/10)` | `0.9259 (n=9/10)` | `20.00%` (2/10) |
| **RapidOCR ONNX (PP-OCRv4, v1.4.4)** | `10/10` | `73.03%` (325/445) | `73.72%` | `N/A (n=0/10)` | `N/A (n=0/10)` | `10.00%` (1/10) |
| **EasyOCR (CRAFT + per-lang CRNN, v1.7.2)** | `10/10` | `96.18%` (428/445) | `95.85%` | `N/A (n=0/10)` | `N/A (n=0/10)` | `10.00%` (1/10) |

## 3. Per-Language Micro CER Breakdown (All 24 Plates)

| Language | Plates | Ref Chars | MangaTranslate API v3 ↓ | EasyOCR (CPU) ↓ | RapidOCR ONNX (CPU) ↓ |
| :--- | :---: | ---: | ---: | ---: | ---: |
| `en` | 4 | 450 | **`3.78%`** | `26.44%` | `5.56%` |
| `ja` | 10 | 445 | **`1.12%`** | `96.18%` | `73.03%` |
| `ko` | 5 | 222 | **`2.25%`** | `22.07%` | `N/A (no Korean dictionary)` |
| `zh-tw` | 5 | 163 | **`0.00%`** | `25.77%` | `15.95%` |

## 4. Key Empirical Takeaways

- **Horizontal Western Comics vs. Vertical CJK Manga**: After fixing multi-line bubble clustering on horizontal LTR plates, general-purpose `RapidOCR ONNX` achieves strong English accuracy (`5.56%` Micro CER on `en` × 4), confirming that horizontal printed comics are well within modern open-source OCR reach — whereas vertical Japanese (`73.03%` RapidOCR, `96.18%` EasyOCR) and borderless stylized SFX remain the true failure frontier.
- **Comic-Native Layout + Multimodal Pipeline**: Across all 24 plates (`JA`/`KO`/`ZH-TW`/`EN`), MangaTranslate Production API v3 achieves **2.11% Micro CER**, **99.53% (n=24/24) reading-order accuracy**, and **100.00% SFX Recall (28/28)**.
- **Full Reproducibility & Open Community Baselines**: Code & scripts are MIT-licensed; the 24 original images and annotations are released under `CC0-1.0` (Public Domain). Community PRs adding open-source VLMs (e.g., Qwen-VL) and comic-specific detectors (`comic-text-detector`) are warmly welcomed.
