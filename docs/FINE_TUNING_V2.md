# Fine-tuning V2

**Author:** Armin Begić  
**Notebook:** [`training/Pothole_detection_sarajevo_fine_tuning_v2.ipynb`](../training/Pothole_detection_sarajevo_fine_tuning_v2.ipynb)  
**Target environment:** Google Colab (Tesla T4, 15 GB VRAM)

Fine-tuning V2 builds directly on **Armin's V3 YOLO26s checkpoint** (`V3_yolo26s_e100_640_ft1/weights/best.pt`) and **Amir's Fine-tuning V1 dataset** (`sarajevo_revised_originals`: 209 cropped Sarajevo photographs split strictly by road section into 109 train / 33 val / 67 test, 206 revised boxes).

`training/Pothole_detection_sarajevo_fine_tuning.ipynb` and [`docs/FINE_TUNING_V1.md`](FINE_TUNING_V1.md) are left unchanged as the Fine-tuning V1 record.

## 1. Starting point (Fine-tuning V1)

On the 67 cropped Sarajevo test photographs (60 annotated potholes across 37 positive photos + 30 negative photos, greedy IoU ≥ 0.50 matching at `conf=0.25`):

| Model | mAP@50 | mAP@50–95 | Correct boxes | Incorrect boxes | Missed | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| V3 baseline (Armin, 640) | 15.93% | 5.59% | 17 | 58 | 43 | 22.67% | 28.33% | 25.19% |
| Fine-tuning V1, Model B (640) | 37.21% | 14.10% | 20 | 15 | 40 | 57.14% | 33.33% | 42.11% |
| Fine-tuning V1, Model D (640) | 42.71% | **16.13%** | 18 | **10** | 42 | **64.29%** | 30.00% | 40.91% |

**Why V1 plateaued early (diagnostic findings from [`FINE_TUNING_V1.md`](FINE_TUNING_V1.md)):**
1. **`batch=2` corrupted BatchNorm statistics:** local training on a 4 GB RTX 3050 Ti required `batch=2`, causing noisy BatchNorm running stats across YOLO26s immediately after Epoch 1.
2. **`lr0=0.001` with all 9.5 M parameters unfrozen caused catastrophic forgetting:** Model D peaked at **Epoch 1** (`19.54%` val mAP@50–95), dropped to `11.75%` by Epoch 3, and never surpassed Epoch 1 even with `patience=12`.
3. **`imgsz=640` lost small/distant Sarajevo potholes:** Sarajevo box sizes are smaller than Kaggle's (33rd percentile = 0.304% of image area); two sections (`apartments` 5/30 and `brick` 1/12) accounted for **36 of 42 missed potholes**.
4. **`mosaic=0` on 109 images left very low training diversity** once the biased offline copies from V1-C were removed.
5. **Fixed `conf=0.25` hid recall:** fine-tuning with 33% negative images shifted confidence scores downward (e.g., Model C had the highest mAP@50 at 43.85% yet only 8 boxes above 0.25).

## 2. Changes in Fine-tuning V2

