# Training V3: first fine-tuning iteration

Notebook: `Pothole_detection_pipeline_v3.ipynb`

`Pothole_detection_pipeline_v2.ipynb` (V2) is left unchanged as the record of the V2 pipeline and Experiment A.
V3 keeps the exact same dataset cleaning, train/val/test split (`seed=42`: 1423 train / 396 val / 158 test), and Phases 1–4 logic, so every detector metric compares directly with V2.

## 1. Starting point (V2 Experiment A)

V2 Experiment A trained a single-class **YOLO26n** detector for 100 epochs at 640 px with Ultralytics default training hyperparameters:

| Run | Split | Inference px | Precision | Recall | mAP50 | mAP50-95 | Epochs run (best) | Hours |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V2-A (`V2_yolo26n_e100_640`) | val | 640 | 0.786 | 0.718 | 0.779 | 0.516 | 100 (82) | 1.12 |
| V2-A (`V2_yolo26n_e100_640`) | test | 640 | **0.780** | **0.702** | **0.762** | **0.480** | | |

**Key bottlenecks observed in V2:**
- **Capacity plateau:** `yolo26n` (~2.4 M parameters) plateaued around epoch 50–60; extending training from 30 to 100 epochs did not improve mAP.
- **Mild late overfitting:** validation loss flattened and crept up near the end while training loss kept falling.
- **Low recall (~0.70) on hard cases:** visual review showed missed faint/worn damage and potholes in shadow, plus occasional false positives on shadow stripes and grass edges.
- **All training hyperparameters were left at Ultralytics defaults** (`cos_lr=False`, `close_mosaic=10`, `weight_decay=0.0005`, `hsv_v=0.4`, `mixup=0.0`, `cutmix=0.0`, `degrees=0.0`).

## 2. Why not `dropout` (and other detection-task caveats)

In Ultralytics YOLO, several familiar regularization flags are **no-ops** on a box-only object detection dataset:

- **`dropout`:** only applied in classification models (`Classify` head). On detection heads (`Detect`), convolutional layers rely on BatchNorm, weight decay, and data augmentation rather than standard dropout.
- **`erasing` (Random Erasing):** part of Ultralytics' classification augmentation pipeline (`classify_augmentations`), not the object-detection transform pipeline.
- **`copy_paste`:** requires polygon segmentation masks; on a bounding-box-only dataset (`anggadwisunarto/potholes-detection-yolov8`), it does nothing.

V3 therefore uses **detection-native regularizers and augmentations** that are confirmed active in Ultralytics' `Detect` pipeline (`v8_transforms` + optimizer/scheduler).

## 3. Changes in V3

### 3.1 Higher-capacity detector (`yolo26n.pt` → `yolo26s.pt`)

**Why:** Since `yolo26n` hit its accuracy ceiling around ~0.78 val mAP50 / 0.76 test mAP50, moving to `yolo26s` (~4× parameters) increases representational capacity for subtle asphalt textures, small distant potholes (median box = 0.9 % of image area), and low-contrast shadowed damage.

**Cost:** ~2–3× slower per epoch on a T4 GPU (~2–3.5 hours for 100 epochs, less if `patience=25` stops early). Per-epoch Google Drive backup and automatic resume (`resume=True`) are preserved from V2.

### 3.2 First detection fine-tuning recipe (`CFG["fine_tune"] = True`)

Because a larger model overfits faster on 1423 training images, V3 pairs `yolo26s.pt` with targeted regularization and augmentation settings in `CFG`:

