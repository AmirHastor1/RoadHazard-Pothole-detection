# Results

This document shows the results of every training run in the project as charts and confusion matrices. How each run was set up is described in [IMPLEMENTATION_WORKFLOW.md](IMPLEMENTATION_WORKFLOW.md), [TRAINING_V2.md](TRAINING_V2.md) and [TRAINING_V3.md](TRAINING_V3.md).

## Training runs

| Run | Model | Epochs | Who | Splits evaluated |
| --- | --- | --- | --- | --- |
| Initial | YOLO26n | 30 | Emina | validation |
| V1 | YOLO26n | 30 | Emina | validation |
| V2-A | YOLO26n | 100 (best 82) | Amer | validation, test |
| Dedup | YOLO26n | 87 (best 62) | Amir | validation, test (duplicates removed) |
| V3 | YOLO26s + fine-tuning | 100 (best 83) | Armin | validation, test |

All runs use the same public Kaggle pothole dataset, with images at 640 px. The runs do not all use exactly the same images:

- **Initial and V1** had no test split. Validation had 395 and 391 images, because a few images could not be read.
- **V2-A and V3** use identical splits (396 validation, 158 test images), so they can be compared directly.
- **Dedup** removed 157 images that appeared in more than one split, so its validation (296) and test (101) sets are smaller and different.

## Metrics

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

**What the charts show:**

- **V3 is the best model.** It has the highest validation scores on every metric, and on the same test set as V2-A its mAP50 rose from 0.762 to 0.776.
- **Longer training alone did not help.** V2-A trained for 100 epochs and did not beat the 30-epoch runs (Initial, V1). The larger model in V3 made the difference.
- **Recall stays around 0.70.** About 3 in 10 labelled potholes are still missed, mostly faint or shadowed ones. This is the main weakness.
- **V3 test recall (0.673) is lower than V2-A (0.702).** Ultralytics reports precision and recall at the confidence threshold with the best F1 score, which was higher for V3 (0.39). At a lower threshold V3 finds more potholes. mAP50, which covers all thresholds, is higher for V3.

## Training progress (Initial and V1)

The notebooks for the Initial and V1 runs kept the full training log, so validation scores can be shown for every epoch. The V2 and V3 logs were saved to Google Drive and are not in the repository.

![Validation mAP50 and recall per epoch](images/results/epochs_initial_v1.png)

Both runs were still improving slowly at epoch 30. This is why V2 trained for longer. V2 then showed that the scores level off around epoch 50–60.

## Confusion matrices

![Confusion matrices for every training run](images/results/confusion_matrices.png)

**How to read them.** The detector has one class, pothole. Each matrix compares the model's predictions (rows) with the labelled potholes (columns):

- **TP (true positive):** a labelled pothole the model found.
- **FN (false negative):** a labelled pothole the model missed.
- **FP (false positive):** a box where there is no labelled pothole, for example on a shadow, a patch or a manhole.
- **Background / background (n/a):** for object detection there is no fixed count of "empty road" areas, so this cell has no value.

**How they were made.** The original confusion matrix images from training were not saved in the repository, so these matrices were calculated from the reported precision (P), recall (R) and number of labelled potholes (N):

- TP = R × N
- FN = N − TP
- FP = TP × (1 − P) / P

The numbers are rounded to whole potholes. They match the reported precision and recall exactly, but they are not identical to the matrices Ultralytics draws during training. Ultralytics uses a fixed confidence threshold of 0.25 for its matrix, while precision and recall are reported at the threshold with the best F1 score.

**What they show:**

- In every run, **missed potholes (FN) outnumber false alarms (FP)**. The model is cautious: when it marks a pothole it is usually right, but it misses many. For road safety this is the more serious error, so the next improvements should raise recall.
- **V3 has the fewest false alarms** (213 on validation, against 273 for V1 and V2-A), which matches its higher precision.
- On the V2-A and V3 test set, V3 misses 194 potholes against 177 for V2-A at their reported thresholds. Lowering V3's confidence threshold (for example to 0.25, the default in the pipeline settings) trades some of its precision for higher recall.

## Summary

| | Best run | Value |
| --- | --- | --- |
| Highest test mAP50 (same test set) | V3 | 0.776 |
| Highest test precision | V3 | 0.793 |
| Highest test recall (same test set) | V2-A | 0.702 |
| Fewest false alarms (validation) | V3 | 213 |

V3 (YOLO26s with fine-tuning) is the model used in the project. The main remaining weakness is recall: about 3 in 10 potholes are missed, especially faint and shadowed ones.