| Lever | Fine-tuning V1 (Model D) | Fine-tuning V2 (default `FT2_yolo26s_s960_f10`) | Why |
| --- | --- | --- | --- |
| Hardware / batch size | Laptop RTX 3050 Ti (4 GB), `batch=2` | Colab T4 (15 GB), **`batch=8`** | Stable BatchNorm statistics and cleaner gradients |
| Input resolution | `imgsz=640` | **`imgsz=960`** | Preserves pixel detail on small/distant potholes (`apartments`, `brick`) |
| Backbone freezing | `freeze=None` (all 260 layers) | **Stage 1: `freeze=10`** (backbone frozen), **Stage 2 (optional): `freeze=0`** | Prevents catastrophic forgetting of V3 features on 109 photos; Stage 2 is kept only if it beats Stage 1 on `val` mAP@50–95 |
| Learning rate & schedule | `lr0=1e-3`, `epochs=15`, `patience=5` | **Stage 1: `lr0=2e-4`**, `epochs=50`, `patience=15`, `warmup=3`, `weight_decay=0.001`; **Stage 2: `lr0=5e-5`**, `epochs=20`, `patience=8` | Gentle adaptation instead of overshooting after Epoch 1 |
| Online augmentations | `mosaic=0` | **`mosaic=0.5` (`close_mosaic=10`), `hsv_v=0.45`, `scale=0.5`, `degrees=3.0`, `fliplr=0.5`** | Adds diversity without duplicating stale offline frames |
| Experience replay (optional) | None | `use_kaggle_replay=False` by default (`True` mixes 250 Kaggle train images + 3× Sarajevo train; `val`/`test` stay 100% pure Sarajevo) | Optional follow-up run if 109 local photos still under-cover varied textures (`brick`) |
| Confidence threshold | Fixed `0.25` only | **Validation sweep (`0.05–0.50`) on 33 `val` photos** for **max-F1** and recall-focused **max-F2**, plus `0.25` benchmark | Directly addresses `IMPLEMENTATION_WORKFLOW.md` Next Step #1 & #3 without peeking at `test` |
| Error analysis | Manual count | **Automatic per-road-section breakdown** (`apartments`, `brick`, etc.) | Tracks whether V2 closes the 36/42 section bottleneck |

## 3. Experiment plan

| Run ID | `CFG` settings | Question it answers | Est. T4 time |
| --- | --- | --- | --- |
| `FT2_yolo26s_s960_f10` (default) | `imgsz=960`, `batch=8`, `stage1_freeze=10`, `run_stage2=True`, `use_kaggle_replay=False` | Do stable BatchNorm + gentle 2-stage freeze + 960 px + online augmentations + `val`-chosen threshold beat V1 Model D on recall and mAP? | ~8–12 min |
| `FT2_yolo26s_s640_f10` (optional ablation) | Same with `imgsz=640`, `batch=16` | Isolates training-recipe gains from the 640 → 960 resolution jump | ~5 min |
| `FT2_yolo26s_s960_replay` (optional) | Same as default with `use_kaggle_replay=True` | Does mixing 250 Kaggle train photos + 3× Sarajevo train prevent forgetting on `brick`/`apartments`? | ~15–20 min |

## 4. Results

Recorded from `FT2_yolo26s_s960_f10` on Google Colab Tesla T4 (2026-12-23, Ultralytics 8.4.244, PyTorch 2.14.1+cu130, seed 17):

- **Stage 1 (`freeze=10`, `lr0=2e-4`, `imgsz=960`, `batch=8`):** stopped early at epoch 22 (4.14 min), best epoch **7** (`val` mAP@50 = **30.83%**, mAP@50–95 = **15.67%**, Precision = 39.01%, Recall = 44.12%).
- **Stage 2 (`freeze=0`, `lr0=5e-5`, `mosaic=0.0`):** stopped early at epoch 9 (1.72 min), best epoch **1** (`val` mAP@50 = 29.62%, mAP@50–95 = 15.43%).
- **Automatic validation gate:** kept **Stage 1** (`val` mAP@50–95 `15.67% >= 15.43%`), which also outperformed Stage 2 on the held-out test set.

### Held-out Sarajevo test comparison (67 photos, 60 potholes, 30 negatives @ `conf=0.25`)

| Model | mAP@50 | mAP@50–95 | Pos hits / 37 | Neg alarms / 30 | Correct | Incorrect | Missed | Precision | Recall | F1 | F2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| V3 baseline (640) | 15.29% | 5.34% | 13/37 | 15/30 | 17 | 58 | 43 | 22.67% | 28.33% | 25.19% | 26.98% |
| V3 baseline (960) | 12.17% | 3.82% | 13/37 | 20/30 | 17 | 110 | 43 | 13.39% | 28.33% | 18.18% | 23.16% |
| V1 Model D (published ref, 640) | 42.71% | 16.13% | 15/37 | **5/30** | 18 | **10** | 42 | **64.29%** | 30.00% | 40.91% | 33.58% |
| **`FT2_yolo26s_s960_f10` (Stage 1, 960)** | **45.53%** | **18.95%** | **27/37** | 14/30 | **34** | 36 | **26** | 48.57% | **56.67%** | **52.31%** | **54.84%** |
| `FT2_yolo26s_s960_f10` (Stage 2, 960) | 43.85% | 17.97% | 28/37 | 16/30 | 35 | 44 | 25 | 44.30% | 58.33% | 50.36% | 54.86% |

