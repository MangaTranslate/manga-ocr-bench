# OCR Benchmark Results on Manga-OCR-Bench v3.3.0 (24 Core Plates + 6 Public-Domain Scanned Supplement Pages)

All numbers below were **directly executed** on the 24 copyright-free (`CC0-1.0`) single-page core plates (`dataset/ground_truth.jsonl`, 109 regions, 1,280 Unicode **NFKC**-normalized reference characters, 28 out-of-bubble SFX regions) plus the **6-page Public-Domain Golden Age scanned comic ecological-validity supplement** (`dataset/pd_scanned_supplement/ground_truth_pd_scanned.jsonl`, 57 regions, 2,979 stripped / 3,533 keep-whitespace chars, 3 SFX) and scored with the identical `manga-ocr-bench` v3.3.0 evaluator.

## Execution Environment & Package Versions

- **Core CPU & Live API Timestamp (UTC)**: `2026-12-28T10:35:41Z` (Python `3.12.3`, `Linux x86_64`)
- **Open-Source CPU Packages**: `rapidocr-onnxruntime==1.4.4`, `onnxruntime==1.32.0`, `easyocr==1.7.2`, `manga-ocr==0.1.16`, `torch==2.16.0+cpu`, `transformers==5.27.1`
- **Open-Source GPU Baselines (Colab Tesla T4 15.64 GB)**:
  - Core GPU timestamp (UTC): `2026-12-28T13:01:30Z` · PD-6 GPU timestamp (UTC): `2026-12-28T14:04:49Z`
  - Python `3.13.18`, `torch==2.14.1+cu130`, `transformers==5.24.1`, `bitsandbytes==0.51.0`, `manga-ocr==0.1.16`
  - `Qwen/Qwen2.5-VL-7B-Instruct` (HF rev `cc594898137f`, `LLM.int8()` with `llm_int8_skip_modules=['visual','model.visual','lm_head']` and `visual` cast to `fp32` for Turing overflow safety, `sdpa`, greedy `do_sample=False`, `min_pixels=256*28*28`, `max_pixels=1600*28*28`, `max_new_tokens=1024` on core 24-plate / uniform `max_new_tokens=2048` on PD-6)
  - `dmMaze/comic-text-detector` (commit `440b9785`, `comictextdetector.pt` `beta-0.2.1`, `input_size=1024`) + `kha-white/manga-ocr-base` (`v0.1.16`)
- **Normalization**: `Unicode NFKC, whitespace stripped, punctuation preserved` (plus `--keep-whitespace` sensitivity on English & PD-6)
- **Reproduce**:
  ```bash
  # Core 24-plate engines:
  manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --predictions benchmarks/predictions/mangatranslate_api_v3.jsonl
  manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --predictions benchmarks/predictions/qwen25_vl_7b.jsonl
  manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --predictions benchmarks/predictions/easyocr.jsonl
  # Core language-subset engines (--evaluated-only):
  manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --predictions benchmarks/predictions/rapidocr_onnxruntime.jsonl --evaluated-only
  manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --predictions benchmarks/predictions/ctd_manga_ocr_ja.jsonl --evaluated-only
  manga-ocr-bench --ground-truth dataset/ground_truth.jsonl --predictions benchmarks/predictions/rapidocr_det_manga_ocr_ja.jsonl --evaluated-only
  # 6-page Public-Domain Golden Age scanned comic supplement:
  manga-ocr-bench --ground-truth dataset/pd_scanned_supplement/ground_truth_pd_scanned.jsonl --predictions benchmarks/predictions/pd_scanned/mangatranslate_api_v3_pd.jsonl
  manga-ocr-bench --ground-truth dataset/pd_scanned_supplement/ground_truth_pd_scanned.jsonl --predictions benchmarks/predictions/pd_scanned/qwen25_vl_7b_pd.jsonl
  ```

## 1. Core Multilingual Benchmark (`ja` × 10, `ko` × 5, `zh-TW` × 5, `en` × 4)

