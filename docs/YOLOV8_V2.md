# Pothole Detection YOLOv8 · Version 2

**Author** Amir Hastor  
**Date** 24 December 2026  
**Notebook** [Kaggle training and Sarajevo fine-tuning](../training/Pothole_detection_YOLOv8_v2.ipynb)  
**Results** [Comparison figures (PDF)](YOLOv8_comparison.pdf) · [Combined measurements (CSV)](data/yolov8_comparison.csv)

**Version 2 found 46 of 60 Sarajevo potholes** at the confidence threshold selected by validation F1. [Version 1](YOLOV8_V1.md) found 38 and [Armin’s Fine-tuning V2](FINE_TUNING_V2.md) found 42. The extra coverage came with more false detections. At a fixed 25% confidence, Armin’s model had the highest recall.

## Training design

Version 1 mixed Kaggle and Sarajevo images from the first epoch. Version 2 started from COCO-pretrained YOLOv8s, followed the public split from [Training V3](TRAINING_V3.md), then adapted the best public checkpoint to Sarajevo using Armin’s two-stage approach.

| Dataset | Train | Validation | Test | Split method |
|---|---:|---:|---:|---|
| Kaggle | 1,423 | 396 | 158 | Original split procedure with seed 42 |
| Sarajevo | 109 | 33 | 67 | Separate road sections |

| Training stage | Resolution | Batch | Epochs completed | Best logged validation mAP50–95 | Peak epoch |
|---|---:|---:|---:|---:|---:|
| [Kaggle](data/yolov8_v2/kaggle_yolov8s.csv) | 640 | 4 | 100/100 | 49.02% | 92 |
| [Sarajevo Stage 1](data/yolov8_v2/sarajevo_stage1.csv) | 960 | 2 | 28/50 | 16.31% | 13 |
| [Sarajevo Stage 2](data/yolov8_v2/sarajevo_stage2.csv) | 960 | 2 | 10/20 | 16.50% | 2 |

Stage 1 froze the first ten layers and used AdamW with an initial learning rate of 0.0002 and mosaic probability 0.5. Stage 2 unfroze the model, lowered the learning rate to 0.00005 and disabled mosaic.

![Public training and local fine-tuning curves](images/yolov8_comparison/training.png)

### Checkpoint selection

The [separate validation pass](data/yolov8_v2/stage_validation.csv) ranked the saved checkpoints differently from the peak training logs. Stage 1 scored 32.49% mAP50 and 16.00% mAP50–95. Stage 2 scored 31.80% and 14.99%. The notebook selected **Stage 1** by validation mAP50–95 and copied its weights to `runs/yolov8_v2/selected/best.pt`.

## Kaggle test before local fine-tuning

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

## Findings and limitations

For a reviewer prioritising recall, Version 2 at **0.063** had the highest test F2 among the three validation-F1 settings. Armin’s model at **0.171** required reviewing 12 fewer incorrect boxes and had a slightly higher F1. Both flagged more than half the negative photos, which limits automatic reporting.

Training resolution, batch size and local adaptation differed across runs. The comparison measures complete training approaches. It cannot isolate architecture alone. The fine sweep followed inspection of the initial test results, so these are exploratory findings. New road sections would provide an independent check of the settings.

## Experiment files

[Notebook results](data/yolov8_v2/test_comparison.csv) · [Per-photo counts](data/yolov8_v2/test_photos.csv) · [Road sections](data/yolov8_v2/test_sections.csv) · [Fine validation sweep](data/yolov8_v2/fine_validation.csv) · [Fine test results](data/yolov8_v2/fine_test.csv) · [Version 1 follow-up](data/yolov8_v1/fine_test.csv)