### Validation-selected thresholds on held-out Sarajevo test (`FT2_yolo26s_s960_f10`, Stage 1)

| Threshold source | `conf` | Pos hits / 37 | Neg alarms / 30 | Correct | Incorrect | Missed | Precision | Recall | F1 | F2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixed (V1 benchmark) | 0.25 | 27/37 | 14/30 | 34 | 36 | 26 | 48.57% | 56.67% | **52.31%** | 54.84% |
| Validation max-F1 | 0.21 | 29/37 | 17/30 | 38 | 50 | 22 | 43.18% | 63.33% | 51.35% | 57.93% |
| Validation max-F2 (recall-focused) | 0.11 | **33/37** | 22/30 | **47** | 105 | **13** | 30.92% | **78.33%** | 44.34% | **59.95%** |

### Per-road-section breakdown on held-out test (`FT2` Stage 1)

| Road section | Photos | GT potholes | Found @ 0.25 (Recall) | Found @ 0.21 val-F1 (Recall) | Found @ 0.11 val-F2 (Recall) | V1 Model D @ 0.25 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `apartments` | 30 | 30 | **14** (46.7%) | 17 (56.7%) | 23 (76.7%) | 5 (16.7%) |
| `brick` | 8 | 12 | **4** (33.3%) | 4 (33.3%) | 7 (58.3%) | 1 (8.3%) |
| `crossing` | 4 | 5 | **5** (100.0%) | 5 (100.0%) | 5 (100.0%) | — |
| `mosque` | 9 | 3 | 1 (33.3%) | 2 (66.7%) | 2 (66.7%) | — |
| `parking` | 4 | 3 | **3** (100.0%) | 3 (100.0%) | 3 (100.0%) | — |
| `taxi` | 7 | 6 | **6** (100.0%) | 6 (100.0%) | 6 (100.0%) | — |
| `taxi-parking` | 5 | 1 | **1** (100.0%) | 1 (100.0%) | 1 (100.0%) | — |

### Size classification validation on matched test potholes (Section 7, `conf=0.25`)

Evaluated on the 34 matched (`TP`, IoU ≥ 0.50) test potholes using the Sarajevo Phase 1 area-share thresholds (`0.304% / 0.740% / 1.439%`; GT from YOLO `.txt` boxes since no manual XML size labels were supplied yet):

![Size classification confusion matrix](images/results/fine_tuning_v2/size_confusion_matrix.png)

| Size class | Support | Predicted | Correct | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Small | 8 | 11 | 7 | 63.6% | 87.5% | 73.7% |
| Medium | 23 | 20 | 18 | 90.0% | 78.3% | 83.7% |
| Large | 3 | 3 | 2 | 66.7% | 66.7% | 66.7% |
| Critical | 0 | 0 | 0 | — | — | — |

- **Exact accuracy:** **79.4%** (27/34) | **Within ±1 class:** **100.0%** (34/34) | **Macro-F1 (present classes):** **74.7%** | **Mean abs tier error:** **0.21 classes**.
- Predicted Pascal VOC `.xml` files (`pred_xmls/`, 67 files) were also exported to Drive for direct inspection in `annotation-editor/`.

### Key findings from Fine-tuning V2 (2026-12-23)

