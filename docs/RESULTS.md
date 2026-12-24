# Results

This document summarizes the original YOLO26 Kaggle runs, V3 recall optimization, Sarajevo fine-tuning V1 and V2, and the YOLOv8 V1 and V2 experiments. The linked reports provide training details, threshold sweeps and per-road-section results. [Implementation workflow](IMPLEMENTATION_WORKFLOW.md)

On the 67 Sarajevo test photos, **AdamW found 35 of 60 annotations at 0.25 confidence** in the local comparison. SGD found one. Among the three detectors evaluated at their validation-F1 thresholds in the YOLOv8 comparison, YOLOv8 V2 found the most annotations (46), while AdamW produced 12 fewer false boxes (52 versus 64). The tables below identify each evaluation because image encoding and threshold selection affect the counts. [Experiment archive](https://drive.google.com/drive/folders/137obU83i4DmZT_zMUmWo5pm2p37-QpTI)

## YOLO26 Kaggle training

### Training runs

| Run | Model | Epochs | Who | Splits evaluated |
| --- | --- | --- | --- | --- |
| Initial | YOLO26n | 30 | Emina | validation |
| V1 | YOLO26n | 30 | Emina | validation |
| V2-A | YOLO26n | 100 (best 82) | Amer | validation, test |
| Dedup | YOLO26n | 87 (best 62) | Amir | validation, test (duplicates removed) |
| V3 | YOLO26s with the V3 training recipe | 100 (best 83) | Armin | validation, test |

These runs trained on the public Kaggle pothole dataset at 640 px. The evaluation splits varied by run.

- **Initial and V1** had no test split. Validation had 395 and 391 images, because a few images could not be read.
- **V2-A and V3** use identical splits (396 validation, 158 test images), so they can be compared directly.
- **Dedup** removed 157 images that appeared in more than one split, so its validation (296) and test (101) sets are smaller and different.

### Metrics at 640 px

| Run | Split | Images | Potholes | Precision | Recall | mAP50 | mAP50-95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Initial | val | 395 | 1394 | 0.777 | 0.706 | 0.794 | 0.531 |
| V1 | val | 391 | 1350 | 0.776 | 0.700 | 0.786 | 0.528 |
| V2-A | val | 396 | 1395 | 0.786 | 0.718 | 0.779 | 0.516 |
| V2-A | test | 158 | 593 | 0.780 | 0.702 | 0.762 | 0.480 |
| Dedup | val | 296 | 1056 | 0.793 | 0.706 | 0.785 | 0.515 |
| Dedup | test | 101 | 349 | 0.727 | 0.728 | 0.783 | 0.490 |
| V3 | val | 396 | 1395 | **0.826** | **0.724** | **0.805** | **0.534** |
| V3 | test | 158 | 593 | **0.793** | 0.673 | **0.776** | **0.494** |

![Validation metrics by training](images/results/metrics_val.png)

![Test metrics by training](images/results/metrics_test.png)

On the shared Kaggle test set at 640 px, V3 improved mAP50 from 0.762 to 0.776 and precision from 0.780 to 0.793 compared with V2-A. Recall fell from 0.702 to 0.673 at the reported Ultralytics operating points. The recall optimization section measures both V3 inference settings and a fixed-confidence baseline with a common matching procedure. [Training V2 report](TRAINING_V2.md#4-results), [Training V3 report](TRAINING_V3.md#5-results)

### Training progress (Initial and V1)

The notebooks for the Initial and V1 runs kept the full training log, so validation scores can be shown for every epoch. The V2 and V3 logs were saved to Google Drive and are not in the repository.

![Validation mAP50 and recall per epoch](images/results/epochs_initial_v1.png)

Both runs were still improving slowly at epoch 30. This is why V2 trained for longer. V2 then showed that the scores level off around epoch 50–60.

### Confusion matrices at 640 px

![Estimated confusion matrices for the original YOLO26 Kaggle runs](images/results/confusion_matrices.png)

**How to read them.** The detector has one class, pothole. Each matrix compares the model's predictions (rows) with the labelled potholes (columns):

- **TP (true positive):** a labelled pothole the model found.
- **FN (false negative):** a labelled pothole the model missed.
- **FP (false positive):** a box where there is no labelled pothole, for example on a shadow, a patch or a manhole.
- **Background / background (n/a):** for object detection there is no fixed count of "empty road" areas, so this cell has no value.

**How they were made.** The original confusion matrix images from training were not saved in the repository, so these matrices were calculated from the reported precision (P), recall (R) and number of labelled potholes (N):

- TP = R × N
- FN = N − TP
- FP = TP × (1 − P) / P

The numbers are rounded estimates from the reported precision and recall at the F1 operating point. Ultralytics draws its own matrices at a fixed confidence threshold of 0.25.

On the shared V2-A and V3 validation split, the estimates give 213 false boxes for V3 and 273 for V2-A. On their shared test split, the estimates give 194 misses for V3 and 177 for V2-A at the reported operating points.

### V2-A and V3 evaluation at 960 px

V3 used the same checkpoint and Kaggle splits for its 960 px evaluation. Compared with 640 px, test recall rose from 0.673 to 0.703 and test mAP50–95 fell from 0.494 to 0.468. [Training V3 report](TRAINING_V3.md#5-results)

| Run and split | Images | Potholes | Precision | Recall | mAP50 | mAP50–95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| V2-A validation | 396 | 1,395 | 0.786 | 0.715 | 0.785 | 0.503 |
| V2-A test | 158 | 593 | 0.752 | 0.693 | 0.767 | 0.482 |
| V3 validation | 396 | 1,395 | 0.788 | 0.716 | 0.795 | 0.512 |
| V3 test | 158 | 593 | 0.719 | 0.703 | 0.766 | 0.468 |

## V3 recall optimization

All three inference methods used the original YOLO26s V3 checkpoint. The default used a single 640 px view. The confidence-only method lowered the cutoff to 0.17. Optimized inference combined the original 640 px view with contrast-enhanced normal and mirrored views at 768 px, merged overlapping boxes at 0.50 IoU and applied a 0.299 confidence cutoff. The settings were selected on 396 Kaggle validation photos with 1,395 annotations. [V3 recall optimization report](TRAINING_V3_RECALL_OPTIMIZATION.md)

| Kaggle validation method | Confidence | Found | False boxes | Missed | Precision | Recall | F2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| V3 default | 0.250 | 1,071 | 352 | 324 | 75.26% | 76.77% | 76.47% |
| Confidence only | 0.170 | 1,118 | 469 | 277 | 70.45% | 80.14% | 78.00% |
| V3 optimized | 0.299 | 1,132 | 470 | 263 | 70.66% | 81.15% | 78.81% |

![V3 recall and precision across the Kaggle validation confidence sweep](images/training_v3_recall_optimization/validation.png)

The selected settings were applied to 158 Kaggle test photos with 593 annotations and 67 Sarajevo test photos with 60 annotations. A match required IoU of at least 0.50. A negative alert is a photo without annotations that received at least one detection. Kaggle had zero negative test photos.

| Test set | Method | Found | False boxes | Missed | Precision | Recall | F1 | F2 | Negative alerts |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Kaggle | V3 default | 431 | 177 | 162 | 70.89% | 72.68% | 71.77% | 72.32% | — |
| Kaggle | Confidence only | 446 | 244 | 147 | 64.64% | 75.21% | 69.52% | 72.83% | — |
| Kaggle | V3 optimized | 450 | 230 | 143 | 66.18% | 75.89% | 70.70% | 73.72% | — |
| Sarajevo | V3 default | 17 | 58 | 43 | 22.67% | 28.33% | 25.19% | 26.98% | 15/30 |
| Sarajevo | Confidence only | 19 | 86 | 41 | 18.10% | 31.67% | 23.03% | 27.54% | 16/30 |
| Sarajevo | V3 optimized | 26 | 110 | 34 | 19.12% | 43.33% | 26.53% | 34.57% | 22/30 |

Optimized inference found 19 more annotations on Kaggle and nine more in Sarajevo than the default, with 53 and 52 additional false boxes, respectively. All nine additional Sarajevo matches came from `apartments` and `brick`. [Road-section results](TRAINING_V3_RECALL_OPTIMIZATION.md#sarajevo-road-sections-and-false-alarms)

## Sarajevo fine-tuning

Fine-tuning V1 and V2 both started from the original YOLO26s V3 checkpoint. The revised Sarajevo split contains 109 training photos, 33 validation photos and 67 test photos, grouped by road section. The test photos contain 60 annotations across 37 positive photos and 30 negative photos. [Fine-tuning V1 report](FINE_TUNING_V1.md), [Fine-tuning V2 report](FINE_TUNING_V2.md)

### Fine-tuning V1

Seven runs produced four fine-tuned models. This comparison evaluates the four models and the V3 baseline at 640 px on the same cropped test photos with revised labels. Counts, precision, recall and F1 use 0.25 confidence.

| Model | mAP50 | mAP50–95 | Found | False boxes | Missed | Precision | Recall | F1 | Positive photos with a hit | Negative alerts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| V3 baseline | 15.93% | 5.59% | 17 | 58 | 43 | 22.67% | 28.33% | 25.19% | 13/37 | 15/30 |
| A · full frames, initial labels | 31.08% | 11.73% | 11 | 13 | 49 | 45.83% | 18.33% | 26.19% | 9/37 | 6/30 |
| B · cropped frames, initial labels | 37.21% | 14.10% | 20 | 15 | 40 | 57.14% | 33.33% | 42.11% | 17/37 | 6/30 |
| C · revised labels with stored augmentations | 43.85% | 14.04% | 5 | 3 | 55 | 62.50% | 8.33% | 14.71% | 4/37 | 1/30 |
| D · revised originals | 42.71% | 16.13% | 18 | 10 | 42 | 64.29% | 30.00% | 40.91% | 15/37 | 5/30 |

Model D had the highest mAP50–95. Model B found the most annotations at 0.25 confidence. The original runs used different test labels or image crops as the dataset evolved. [Fine-tuning V1 seven-run record](FINE_TUNING_V1.md#seven-run-record)

The original evaluations of A and B used 24 test annotations. The revised labels increased that count to 60. Rescoring B on the same cropped photos raised mAP50 from 9.67% to 37.21% without changing its weights. [Dataset review](FINE_TUNING_V1.md#manual-annotation-review)

| Original run | Best / final epoch | Time (min:sec) | Test mAP50 | Test mAP50–95 |
|---|---:|---:|---:|---:|
| A, full frames | 15 / 15 | 9:49 | 7.12% | 3.12% |
| B, cropped | 8 / 13 | 8:16 | 9.67% | 2.88% |
| B, repeat | 8 / 13 | 8:19 | 9.67% | 2.88% |
| C, revised with copies | 1 / 6 | 3:57 | 43.85% | 14.04% |
| C, repeat | 1 / 6 | 3:53 | 43.85% | 14.04% |
| D, patience 5 | 1 / 6 | 1:25 | 42.71% | 16.13% |
| D, patience 12 | 1 / 13 | 3:05 | 42.71% | 16.13% |

### Fine-tuning V2

Both stages trained at 960 px. Stage 1 stopped at epoch 22 and selected epoch 7 with 30.83% validation mAP50, 15.67% mAP50–95, 39.01% precision and 44.12% recall. Stage 2 stopped at epoch 9 and selected epoch 1 with 29.62% mAP50 and 15.43% mAP50–95. The validation gate kept Stage 1. [Fine-tuning V2 results](FINE_TUNING_V2.md#4-results)

| Published Sarajevo benchmark at 0.25 confidence | Inference px | mAP50 | mAP50–95 | Found | False boxes | Missed | Precision | Recall | F1 | F2 | Negative alerts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| V3 baseline | 640 | 15.29% | 5.34% | 17 | 58 | 43 | 22.67% | 28.33% | 25.19% | 26.98% | 15/30 |
| V3 baseline | 960 | 12.17% | 3.82% | 17 | 110 | 43 | 13.39% | 28.33% | 18.18% | 23.16% | 20/30 |
| Fine-tuning V1 Model D (published reference) | 640 | 42.71% | 16.13% | 18 | 10 | 42 | 64.29% | 30.00% | 40.91% | 33.58% | 5/30 |
| Fine-tuning V2 Stage 1 | 960 | 45.53% | 18.95% | 34 | 36 | 26 | 48.57% | 56.67% | 52.31% | 54.84% | 14/30 |
| Fine-tuning V2 Stage 2 | 960 | 43.85% | 17.97% | 35 | 44 | 25 | 44.30% | 58.33% | 50.36% | 54.86% | 16/30 |

| Stage 1 threshold selected on Sarajevo validation | Confidence | Found | False boxes | Missed | Precision | Recall | F1 | F2 | Negative alerts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Best validation F1 | 0.21 | 38 | 50 | 22 | 43.18% | 63.33% | 51.35% | 57.93% | 17/30 |
| Best validation F2 | 0.11 | 47 | 105 | 13 | 30.92% | 78.33% | 44.34% | 59.95% | 22/30 |

At 0.25 confidence, Stage 1 raised recall from 30.00% to 56.67% compared with V1 Model D. Negative alerts rose from 5/30 to 14/30. The validation-selected F2 cutoff increased recall to 78.33% and raised negative alerts to 22/30. [Fine-tuning V2 threshold and road-section results](FINE_TUNING_V2.md#validation-selected-thresholds-on-held-out-sarajevo-test-ft2_yolo26s_s960_f10-stage-1)

### Fine-tuning V2 training logs and checkpoint validation

The training log records metrics at the epoch with the highest validation mAP50–95. A separate validation pass evaluated each saved checkpoint. The last four columns report that second pass. [AdamW training log](https://drive.google.com/file/d/1mcX1ujrz5Dzw8N0hTLnt_g0Du_ZiHpFc/view), [original evaluation JSON](https://drive.google.com/file/d/1gfKpSum4L_PCZE32sRPxW-n4ukUJzUAy/view)

| Run | Best / final epoch | Minutes | Logged mAP50 | Logged mAP50–95 | Precision | Recall | mAP50 | mAP50–95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| AdamW Stage 1 | 7 / 22 | 4.14 | 32.05% | 16.03% | 39.01% | 44.12% | 30.83% | 15.67% |
| AdamW Stage 2 | 1 / 9 | 1.72 | 31.27% | 15.64% | 36.07% | 41.38% | 29.62% | 15.43% |
| SGD Stage 1 | 16 / 31 | 6.49 | 31.26% | 14.32% | 42.44% | 44.83% | 31.45% | 13.52% |

### SGD versus AdamW on the local Sarajevo split

Run `FT2_sgd_f95b3883` started from V3 and trained Stage 1 at 960 px with seed 17, ten frozen layers and an initial learning rate of 0.0002. SGD used batch 2 on a laptop GPU. AdamW used batch 8 on a Colab T4. Hardware affects elapsed time, and batch size also changed, so the comparison cannot isolate the optimizer effect.

Both checkpoints were scored on the same local images. SGD achieved **26.55% mAP50 and 9.10% mAP50–95** against **44.45% and 17.82%** for AdamW. These metrics summarize performance across confidence thresholds. The local AdamW counts agree with the YOLOv8 comparison below. The original AdamW benchmark above used different image encodings.

| Test setting | Confidence | Found | False boxes | Missed | Precision | Recall | F1 | F2 | Positive photos with a hit | Negative alerts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AdamW fixed | 0.25 | 35 | 34 | 25 | 50.72% | 58.33% | 54.26% | 56.63% | 28/37 | 15/30 |
| SGD fixed | 0.25 | 1 | 1 | 59 | 50.00% | 1.67% | 3.23% | 2.07% | 1/37 | 0/30 |
| SGD validation F1 and F2 | 0.11 | 18 | 29 | 42 | 38.30% | 30.00% | 33.64% | 31.36% | 15/37 | 10/30 |

Both validation objectives selected 0.11 for SGD. Lowering the cutoff recovered 17 annotations and added 28 false boxes. At 0.25, SGD's 50% precision came from just two predictions. Its lower mAP also shows a performance gap across thresholds.

### Sarajevo detections by road section

Each entry counts matched annotations. The first two model columns use the original fine-tuning evaluations at 0.25. The last two use the local SGD evaluation. At 0.11, apartments and brick accounted for 33 of SGD's 42 misses. [V1 per-photo records](https://drive.google.com/file/d/1rByTGSONNelFoX_XKtIipdr9IoOC567t/view), [V2 road sections](FINE_TUNING_V2.md#4-results)

| Section | Labels | V1 D | AdamW Stage 1 | SGD 0.25 | SGD 0.11 |
|---|---:|---:|---:|---:|---:|
| Apartments | 30 | 5 | 14 | 0 | 7 |
| Brick | 12 | 1 | 4 | 0 | 2 |
| Crossing | 5 | 4 | 5 | 0 | 2 |
| Mosque | 3 | 0 | 1 | 0 | 1 |
| Parking | 3 | 2 | 3 | 0 | 1 |
| Taxi | 6 | 5 | 6 | 1 | 5 |
| Taxi-parking | 1 | 1 | 1 | 0 | 0 |
| **Total** | **60** | **18** | **34** | **1** | **18** |

## YOLOv8 V1 and V2

YOLOv8s V1 trained jointly on Kaggle and Sarajevo at 640 px. V2 trained on Kaggle at 640 px and fine-tuned on Sarajevo at 960 px in two stages. The V1 validation score combines both datasets. V2 evaluated its saved Sarajevo checkpoints separately and selected Stage 1 after it scored 16.00% mAP50–95 versus 14.99% for Stage 2. [YOLOv8 report](YOLOV8.md)

| Run or stage | Training px | Epochs completed | Peak epoch | Best logged validation mAP50–95 |
| --- | ---: | ---: | ---: | ---: |
| YOLOv8 V1 joint | 640 | 100 | 88 | 47.75% |
| YOLOv8 V2 Kaggle | 640 | 100 | 92 | 49.02% |
| YOLOv8 V2 Sarajevo Stage 1 | 960 | 28 | 13 | 16.31% |
| YOLOv8 V2 Sarajevo Stage 2 | 960 | 10 | 2 | 16.50% |

### Kaggle test at 640 px

The comparison used the same 158 photos and 593 annotations for each model. Counts, precision, recall and F1 use 0.25 confidence. The YOLOv8 V2 row uses the Kaggle checkpoint before Sarajevo fine-tuning. [Kaggle test results](YOLOV8.md#kaggle-test-results)

| Model | Found | False boxes | Missed | Precision | Recall | F1 | mAP50 | mAP50–95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| YOLOv8 V1 | 434 | 172 | 159 | 71.62% | 73.19% | 72.39% | 75.30% | 44.87% |
| YOLOv8 V2 Kaggle | 444 | 173 | 149 | 71.96% | 74.87% | 73.39% | 76.73% | 45.91% |
| YOLO26s V3 | 431 | 177 | 162 | 70.89% | 72.68% | 71.77% | 77.32% | 49.23% |

### Sarajevo test at 960 px

The shared evaluation used the same 67 compressed test photos for all three detectors. The reference YOLO26s Fine-tuning V2 checkpoint found 35 annotations at 0.25 confidence in this evaluation. Its original evaluation, reported above, used different image encodings and found 34. [Sarajevo comparison](YOLOV8.md#sarajevo-comparison)

| Model at 0.25 confidence | Found | False boxes | Missed | Precision | Recall | F1 | mAP50 | mAP50–95 | Negative alerts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| YOLOv8 V1 | 25 | 34 | 35 | 42.37% | 41.67% | 42.02% | 35.83% | 15.30% | 11/30 |
| YOLOv8 V2 | 9 | 6 | 51 | 60.00% | 15.00% | 24.00% | 48.32% | 19.68% | 4/30 |
| YOLO26s Fine-tuning V2 | 35 | 34 | 25 | 50.72% | 58.33% | 54.26% | 44.45% | 17.82% | 15/30 |

The follow-up sweep selected a confidence cutoff for each detector by maximizing F1 on the 33 validation photos. The results below apply those cutoffs to the test photos.

| Model at best validation F1 | Confidence | Found | False boxes | Missed | Precision | Recall | F1 | F2 | Negative alerts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| YOLOv8 V1 | 0.154 | 38 | 56 | 22 | 40.43% | 63.33% | 49.35% | 56.89% | 15/30 |
| YOLOv8 V2 | 0.063 | 46 | 64 | 14 | 41.82% | 76.67% | 54.12% | 65.71% | 19/30 |
| YOLO26s Fine-tuning V2 | 0.171 | 42 | 52 | 18 | 44.68% | 70.00% | 54.55% | 62.87% | 17/30 |

![Sarajevo detections, false boxes and F2 across confidence settings](images/yolov8_comparison/thresholds.png)

YOLOv8 V2 had the highest mAP50 and mAP50–95 in the shared Sarajevo evaluation. At 0.25 confidence, YOLO26s Fine-tuning V2 had the highest recall. With validation-selected F1 cutoffs, YOLOv8 V2 had the highest recall and F2, with 12 more false boxes than the YOLO26s reference. The fine sweep followed inspection of the initial test results, so these threshold findings are exploratory. [Threshold sweep results](YOLOV8.md#confidence-selected-on-validation)

At 640 px and 0.25 confidence, YOLOv8 V1 found 22 annotations with 28 false boxes, YOLO26s Fine-tuning V2 found 30 with 25 false boxes, and the YOLOv8 V2 Kaggle checkpoint found 16 with 60 false boxes. In the original validation-F2 sweep, YOLOv8 V1 at 960 px and YOLO26s Fine-tuning V2 at 640 px both found 48 annotations, with 172 and 67 false boxes, respectively. [YOLOv8 diagnostics](YOLOV8.md#version-1-diagnostics), [Kaggle checkpoint transfer results](YOLOV8.md#kaggle-test-results)

### Additional Sarajevo threshold comparisons

The original grid and the finer sweep used the 33 validation photos to select thresholds. The table gives test results for the original F1 and F2 choices and the finer F2 choices. The preceding table gives the finer F1 choices at 960 px. [YOLOv8 experiment files](https://drive.google.com/drive/folders/1tV3S_e0Fvsy-TJ13BHHso1RGc7w23FyR)

| Model | px | Selection | Confidence | Found | False boxes | Missed | Precision | Recall | F1 | F2 | Negative alerts |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| YOLOv8 V1 | 640 | Fixed | 0.25 | 22 | 28 | 38 | 44.00% | 36.67% | 40.00% | 37.93% | 10/30 |
| YOLOv8 V1 | 640 | Original F1 | 0.29 | 15 | 23 | 45 | 39.47% | 25.00% | 30.61% | 26.98% | 9/30 |
| YOLOv8 V1 | 640 | Original F2 | 0.05 | 47 | 138 | 13 | 25.41% | 78.33% | 38.37% | 55.29% | 20/30 |
| YOLO26s AdamW | 640 | Fixed | 0.25 | 30 | 25 | 30 | 54.55% | 50.00% | 52.17% | 50.85% | 14/30 |
| YOLO26s AdamW | 640 | Original F1 | 0.21 | 34 | 28 | 26 | 54.84% | 56.67% | 55.74% | 56.29% | 14/30 |
| YOLO26s AdamW | 640 | Original F2 | 0.09 | 48 | 67 | 12 | 41.74% | 80.00% | 54.86% | 67.61% | 21/30 |
| YOLOv8 V1 | 960 | Original F1 | 0.15 | 38 | 59 | 22 | 39.18% | 63.33% | 48.41% | 56.38% | 16/30 |
| YOLOv8 V1 | 960 | Original F2 | 0.05 | 48 | 172 | 12 | 21.82% | 80.00% | 34.29% | 52.17% | 29/30 |
| YOLOv8 V1 | 960 | Fine F2 | 0.061 | 47 | 139 | 13 | 25.27% | 78.33% | 38.21% | 55.16% | 26/30 |
| YOLOv8 V2 | 960 | Original F1 | 0.21 | 15 | 14 | 45 | 51.72% | 25.00% | 33.71% | 27.88% | 9/30 |
| YOLOv8 V2 | 960 | Original F2 | 0.05 | 46 | 90 | 14 | 33.82% | 76.67% | 46.94% | 61.17% | 20/30 |
| YOLOv8 V2 | 960 | Fine F2 | 0.038 | 47 | 141 | 13 | 25.00% | 78.33% | 37.90% | 54.91% | 23/30 |
| YOLO26s AdamW | 960 | Original F1 | 0.19 | 41 | 48 | 19 | 46.07% | 68.33% | 55.03% | 62.31% | 17/30 |
| YOLO26s AdamW | 960 | Original F2 | 0.13 | 47 | 82 | 13 | 36.43% | 78.33% | 49.74% | 63.69% | 21/30 |
| YOLO26s AdamW | 960 | Fine F2 | 0.16 | 42 | 61 | 18 | 40.78% | 70.00% | 51.53% | 61.22% | 17/30 |
