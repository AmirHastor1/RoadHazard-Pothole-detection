# Pothole Detection YOLOv8

**Author** Amir Hastor

**Date** 24 December 2026

- [Version 1 notebook](../training/Pothole_detection_YOLOv8_v1.ipynb)
- [Version 2 notebook](../training/Pothole_detection_YOLOv8_v2.ipynb)

Version 1 trained YOLOv8s on Kaggle and Sarajevo photos together. Version 2 trained on Kaggle first, then fine-tuned on Sarajevo. At the confidence thresholds selected by validation F1, Version 2 found **46 of 60** Sarajevo potholes, compared with 38 for Version 1 and 42 for Armin’s Fine-tuning V2. At a fixed confidence of 0.25, Armin’s model had the highest recall. [Fine-tuning V2 report](FINE_TUNING_V2.md)

## Dataset splits

| Dataset | Train | Validation | Test | Split method |
|---|---:|---:|---:|---|
| Kaggle | 1,423 | 396 | 158 | Original split procedure with seed 42 |
| Sarajevo | 109 | 33 | 67 | Separate road sections |

## Version 1. Joint training

YOLOv8s started from COCO weights and trained in one stage at 640 px, with batches of four. The training set combined 1,423 Kaggle photos and 109 Sarajevo photos. The 396 Kaggle and 33 Sarajevo validation photos jointly determined checkpoint selection. Sarajevo contributed 7.1% of training images and 29 of 1,424 validation annotations. The combined validation score therefore mainly reflects performance on Kaggle.

All 100 epochs completed. The training log recorded 2 h 7 min 38 s. Validation mAP50–95 peaked at **47.75% in epoch 88** and finished at 47.40%. The saved model is `runs/yolov8_v1/joint_yolov8s/weights/best.pt`.

![Validation mAP and box losses](images/yolov8_v1/history.png)

## Version 2. Kaggle training and Sarajevo fine-tuning

Version 2 started from COCO-pretrained YOLOv8s, used the public split from Training V3, and adapted the best public checkpoint using Armin’s two-stage approach. [Training V3 report](TRAINING_V3.md)

| Training stage | Resolution | Batch | Epochs completed | Best logged validation mAP50–95 | Peak epoch |
|---|---:|---:|---:|---:|---:|
| Kaggle | 640 | 4 | 100/100 | 49.02% | 92 |
| Sarajevo Stage 1 | 960 | 2 | 28/50 | 16.31% | 13 |
| Sarajevo Stage 2 | 960 | 2 | 10/20 | 16.50% | 2 |

Stage 1 froze the first ten layers and used AdamW with an initial learning rate of 0.0002 and mosaic probability 0.5. Stage 2 unfroze the model, lowered the learning rate to 0.00005 and disabled mosaic.

![Public training and local fine-tuning curves](images/yolov8_comparison/training.png)

### Checkpoint selection

The separate validation pass ranked the saved checkpoints differently from the peak training logs. Stage 1 scored 32.49% mAP50 and 16.00% mAP50–95. Stage 2 scored 31.80% and 14.99%. The notebook selected **Stage 1** by validation mAP50–95 and copied its weights to `runs/yolov8_v2/selected/best.pt`.

## Kaggle test results

All three public comparisons used 158 photos, 593 boxes, 640 px and 0.25 confidence. The Version 2 row measures the public checkpoint before either Sarajevo stage.

| Model | Found | False boxes | Missed | Precision | Recall | F1 | mAP50 | mAP50–95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| YOLOv8 Version 1 | 434 | 172 | 159 | 71.62% | 73.19% | 72.39% | 75.30% | 44.87% |
| YOLOv8 Version 2, Kaggle | 444 | 173 | 149 | 71.96% | 74.87% | 73.39% | 76.73% | 45.91% |
| Armin’s YOLO26s V3 | 431 | 177 | 162 | 70.89% | 72.68% | 71.77% | 77.32% | 49.23% |