> **Fairness, SFX Metric & Denominator Note**: Reading-order metrics require ≥ 2 matched blocks on a page and always display their exact matched-page denominator `(n=matched/evaluated)`. **SFX Text-Recovery Recall** measures whether ground-truth SFX text is recovered (matched at block CER ≤ 0.50 regardless of predicted label). For `MangaTranslate API v3`, 4/28 SFX are `CER=0.500` boundary matches (`bench_01/05/17/20`), strict `is_sfx` type recall is **`75.00%` (21/28)**, precision is **`84.00%` (21/25; 4 split-SFX fragments)**, matched SFX Micro CER is **`10.64%`**, and one order swap on `hard_12` accounts for `16/27` edits. For **`Qwen2.5-VL-7B-Instruct`**, strict `is_sfx` type recall is **`89.29%` (25/28)**, precision is **`96.15%` (25/26)** (**`92.59%` F1**), and matched SFX Micro CER is **`8.21%`**. Default `RapidOCR ONNX (ch_PP-OCRv4)` does not ship a Korean dictionary and is evaluated strictly on its **19 supported plates** (`--evaluated-only`).

| Engine | Type | Evaluated | Micro CER ↓ | Macro CER ↓ | Reading Order Acc ↑ | Kendall's τ ↑ | SFX Text-Recovery Recall ↑ |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| **MangaTranslate Production API v3 (Document v5)** | Production Cloud API | `24/24` | **`2.11%`** (27/1280) | **`1.34%`** | **`99.53% (n=24/24)`** | **`0.9977 (n=24/24)`** | **`100.00%`** (28/28) |
| **Qwen2.5-VL-7B-Instruct (LLM.int8 + fp32 visual)** | Open-Weights 7B VLM (GPU) | `24/24` | `13.98%` (179/1280) | `13.29%` | `93.63% (n=24/24)` | `0.8973 (n=24/24)` | `92.86%` (26/28) |
| **RapidOCR ONNX (PP-OCRv4, v1.4.4)** | Open-Source CPU | `19/19 (no KO)` | `34.22%` (362/1058) | `42.92%` | `100.00% (n=9/19)` | `1.0000 (n=9/19)` | `38.10%` (8/21) |
| **EasyOCR (CRAFT + per-lang CRNN, v1.7.2)** | Open-Source CPU | `24/24` | `42.58%` (545/1280) | `50.34%` | `99.08% (n=13/24)` | `0.9957 (n=13/24)` | `53.57%` (15/28) |

## 2. Japanese 10-Plate Subset (`ja` × 10, 445 Reference Chars, 10 SFX Regions)

All six pipelines compared side-by-side on the exact same 10 vertical Japanese manga plates:

| Pipeline | Execution | Evaluated | Micro CER ↓ | Macro CER ↓ | Reading Order Acc ↑ | Kendall's τ ↑ | SFX Text-Recovery Recall ↑ |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| **MangaTranslate Production API v3 (Document v5)** | Production Cloud API | `10/10` | **`1.12%`** (5/445) | **`1.26%`** | **`100.00% (n=10/10)`** | **`1.0000 (n=10/10)`** | **`100.00%`** (10/10) |
| **comic-text-detector + manga-ocr (v0.1.16)** | Open-Source Comic Det + OCR (GPU) | `10/10` | `14.38%` (64/445) | `15.82%` | `98.28% (n=10/10)` | `0.9905 (n=10/10)` | `20.00%` (2/10) |
| **Qwen2.5-VL-7B-Instruct (LLM.int8 + fp32 visual)** | Open-Weights 7B VLM (GPU) | `10/10` | `29.44%` (131/445) | `23.87%` | `86.67% (n=10/10)` | `0.8257 (n=10/10)` | `80.00%` (8/10) |
| **RapidOCR Detector + manga-ocr Recognizer (v0.1.16)** | Open-Source CPU | `10/10` | `31.01%` (138/445) | `30.82%` | `100.00% (n=10/10)` | `1.0000 (n=10/10)` | `20.00%` (2/10) |
| **RapidOCR ONNX (PP-OCRv4, v1.4.4)** | Open-Source CPU | `10/10` | `72.13%` (321/445) | `72.81%` | `N/A (n=0/10)` | `N/A (n=0/10)` | `10.00%` (1/10) |
| **EasyOCR (CRAFT + per-lang CRNN, v1.7.2)** | Open-Source CPU | `10/10` | `96.18%` (428/445) | `95.85%` | `N/A (n=0/10)` | `N/A (n=0/10)` | `10.00%` (1/10) |

## 3. Per-Language Micro CER Breakdown (All 24 Core Plates)

