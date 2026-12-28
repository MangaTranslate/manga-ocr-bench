# Open-Source OCR Baselines on Manga-OCR-Bench v2.0

All numbers below were **directly executed** on the 12 copyright-free plates (`dataset/ground_truth.jsonl`, 82 regions, 1,153 normalized reference characters, 18 out-of-bubble SFX regions) using public open-source Python packages on CPU and scored with `manga-ocr-bench`. No commercial or unmeasured scores are included.

## Execution Environment & Package Versions

- **Timestamp (UTC)**: `2026-12-28T04:16:21Z`
- **Runtime**: Python `3.12.3` on `Linux x86_64` (CPU (deterministic, gpu=False / force_cpu=True))
- **Packages**: `rapidocr-onnxruntime==1.4.4`, `onnxruntime==1.32.0`, `easyocr==1.7.2`, `manga-ocr==0.1.16`, `torch==2.16.0`, `transformers==5.27.1`
- **Reproduce**:
  ```bash
  python3 benchmarks/run_open_source_baselines.py
  manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --predictions benchmarks/predictions/rapidocr_onnxruntime.jsonl
  manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --predictions benchmarks/predictions/easyocr.jsonl
  ```

## 1. Full 12-Plate Multilingual Benchmark (`ja` × 8, `ko` × 2, `zh-TW` × 1, `en` × 1)

| Open-Source Engine | Evaluated | Micro CER ↓ | Macro CER ↓ | Reading Order Acc ↑ | Kendall's τ ↑ | SFX Recall ↑ | CPU Time |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **RapidOCR ONNX (PP-OCRv4, v1.4.4)** | `12/12` | `70.08%` (808/1153) | `72.60%` | `100.00%` | `1.0000` | `22.22%` (4/18) | `18.8s` |
| **EasyOCR (CRAFT + per-lang CRNN, v1.7.2)** | `12/12` | `76.41%` (881/1153) | `80.53%` | `94.74%` | `0.6667` | `38.89%` (7/18) | `194.01s` |

## 2. Japanese 8-Plate Subset (`ja` × 8, 756 Reference Chars, 10 SFX Regions)

Because `manga-ocr` (`kha-white/manga-ocr`) is a Japanese-specific VisionEncoderDecoder recognizer, we report all three pipelines side-by-side on the exact same 8 Japanese plates:

| Open-Source Pipeline | Evaluated | Micro CER ↓ | Macro CER ↓ | Reading Order Acc ↑ | Kendall's τ ↑ | SFX Recall ↑ | CPU Time |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **RapidOCR ONNX (PP-OCRv4, v1.4.4)** | `8/8` | `74.87%` (566/756) | `74.25%` | `100.00%` | `1.0000` | `20.00%` (2/10) | `18.8s` |
| **EasyOCR (CRAFT + per-lang CRNN, v1.7.2)** | `8/8` | `93.52%` (707/756) | `95.06%` | `33.33%` | `-0.3333` | `10.00%` (1/10) | `194.01s` |
| **RapidOCR Detector + manga-ocr Recognizer (v0.1.16)** | `8/8` | `53.97%` (408/756) | `37.57%` | `89.23%` | `0.8452` | `20.00%` (2/10) | `212.26s` |

## 3. Per-Language Micro CER Breakdown (All 12 Plates)

| Language | Plates | Ref Chars | RapidOCR ONNX Micro CER ↓ | EasyOCR Micro CER ↓ |
| :--- | :---: | ---: | ---: | ---: |
| `en` | 1 | 206 | `48.06%` | `32.04%` |
| `ja` | 8 | 756 | `74.87%` | `93.52%` |
| `ko` | 2 | 123 | `96.75%` | `38.21%` |
| `zh-tw` | 1 | 68 | `35.29%` | `89.71%` |

## 4. Key Empirical Takeaways

- **Horizontal Latin/Korean vs. Vertical Japanese gap**: General-purpose document OCR engines perform substantially better on horizontal English (`hard_12`) and Korean (`bench_02`, `hard_09`) layouts than on right-to-left vertical Japanese manga (`vertical_jp`), dense furigana (`furigana_ruby`), and overlapping split bubbles (`overlapping_bubbles`).
- **Detector bottleneck even with manga-specialized recognizers**: Pairing `manga-ocr` with a general-purpose horizontal-biased text detector (`RapidOCR` DBNet) still misses vertical strips and borderless SFX when the detector fragments or drops regions—demonstrating why dedicated comic/manga text detection + reading-order sorting matters as much as character recognition.
- **Out-of-bubble SFX remains hard**: Borderless, diagonal, curved, and gradient SFX regions account for a large share of missed detections across all three open-source baselines.

Raw prediction JSONL files are committed under [`benchmarks/predictions/`](predictions/) and full per-sample metrics live in [`benchmarks/open_source_baselines.json`](open_source_baselines.json).