| Parameter | V2 (Ultralytics default) | V3 (`ft1`) | Reason |
| --- | --- | --- | --- |
| `base_model` | `yolo26n.pt` | `yolo26s.pt` | Higher capacity to break the ~0.78 mAP50 ceiling |
| `cos_lr` | `False` | `True` | Smoother cosine learning-rate decay in late epochs |
| `close_mosaic` | `10` | `15` | Longer un-mosaicked final phase (also turns off MixUp/CutMix) to sharpen box localization (`mAP50-95`) |
| `weight_decay` | `0.0005` | `0.001` | Stronger L2 weight regularization to curb overfitting on the larger `s` backbone |
| `hsv_v` | `0.4` | `0.55` | Stronger brightness/shadow jitter targeting missed shadowed potholes and shadow false positives |
| `mixup` | `0.0` | `0.15` | Blends image+box pairs to smooth decision boundaries and reduce memorization |
| `cutmix` | `0.0` | `0.10` | Pastes image+box patches across frames; active spatial/occlusion regularizer for box detection |
| `scale` | `0.5` | `0.6` | Wider scale range for small distant potholes and close-up shots |
| `degrees` | `0.0` | `5.0` | Mild camera-roll tolerance for handheld phone and dashcam footage |

Set `CFG["fine_tune"] = False` if you want to run a clean default-hyperparameter `yolo26s.pt` baseline (`V3_yolo26s_e100_640_base`) to isolate the effect of model size vs. fine-tuning.

### 3.3 Evaluation and diagnostics

- **Automatic V2 comparison:** if `MyDrive/Sarajevo_Potholes/runs/V2_yolo26n_e100_640/weights/best.pt` exists on Drive, the evaluation cell scores it alongside V3 on both `val` and `test` at 640 px.
- **Overfitting & confidence diagnostics:** prints `train`/`val` box and cls losses at the best epoch vs. the last epoch, plus the optimal F1 confidence threshold on `val @ 640` (useful for tuning `CFG["conf"]` for higher recall in deployment).
- **Safe experiment logging:** appends to `MyDrive/Sarajevo_Potholes/experiments.csv` via `pd.concat` so existing V2 rows stay schema-compatible.

## 4. Experiment plan

| ID | Settings (`CFG`) | Question it answers | Approx. T4 time |
| --- | --- | --- | --- |
| `V3-ft1` (default) | `base_model="yolo26s.pt"`, `fine_tune=True`, `epochs=100`, `imgsz=640` | Do higher capacity + detection fine-tuning lift recall and mAP over V2-A? | ~2–3.5 h |
| `V3-base` (optional ablation) | `base_model="yolo26s.pt"`, `fine_tune=False`, `epochs=100`, `imgsz=640` | How much of the gain comes from `yolo26s` alone vs. the `ft1` hyperparameters? | ~2–3 h |
| `V3-960` (optional, if `V3-ft1` helps) | `base_model="yolo26s.pt"`, `imgsz=960`, `batch=8`, `fine_tune=True` | Does training at higher resolution catch more small potholes? | ~4–6 h |

**Planned next step after V3 model tuning:** the current Kaggle dataset has **0 background images** (every image contains at least one pothole), which encourages false positives on shadows and road patches. Adding ~10–15 % negative images (clean asphalt, shadows, manholes, patches with empty `.txt` labels) together with labelled local Sarajevo photos is expected to provide the largest accuracy jump beyond hyperparameter tuning.

## 5. Results

Recorded from `V3_yolo26s_e100_640_ft1` on Colab T4 (2026-12-17, Ultralytics 8.4.244):

| Run | Split | Inference px | Precision | Recall | mAP50 | mAP50-95 | Epochs run (best) | Hours |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V1 (as logged, 391 val images) | val | 640 | 0.776 | 0.700 | 0.786 | 0.528 | 30 (30) | 0.37 |
| V2-A (`V2_yolo26n_e100_640`) | val | 640 | 0.786 | 0.718 | 0.779 | 0.516 | 100 (82) | 1.12 |
| V2-A (`V2_yolo26n_e100_640`) | test | 640 | 0.780 | 0.702 | 0.762 | 0.480 | | |
| `V3_yolo26s_e100_640_ft1` | val | 640 | **0.826** | **0.724** | **0.805** | **0.534** | 100 (83) | 1.42 |
| `V3_yolo26s_e100_640_ft1` | val | 960 | 0.788 | 0.716 | 0.795 | 0.512 | | |
| `V3_yolo26s_e100_640_ft1` | test | 640 | **0.793** | 0.673 | **0.776** | **0.494** | | |
| `V3_yolo26s_e100_640_ft1` | test | 960 | 0.719 | 0.703 | 0.766 | 0.468 | | |