| Language | Plates | Ref Chars | MangaTranslate API v3 ↓ | Qwen2.5-VL-7B (GPU) ↓ | EasyOCR (CPU) ↓ | RapidOCR ONNX (CPU) ↓ |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| `en` | 4 | 450 | `3.78%`‡ | `6.22%`‡ | `8.00%`‡ | **`3.33%`**‡ |
| `ja` | 10 | 445 | **`1.12%`** | `29.44%` | `96.18%` | `72.13%` |
| `ko` | 5 | 222 | `2.25%` | **`1.35%`** | `17.57%` | `N/A (no Korean dictionary)` |
| `zh-TW` | 5 | 163 | **`0.00%`** | `10.43%`§ | `25.77%` | `15.95%`† |

† `RapidOCR ONNX (ch_PP-OCRv4)` ships a Simplified-Chinese dictionary; on `zh-TW` (5 plates, 163 chars), 7 S/T variants + 1 pronoun variant (`牠→它`) account for 8 of its 26 edits.
‡ **English `--keep-whitespace` (`strip_whitespace=False`, 521 chars) sensitivity**: **MangaTranslate `3.26%` (17/521)** < Qwen2.5-VL-7B `5.37%` (28/521) < EasyOCR `6.91%` (36/521) < RapidOCR `7.87%` (41/521), because RapidOCR drops 26 inter-word spaces (17 on `bench_26`–`28` + 9 on `hard_12`) and reverses curved `WHOOSH!!` into `iHSOOHM`.
§ On `zh-TW`, `Qwen2.5-VL-7B` achieves **`0.00%` on all 4 horizontal LTR plates** (`bench_21/22/23/25`), and **`53.12%` (`17/32`) exclusively on the single vertical RTL plate (`bench_24`)** because vertical RTL columns are read left-to-right.

## 4. Ecological-Validity Supplement: 6 Real 1941–1953 Public-Domain Golden Age Scanned Comic Pages

To test ecological validity beyond clean synthetic plates, `dataset/pd_scanned_supplement/` adds **6 verified Public-Domain (`PD-US-not-renewed`) Golden Age interior story pages** (1941–1953; Better/Nedor Publications, Fiction House, Ace Magazines; **57 regions, 3 borderless SFX, 2,979 stripped / 3,533 keep-whitespace reference chars**) with authentic newsprint yellowing, Ben-Day halftone screens, ornate drop-caps, and hand lettering (`dataset/pd_scanned_supplement/provenance_pd_scanned.json`):

| Engine | Execution | Micro CER (strip-ws) ↓ | Macro CER (strip-ws) ↓ | Micro CER (`--keep-ws`) ↓ | Macro CER (`--keep-ws`) ↓ | Reading Order Acc ↑ (`τ`) | SFX Recall ↑ |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Qwen2.5-VL-7B-Instruct** (`max_new_tokens=2048`)\* | Open-Weights 7B VLM (GPU) | **`8.32%`** (248/2979) | **`10.82%`** | **`9.51%`** (336/3533) | **`11.93%`** | **`99.56%`** (`n=5/6`, `τ=0.9889`) | **`100.00%`** (3/3) |
| **MangaTranslate Production API v3 (Document v5)** | Production Cloud API | `13.02%` (388/2979) | `15.08%` | `13.42%` (474/3533) | `15.41%` | `96.96%` (`n=6/6`, `τ=0.8263`) | `66.67%` (2/3) |
| **RapidOCR ONNX (PP-OCRv4, v1.4.4)** | Open-Source CPU | `22.26%` (663/2979) | `23.56%` | `28.28%` (999/3533) | `29.08%` | `93.18%` (`n=6/6`, `τ=0.7852`) | **`100.00%`** (3/3) |
| **EasyOCR (CRAFT + EN CRNN, v1.7.2)** | Open-Source CPU | `54.35%` (1619/2979) | `54.63%` | `50.98%` (1801/3533) | `51.18%` | `94.59%` (`n=5/6`, `τ=0.8000`) | `33.33%` (1/3) |

### Per-Page Strip-Whitespace CER Breakdown (6 PD Scanned Pages)

