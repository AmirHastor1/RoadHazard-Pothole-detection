# Pothole Detection YOLOv8 · Version 1 · Joint YOLOv8s training

**Author** Amir Hastor  
**Date** 24 December 2026

[Training notebook](../training/Pothole_detection_YOLOv8_v1.ipynb) · [Five figures in PDF](YOLOv8_V1_results.pdf) · [Verified metrics](data/yolov8_v1/verified_metrics.csv)

YOLOv8 V1 found three more annotated potholes than V3 on Kaggle at 25% confidence. On Sarajevo roads, Fine-tuning V2 found **10 more potholes at 960 px with the same 34 incorrect boxes**. Of those ten additional matches, seven came from the apartments section.

## Training design

YOLOv8s started from COCO weights and trained in one stage at 640 px, with batches of four. The training set combined 1,423 Kaggle photos and 109 Sarajevo photos. The 396 Kaggle and 33 Sarajevo validation photos jointly determined checkpoint selection. Sarajevo contributed 7.1% of training images and 29 of 1,424 validation annotations. The combined validation score therefore mainly reflects performance on Kaggle.

All 100 epochs completed. The training log recorded 2 h 7 min 38 s. Validation mAP50–95 peaked at **47.75% in epoch 88** and finished at 47.40%. The saved model is `runs/yolov8_v1/joint_yolov8s/weights/best.pt`.

![Validation mAP and box losses](images/yolov8_v1/history.png)

## Common test results

The notebook evaluated all checkpoints again on the same files within each comparison. Kaggle used 158 photos with 593 annotated boxes. The Sarajevo split used 67 compressed photographs with 60 boxes. The reference checkpoints were [V3](TRAINING_V3.md) on Kaggle and [Fine-tuning V2 Stage 1](FINE_TUNING_V2.md) on Sarajevo. The latter was trained at 960 px. Evaluating YOLOv8 V1 at 960 px changes inference resolution only.

| Test set | Detector | px | Precision | Recall | F1 | F2 | mAP50 | mAP50–95 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Kaggle | YOLOv8 V1 | 640 | 71.62% | 73.19% | 72.39% | 72.87% | 75.30% | 44.87% |
| Kaggle | V3 | 640 | 70.89% | 72.68% | 71.77% | 72.32% | 77.32% | 49.23% |
| Sarajevo | YOLOv8 V1 | 640 | 44.00% | 36.67% | 40.00% | 37.93% | 39.07% | 17.68% |
| Sarajevo | FT2 | 640 | 54.55% | 50.00% | 52.17% | 50.85% | 40.82% | 18.22% |
| Sarajevo | YOLOv8 V1 | 960 | 42.37% | 41.67% | 42.02% | 41.81% | 35.83% | 15.30% |
| Sarajevo | FT2 | 960 | 50.72% | 58.33% | 54.26% | 56.63% | 44.45% | 17.82% |

Precision, recall, F1 and F2 use confidence 0.25 and one-to-one matching at IoU ≥ 0.50. F2 gives missed annotations greater weight. Ultralytics computes mAP across confidence thresholds. The small fixed-threshold advantage on Kaggle did not carry over to mAP. V3 led by 4.36 percentage points on mAP50–95.

## Confusion matrices

The box counts below come directly from the [per-photo records](data/yolov8_v1/test_photos.csv). In descending confidence order, each prediction can match one remaining annotation. Unmatched predictions include duplicates and incorrectly located boxes. Unmatched annotations are misses. There is no fixed number of possible background boxes, so true negatives are undefined at this level.

![Detection confusion matrices for both datasets](images/yolov8_v1/detection_matrix.png)

For the separate **photo-level** question, any box makes the photo positive. This measures whether the system raises an alert, even when it places the box incorrectly. At 960 px, YOLOv8 V1 flagged 27 of 37 positive photos, but only 21 contained a correctly matched prediction. It correctly left 19 of 30 negative photos unflagged. Kaggle has no negative photos, so specificity cannot be estimated there.

![Photo presence confusion matrices for Sarajevo](images/yolov8_v1/photo_matrix.png)

## How much recall costs

The notebook selected thresholds separately on the 33 Sarajevo validation photos, then measured their effects on test. Both YOLOv8 V1 resolutions reached the highest validation F2 at 0.05, the lowest threshold examined.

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

## Road sections and interpretation

![Correct boxes by Sarajevo road section](images/yolov8_v1/sections.png)

At 640 px, YOLOv8 V1 missed 21 of 30 annotations in `apartments` and eight of 12 in `brick`. Together these sections accounted for 29 of 38 misses. Increasing resolution recovered three annotations overall, with no gain in `apartments`. The [section table](data/yolov8_v1/test_sections.csv) covers every evaluated threshold.

**Conclusion.** Fine-tuning V2 remains the stronger Sarajevo reference. YOLOv8 V1 changed architecture, training sequence, batch size and training resolution together. These results cannot isolate the cause of the difference. The [Version 2 comparison](YOLOV8_V2.md#sarajevo-comparison) measures the staged approach on the same test files. A follow-up sweep at 960 px selected 0.154 by validation F1. It retained 38 matches and reduced incorrect boxes from 59 to 56 compared with 0.15.

The public split retains the [known cross-split duplicates](IMPLEMENTATION_WORKFLOW.md). The Sarajevo labels were reviewed in earlier experiments, and several frames can show the same physical pothole. A new, independently labelled drive would provide a stronger deployment check. Threshold choices should remain based on validation.

## Experiment files

[Training history](data/yolov8_v1/training_history.csv) · [Validation threshold sweep](data/yolov8_v1/validation_thresholds.csv) · [Selected settings](data/yolov8_v1/selection.json) · [Original test summary](data/yolov8_v1/test_comparison.csv)
