# Training V3 Recall Optimization

**Author**  Amir

**23 December 2026** · 1 YOLO26s checkpoint · 396 validation photos · 158 Kaggle and 67 Sarajevo test photos

Optimized inference found **19 additional potholes on Kaggle** and **nine more in Sarajevo** with Armin's original V3 weights. The gain came with 53 additional incorrect boxes on Kaggle and 52 in Sarajevo. On the Sarajevo roads, that amounts to almost six extra false detections for each additional pothole found.

This experiment changes inference settings only. The original V3 checkpoint stays unchanged throughout, with no training or fine-tuning.

## Common test results

All three methods used the same checkpoint. The default ran the original photo at 640 px with 25% confidence. The second method lowered confidence to 17%. V3 optimized combined three views of the photo and used 29.9% confidence. Both alternatives were selected on Kaggle validation and then applied unchanged to both test sets.

| Test set and method | Correct boxes | Incorrect boxes | Missed annotations | Precision | Recall | F1 | F2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Kaggle · V3 default | 431 | 177 | 162 | **70.89%** | 72.68% | **71.77%** | 72.32% |
| Kaggle · confidence only | 446 | 244 | 147 | 64.64% | 75.21% | 69.52% | 72.83% |
| Kaggle · V3 optimized | **450** | 230 | **143** | 66.18% | **75.89%** | 70.70% | **73.72%** |
| Sarajevo · V3 default | 17 | 58 | 43 | **22.67%** | 28.33% | 25.19% | 26.98% |
| Sarajevo · confidence only | 19 | 86 | 41 | 18.10% | 31.67% | 23.03% | 27.54% |
| Sarajevo · V3 optimized | **26** | 110 | **34** | 19.12% | **43.33%** | **26.53%** | **34.57%** |

On Kaggle, lowering confidence alone accounted for 15 of the 19 additional detections. Optimized inference found four more and produced 14 fewer incorrect boxes than that simpler approach. On Sarajevo photos, the additional views recovered seven more annotations than lowering confidence alone, at a cost of 24 more incorrect boxes.

The [original V3 report](TRAINING_V3.md) gives 67.3% Kaggle test recall at the operating point selected by Ultralytics for F1. The recall experiment measured the original checkpoint again at a fixed 25% confidence using the same matching procedure for all three methods. The comparable gain was **3.20 percentage points** on Kaggle and **15.00 points** in Sarajevo. The recall experiment did not measure mAP or inference speed.

## How the settings were selected

The [Kaggle dataset](https://www.kaggle.com/datasets/anggadwisunarto/potholes-detection-yolov8) contains 1,977 images. The recall experiment reproduced the V3 split by sorting the training filenames and sampling 10% with seed 42. This left 1,423 training photos, 396 original validation photos with 1,395 boxes and 158 test photos with 593 boxes. The training photos were excluded from the search. Preserving the original split also retains the cross-split duplicates documented in [the implementation workflow](IMPLEMENTATION_WORKFLOW.md).

The search maximised recall subject to two limits on validation. Precision could fall by at most five percentage points from 75.26%, and F2 had to equal or exceed the baseline of 76.47%. F2 gives a missed annotation four times the weight of an incorrect box in the denominator, using `5 TP / (5 TP + 4 FN + FP)`. Ties favoured higher F2, fewer views, smaller inputs and then a higher confidence threshold.

| Validation method | Confidence | Correct boxes | Incorrect boxes | Missed annotations | Precision | Recall | F2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| V3 default | 25.0% | 1,071 | 352 | 324 | 75.26% | 76.77% | 76.47% |
| Confidence only | 17.0% | 1,118 | 469 | 277 | 70.45% | 80.14% | 78.00% |
| V3 optimized | 29.9% | 1,132 | 470 | 263 | 70.66% | **81.15%** | **78.81%** |

![Recall by confidence and precision versus recall on the Kaggle validation photos](images/training_v3_recall_optimization/validation.png)

The search covered seven input sizes from 640 to 1,408 px, four lighting treatments and three layouts. Each of those 84 combinations used two thresholds for merging overlapping boxes. Including the original single view gave 169 configurations. Evaluating 950 confidence thresholds for each produced **160,550 validation results**. Neither the 2 × 2 nor the 3 × 3 crop layout met both validation limits.

## Selected image processing

1. Detect potholes in the original photo at 640 px.
2. Enhance local contrast with CLAHE on the lightness channel. Run the full photo at 768 px, then run its horizontal mirror at the same size.
3. Map all boxes back to the original coordinates. Merge overlapping predictions using non-maximum suppression at 0.50 IoU and keep scores above 0.299.

For evaluation, each prediction was matched in descending confidence order to the remaining annotation with the highest overlap. A match required an intersection over union (IoU) of at least 0.50. Each annotation could be matched once. Duplicate detections and unmatched predictions on positive photos count as incorrect boxes.

## Sarajevo road sections and false alarms

The [revised Sarajevo test set](FINE_TUNING_V1.md) contains 60 annotations across 37 positive photos and 30 photos with no annotations. An alarm means at least one detection on a negative photo. The Kaggle test set has no negative photos.

| Method | Positive photos with a hit / 37 | Negative photos with an alarm / 30 |
|---|---:|---:|
| V3 default | 13 | 15 |
| Confidence only | 15 | 16 |
| V3 optimized | 19 | 22 |

| Road section | Annotations | V3 found | Optimized found | V3 incorrect boxes | Optimized incorrect boxes |
|---|---:|---:|---:|---:|---:|
| `apartments` | 30 | 3 | 9 | 31 | 64 |
| `brick` | 12 | 3 | 6 | 4 | 8 |
| Other five sections | 18 | 11 | 11 | 23 | 38 |
| **Total** | **60** | **17** | **26** | **58** | **110** |

The two sections with the most misses in Fine-tuning V1 accounted for the entire recall gain. On the other five sections, optimized inference added 15 incorrect boxes without finding another annotation. Counts refer to labelled instances in photos. The same physical pothole can appear in several frames.

The increase from 15 to 22 negative photos with alarms makes the current settings difficult to justify for automatic reporting in Rupolov. The team had also reviewed and revised the Sarajevo labels during earlier experiments. A separate drive with independently prepared labels would provide a stronger check before deployment.

## Experiment record

The [Training V3 Recall Optimization notebook](../training/Pothole_detection_training_v3_recall_optimization.ipynb) ran locally on an NVIDIA GeForce RTX 3050 Ti Laptop GPU with PyTorch 2.6.0+cu124, Ultralytics 8.4.244 and OpenCV 4.11.0. The experiment produced no new weights. Reproducing the result requires Armin's `best_model_armin.pt`, the settings in `selection.json` and the notebook's image processing and merging steps.

The notebook saves the original split, validation curves, selected settings, test summaries and per-photo counts in `runs/training_v3_recall_optimization/`. The files `Kaggle_photos.csv` and `Sarajevo_photos.csv` contain counts for each method. The Sarajevo manifest links filenames to road sections.

The [Training V3 Recall Optimization archive on Google Drive](https://drive.google.com/drive/folders/1bgqZKGPftkWJf-P7iEcmgAJ4T_xWZuZL?usp=sharing) includes the original V3 checkpoint, the executed notebook, dataset labels, selected settings and full validation and test results. The archive excludes the source photographs.