| Page | Issue & Year | Ref Chars | Qwen2.5-VL-7B ↓ | MangaTranslate API v3 ↓ | RapidOCR ↓ | EasyOCR ↓ |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `pd_01` | *Startling Comics #10* p. 28 (1941, `POW!`/`BANG!`) | 327 | **`0.61%`** (2/327) | `3.06%` (10/327) | `9.17%` (30/327) | `25.38%` (83/327) |
| `pd_02` | *Planet Comics #73* p. 1 (1953, `CEREBEX`/`SLAP`) | 554 | **`1.81%`** (10/554) | `4.15%` (23/554) | `33.39%` (185/554) | `64.08%` (355/554) |
| `pd_03` | *Atomic War! #3* p. 24 (1953) | 560 | **`1.96%`** (11/560) | `5.18%` (29/560) | `20.71%` (116/560) | `56.96%` (319/560) |
| `pd_04`† | *Planet Comics #37* p. 12 (1945, *Mysta*) | 345 | `54.20%` (187/345) | **`53.91%`** (186/345) | `54.49%` (188/345) | `83.19%` (287/345) |
| `pd_05`\* | *Planet Comics #50* (1947, *Star Pirate*) | 568 | **`2.82%`** (16/568) | `19.37%` (110/568) | `5.99%` (34/568) | `67.43%` (383/568) |
| `pd_06` | *Exciting Comics #7* (1941, *The Mask*) | 625 | **`3.52%`** (22/625) | `4.80%` (30/625) | `17.60%` (110/625) | `30.72%` (192/625) |

\* **VLM Token-Budget Finding (`pd_05`)**: On dense 1940s multi-line captions, `Qwen2.5-VL-7B` emits per-line JSON objects (`44` objects for `7` regions on `pd_05`). An initial `max_new_tokens=1024` cap truncated `pd_05` right before the closing `]`; all official PD-6 numbers above use uniform `max_new_tokens=2048` (`6/6` `parse=json_exact`). Note that per-line fragmentation also adds `34` newline-vs-space edits under `--keep-whitespace` (`2.82%` → `7.35%` on `pd_05`).
† **Splash-Layout Order Sensitivity (`pd_04`)**: On `pd_04` (*Mysta of the Moon*), **all 4 engines** read the page in strict geometric top-to-bottom order (inset panels `r04`/`r05` at `y=0.68` before the bottom-left intro splash narration box `r03` at `y=0.85`), incurring `~186–188` edits (`~54%` CER) on every engine against narrative-first GT order (preserved unmodified to avoid post-hoc cherry-picking). Excluding `pd_04`, standard multi-panel archival scan Micro CER is **`2.32%`** (`Qwen2.5-VL-7B`), **`7.67%`** (`MangaTranslate API v3`), **`18.03%`** (`RapidOCR`), and **`50.57%`** (`EasyOCR`).

## 5. Key Empirical Takeaways

- **Sharp Complementarity Between Comic Detectors and Open-Weights 7B VLMs**: On vertical Japanese manga (JA-10), dedicated **`comic-text-detector + manga-ocr`** cuts CER by >2× vs. `RapidOCR + manga-ocr` (`14.38%` vs. `31.01%`) and beats `Qwen2.5-VL-7B` (`29.44%`) with `98.28%` RO accuracy (`τ=0.9905`), **yet drops 80% of borderless/stylized SFX (`2/10`)**. Conversely, generalist **`Qwen2.5-VL-7B-Instruct`** excels on horizontal LTR webtoons (`ko 1.35%`, horizontal `zh-TW 0.00%`, `pd_scanned_supplement 8.32%`) and SFX recovery (`92.86%` core / `100.00%` PD-6), **yet breaks down on vertical RTL column ordering (`29.44%` JA, `53.12%` vertical `zh-TW` `bench_24`)**.
- **Comic-Native Multimodal Pipeline**: Across all 24 multilingual core plates (`JA`/`KO`/`ZH-TW`/`EN`), MangaTranslate Production API v3 achieves **`2.11%` Micro CER**, **`99.53% (n=24/24)` RO accuracy**, and **`100.00%` SFX Text-Recovery Recall (`28/28`)**; on real 1941–1953 English halftone scans, it beats classical OCR (`13.02%` vs. RapidOCR `22.26%`/`28.28%` keep-ws and EasyOCR `54.35%`) while honestly exposing ornate drop-cap loss (`BRAD→RAD`, `THE→HE`), red vintage SFX miss (`SLAP`), and `BANG!→GANG!`.