- **Best overall Sarajevo detector so far:** Stage 1 (`FT2_yolo26s_s960_f10`) raised test **mAP@50** from 42.71% to **45.53% (+2.82 pp)** and **mAP@50–95** from 16.13% to **18.95% (+2.82 pp)** over Fine-tuning V1 Model D.
- **Major recall and F1 breakthrough:** at the exact same `conf=0.25`, localized potholes nearly doubled from **18/60 (30.0%)** to **34/60 (56.7% recall, +26.7 pp)**, positive photos with a hit rose from **15/37** to **27/37**, and F1 jumped from **40.91%** to **52.31% (+11.4 pp)**.
- **Hard road sections improved dramatically:** `apartments` rose from 5/30 (16.7%) to **14/30 (46.7%)** at `0.25` (17/30 at `val` max-F1), `brick` rose from 1/12 (8.3%) to **4/12 (33.3%)**, and four sections (`crossing`, `parking`, `taxi`, `taxi-parking`) reached **100% recall**.
- **Backbone freezing (`freeze=10`) prevented Epoch-1 collapse:** Stage 1 improved cleanly through **epoch 7** (vs. Epoch 1 in V1 Model D). Unfreezing all layers in Stage 2 immediately reverted to an Epoch-1 peak and slightly lower validation/test mAP, confirming that freezing the backbone is essential on 109 local photos.
- **960 px helps only when fine-tuned at 960 px:** running Armin's 640-trained V3 baseline at 960 px *degraded* test mAP@50 (`15.29% → 12.17%`, 110 false positives), whereas fine-tuning at 960 px produced the strongest checkpoint (`45.53%`).
- **Precision / false-alarm trade-off:** at `conf=0.25`, V2 produces more false boxes than V1 Model D (36 vs. 10; 14/30 vs. 5/30 negative photos with an alarm), trading some precision (48.57% vs. 64.29%) for nearly double the recall. Raising `conf` slightly (e.g., `0.29–0.33`, where `val` precision reaches 45–46% with 5/13 negative alarms) or adding more negative Sarajevo examples (`mosque`, `apartments`, `taxi-parking`) is the clearest way to tighten false alarms without losing the recall gain.

## 5. How to run on Google Colab (T4)

1. Open `training/Pothole_detection_sarajevo_fine_tuning_v2.ipynb` in Google Colab.
2. Runtime → Change runtime type → **T4 GPU**.
3. Get `sarajevo_revised_originals` from Amir's shared Google Drive archive ([Fine-tuning archive](https://drive.google.com/drive/folders/1NmKFJtkinfnBzPto3SAl1-eRpKnIUmnt?usp=sharing)) and either:
   - place the folder (or `.zip`) in `MyDrive/Sarajevo_Potholes/data/sarajevo_revised_originals`, **or**
   - simply run all cells and upload `sarajevo_revised_originals.zip` when cell 2 prompts you (it will also cache a copy on your Drive automatically).
4. Your V3 weights are picked up automatically from `MyDrive/Sarajevo_Potholes/runs/V3_yolo26s_e100_640_ft1/weights/best.pt`.
5. Run all cells (~8–12 minutes total on T4). All checkpoints, plots, and `compare_v2.json` are backed up automatically to `MyDrive/Sarajevo_Potholes/runs/FT2_yolo26s_s960_f10_s1/` (and `_s2/`).
6. **Standalone size-classification validation (Section 7):** you can run **only** Cell 1 (`pip install`) and **Section 7** (without re-training!) to classify matched test potholes into `Small / Medium / Large / Critical`. It automatically reads `<pothole_size>` and `<car_perspective>` from Annotation Editor Pascal VOC `.xml` files if present (or via `UPLOAD_XML_ZIP = True`), falls back to Sarajevo Phase 1 thresholds (`0.304% / 0.740% / 1.439%`) on YOLO `.txt` labels otherwise, and exports a 4×4 confusion matrix (`size_confusion_matrix.png`), `size_validation.csv`, and predicted Pascal VOC XMLs (`pred_xmls/`) to `MyDrive/Sarajevo_Potholes/runs/FT2_yolo26s_s960_f10_stage1/`.