The public YOLOv8s checkpoint found 13 more boxes than V3 at this cutoff. V3 retained the highest mAP across IoU thresholds. Applied directly to Sarajevo at 640 px, the public YOLOv8s checkpoint found only 16 of 60 potholes and produced 60 false boxes.

## Sarajevo comparison

All three detectors saw the same 67 compressed test photos at 960 px. There were 60 annotated potholes in 37 photos and 30 photos without potholes. A prediction could match one unused annotation at IoU ≥ 0.50. False boxes count unmatched detections. Negative alerts count distinct empty photos with at least one detection.

Armin’s reference is the YOLO26s Fine-tuning V2 checkpoint evaluated again on these files. His original report used different image encodings and recorded 34 matches at 0.25. The shared evaluation recorded 35.

### Fixed confidence

![Three panels comparing average precision and recall](images/yolov8_comparison/default.png)

| Detector | Found | False boxes | Missed | Precision | Recall | F1 | Negative alerts |
|---|---:|---:|---:|---:|---:|---:|---:|
| YOLOv8 Version 1 | 25 | 34 | 35 | 42.37% | 41.67% | 42.02% | 11/30 |
| YOLOv8 Version 2 | 9 | 6 | 51 | 60.00% | 15.00% | 24.00% | 4/30 |
| Armin’s Fine-tuning V2 | 35 | 34 | 25 | 50.72% | 58.33% | 54.26% | 15/30 |

Version 2 had the highest mAP50 (48.32%) and mAP50–95 (19.68%). These metrics reflect performance across confidence levels. Many correct detections scored below 0.25, which explains why recall at that cutoff was only 15%.

### Confidence selected on validation

The follow-up evaluation tested 500 thresholds from 0.001 to 0.500 in steps of 0.001 on the 33 validation photos. Each detector used its own maximum-validation-F1 threshold. The table reports test performance at those thresholds. The sweep changed only the inference settings.

![Three panels comparing detections, false boxes and F2](images/yolov8_comparison/thresholds.png)

| Detector | Cutoff | Found | False boxes | Missed | Precision | Recall | F1 | F2 | Negative alerts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| YOLOv8 Version 1 | 0.154 | 38 | 56 | 22 | 40.43% | 63.33% | 49.35% | 56.89% | 15/30 |
| YOLOv8 Version 2 | 0.063 | 46 | 64 | 14 | 41.82% | 76.67% | 54.12% | 65.71% | 19/30 |
| Armin’s Fine-tuning V2 | 0.171 | 42 | 52 | 18 | 44.68% | 70.00% | 54.55% | 62.87% | 17/30 |

The original Version 2 grid selected 0.21 for validation F1 (15 matches and 14 false boxes on test) and 0.05 for validation F2. At 0.05 it found 46 potholes with 90 false detections. The finer sweep also found 46 potholes and reduced false detections by 26. Maximising validation F2 instead selected 0.038, finding just one additional pothole with 77 more false boxes than at 0.063.

## Version 1 diagnostics

### Inference at 640 px

The Version 1 notebook also measured both checkpoints at 640 px and 0.25 confidence. The 960 px results use a different inference resolution with the same Version 1 checkpoint.

| Detector | px | Precision | Recall | F1 | F2 | mAP50 | mAP50?95 |
|---|---:|---:|---:|---:|---:|---:|---:|
| YOLOv8 V1 | 640 | 44.00% | 36.67% | 40.00% | 37.93% | 39.07% | 17.68% |
| FT2 | 640 | 54.55% | 50.00% | 52.17% | 50.85% | 40.82% | 18.22% |

### Confusion matrices

The box counts below come directly from the per-photo records. In descending confidence order, each prediction can match one remaining annotation. Unmatched predictions include duplicates and incorrectly located boxes. Unmatched annotations are misses. There is no fixed number of possible background boxes, so true negatives are undefined at this level.

![Detection confusion matrices for both datasets](images/yolov8_v1/detection_matrix.png)