### Findings from `V3_yolo26s_e100_640_ft1` (2026-12-17)

- **Clear improvement over V2-A on both validation and unseen test data:**
  - `val @ 640`: mAP50 **0.779 → 0.805 (+2.6 pp)**, mAP50-95 **0.516 → 0.534 (+1.8 pp)**, Precision **0.786 → 0.826 (+4.0 pp)**, Recall **0.718 → 0.724 (+0.6 pp)**.
  - `test @ 640`: mAP50 **0.762 → 0.776 (+1.4 pp)**, mAP50-95 **0.480 → 0.494 (+1.4 pp)**, Precision **0.780 → 0.793 (+1.3 pp)**.
  - Note on test Recall (`0.673` vs V2's `0.702`): Ultralytics reports `(P, R)` at the single max-F1 confidence threshold (**`conf=0.39`** here, where `val` F1 = `0.772`). Across all thresholds (mAP50 and mAP50-95), V3 is strictly stronger; keeping `CFG["conf"] = 0.25` for deployment trades a small amount of Precision for noticeably higher Recall.
- **Regularization worked cleanly up to epoch 83 — `close_mosaic=15` was slightly too early:**
  - At best epoch (**83**, while Mosaic/MixUp/CutMix were still active): `train/box_loss = 1.3220` vs `val/box_loss = 1.3054`, and `train/cls_loss = 0.9379` vs `val/cls_loss = 0.9305` — virtually zero overfitting.
  - After epoch 85 (`Closing dataloader mosaic`), `train/cls_loss` dropped sharply to `0.5897` while `val/box_loss` degraded slightly to `1.3226` and `val` mAP50-95 never beat epoch 83 (`0.534`). For a future run, `close_mosaic=5` (or `10` with `120` epochs) avoids cutting off learning early.
- **960 px inference on a 640-trained model still hurts** (`val` mAP50-95 drops `0.534 → 0.512`, `test` drops `0.494 → 0.468`), so `infer_imgsz` stays `640`.
- **Speed & VRAM:** 1.42 h total on T4 (6.27 GB VRAM), **7.3–7.6 ms inference** at 640 px (~130 FPS).
- **Recommended next steps:**
  1. **Option 1 (model-side, same dataset):** train `yolo26s.pt` natively at **`imgsz=960`**, `batch=8`, `close_mosaic=5` (helps small distant potholes where 640-trained models struggle).
  2. **Option 2 (highest expected real-world gain — data-side):** add **10–15 % negative/background images** (clean asphalt, shadows, manholes with empty labels) plus **RDD2022 / local Sarajevo photos**, since train/val losses are now balanced and dataset diversity is the main remaining bottleneck.

## 6. How to run on Google Colab

1. Open `Pothole_detection_pipeline_v3.ipynb` in Colab (from GitHub or by uploading the file).
2. Runtime → Change runtime type → **T4 GPU**.
3. Secrets (key icon): ensure `KAGGLE_USERNAME` and `KAGGLE_KEY` are set with *Notebook access* enabled.
4. Keep the default `CFG` (`base_model="yolo26s.pt"`, `fine_tune=True`, `epochs=100`, `imgsz=640`, `batch=16`) — if T4 VRAM runs tight, lower `batch` to `12` or `8`.
5. Run through the evaluation cell (Runtime → Run all; if the session disconnects mid-training, run all again with the same `CFG` to resume automatically).
6. Save the printed `--- Detector accuracy ---` table, `Best F1 on val@640`, `Losses (best epoch vs last epoch)`, `Run summary`, and `results.png` to update section 5 and plan the next iteration.