For the separate **photo-level** question, any box makes the photo positive. This measures whether the system raises an alert, even when it places the box incorrectly. At 960 px, YOLOv8 V1 flagged 27 of 37 positive photos, but only 21 contained a correctly matched prediction. It correctly left 19 of 30 negative photos unflagged. Kaggle has no negative photos, so specificity cannot be estimated there.

![Photo presence confusion matrices for Sarajevo](images/yolov8_v1/photo_matrix.png)

### Original threshold sweep

The Version 1 notebook selected thresholds separately on the 33 Sarajevo validation photos, then measured their effects on test. Both YOLOv8 V1 resolutions reached the highest validation F2 at 0.05, the lowest threshold examined.

![Validation precision, recall, F1 and F2](images/yolov8_v1/thresholds.png)

| Sarajevo detector | Rule | Confidence | Found / 60 | Missed | Incorrect boxes | Negative photos flagged / 30 | Precision | Recall | F2 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| YOLOv8 V1 · 640 | Fixed | 0.25 | 22 | 38 | 28 | 10 | 44.00% | 36.67% | 37.93% |
| YOLOv8 V1 · 640 | Validation F2 | 0.05 | 47 | 13 | 138 | 20 | 25.41% | 78.33% | 55.29% |
| YOLOv8 V1 · 960 | Fixed | 0.25 | 25 | 35 | 34 | 11 | 42.37% | 41.67% | 41.81% |
| YOLOv8 V1 · 960 | Validation F1 | 0.15 | 38 | 22 | 59 | 16 | 39.18% | 63.33% | 56.38% |
| YOLOv8 V1 · 960 | Validation F2 | 0.05 | 48 | 12 | 172 | 29 | 21.82% | 80.00% | 52.17% |
| FT2 · 640 | Validation F2 | 0.09 | 48 | 12 | 67 | 21 | 41.74% | 80.00% | 67.61% |

At the same 80% recall, FT2 at 640 px produced **105 fewer incorrect boxes** than YOLOv8 V1 at 960 px. These settings differ in resolution and threshold. They illustrate the review workload for two configurations that reached the same recall. YOLOv8 V1 at 0.05 would flag 29 of 30 negative photos at 960 px, a poor fit for automatic reporting.

The finer sweep selected 0.154 by validation F1 for Version 1 at 960 px. It retained 38 matches and reduced incorrect boxes from 59 to 56 compared with 0.15.

### Road sections

![Correct boxes by Sarajevo road section](images/yolov8_v1/sections.png)

At 640 px, YOLOv8 V1 missed 21 of 30 annotations in `apartments` and eight of 12 in `brick`. Together these sections accounted for 29 of 38 misses. Increasing resolution recovered three annotations overall, with no gain in `apartments`.

## Findings and limitations

For a reviewer prioritising recall, Version 2 at **0.063** had the highest test F2 among the three validation-F1 settings. Armin’s model at **0.171** required reviewing 12 fewer incorrect boxes and had a slightly higher F1. Both flagged more than half the negative photos, which limits automatic reporting.

Training resolution, batch size and local adaptation differed across runs. The comparison measures complete training approaches. It cannot isolate architecture alone. The fine sweep followed inspection of the initial test results, so these are exploratory findings. New road sections would provide an independent check of the settings.

The public split retains the [known cross-split duplicates](IMPLEMENTATION_WORKFLOW.md). The Sarajevo labels were reviewed in earlier experiments, and several frames can show the same physical pothole. A new, independently labelled drive would provide a stronger deployment check. Threshold choices should remain based on validation.

## Experiment files

The archive contains the completed YOLOv8 V1 and V2 runs, model checkpoints, datasets, CSV results, and PDF figures. [YOLOv8 experiment archive on Google Drive](https://drive.google.com/drive/folders/1tV3S_e0Fvsy-TJ13BHHso1RGc7w23FyR?usp=sharing)
