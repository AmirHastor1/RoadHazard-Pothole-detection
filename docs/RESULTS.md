# Results

Results of the model trained on the public Kaggle dataset, then fine-tuned on the team's own Sarajevo photos, and a comparison with YOLOv8. Setup details are in [IMPLEMENTATION_WORKFLOW.md](IMPLEMENTATION_WORKFLOW.md).

## Contents

1. [Kaggle dataset](#part-1-kaggle-dataset)
   - [Training runs](#training-runs) · [Metrics](#metrics) · [Training progress](#training-progress) · [Confusion matrices](#confusion-matrices)
2. [Sarajevo photos (Fine-tuning V2)](#part-2-sarajevo-photos-fine-tuning-v2)
   - [Comparison](#comparison-on-the-sarajevo-test-set) · [Training curves](#training-curves-fine-tuning-v2) · [Confidence threshold](#choosing-the-confidence-threshold) · [Confusion matrices](#confusion-matrices-1) · [Road sections](#results-per-road-section) · [Size classification](#pothole-size-classification-fine-tuning-v2)
3. [YOLOv8 comparison](#part-3-yolov8-comparison)
   - [Kaggle test set](#kaggle-test-set) · [Sarajevo test set](#sarajevo-test-set)
4. [Final results](#final-results)

## Part 1. Kaggle dataset

### Training runs

| Run | What changed | Model | Who |
| --- | --- | --- | --- |
| **Initial** | First baseline | YOLO26n, 30 epochs | Emina |
| **V1** | Pipeline with pothole size classification | YOLO26n, 30 epochs | Emina |
| **V2** | Repaired images, new test split, 100 epochs | YOLO26n | Amer |
| **V3** | Larger model, stronger regularisation and augmentation | YOLO26s | Armin |

V2 and V3 use the same validation (396 images) and test (158 images) sets, so they compare directly. Initial and V1 had no test set.

### Metrics

| Run | Split | Precision | Recall | mAP50 | mAP50-95 |
| --- | --- | ---: | ---: | ---: | ---: |
| Initial | val | 0.777 | 0.706 | 0.794 | 0.531 |
| V1 | val | 0.776 | 0.700 | 0.786 | 0.528 |
| V2 | val | 0.786 | 0.718 | 0.779 | 0.516 |
| V2 | test | 0.780 | **0.702** | 0.762 | 0.480 |
| **V3** | val | **0.826** | **0.724** | **0.805** | **0.534** |
| **V3** | test | **0.793** | 0.673 | **0.776** | **0.494** |

![Validation metrics](images/results/metrics_val.png)

![Test metrics](images/results/metrics_test.png)

- **V3 is the best model.** On the shared test set its mAP50 rose from 0.762 (V2) to 0.776.
- **Longer training did not help.** V2 trained for 100 epochs and did not beat the 30-epoch runs. The larger model in V3 made the difference.
- **Recall stays around 0.70:** about 3 in 10 potholes are missed, mostly faint or shadowed ones.
- V3's lower test recall comes from a higher reporting threshold (0.39), not a weaker model. Its mAP50, which covers all thresholds, is higher.

### Training progress

Only the Initial and V1 notebooks kept per-epoch logs. Both were still improving at epoch 30, which is why V2 trained longer.

![Validation mAP50 and recall per epoch](images/results/epochs_initial_v1.png)

### Confusion matrices

![Confusion matrices](images/results/confusion_matrices.png)

- **TP:** pothole found. **FN:** pothole missed. **FP:** box where there is no pothole (shadow, patch, manhole).
- The background/background cell has no value in object detection.
- The original matrices were not saved, so these were calculated from precision (P), recall (R) and the number of labelled potholes (N): TP = R × N, FN = N − TP, FP = TP × (1 − P) / P.

**In every run, missed potholes outnumber false alarms.** When the model marks a pothole it is usually right, but it misses many. V3 has the fewest false alarms.

## Part 2. Sarajevo photos (Fine-tuning V2)

Fine-tuning V2 (Armin) adapted V3 to 209 Sarajevo photos, split by road section into 109 training, 33 validation and 67 test photos. The test set has 60 labelled potholes in 37 photos, plus 30 photos of roads without potholes. It trained at 960 px with the first layers frozen. Details are in [FINE_TUNING_V2.md](FINE_TUNING_V2.md).

These photos are much harder than the Kaggle ones, so the scores are not comparable with Part 1.

### Comparison on the Sarajevo test set

![Sarajevo test set at 25% confidence](images/results/fine_tuning_v2/test_comparison.png)

| Model | Found / 60 | Incorrect boxes | Recall | Precision | F1 | mAP50 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| V3 (no local training) | 17 | 58 | 28% | 23% | 25% | 15% |
| Fine-tuning V1 | 18 | **10** | 30% | **64%** | 41% | 43% |
| **Fine-tuning V2** | **34** | 36 | **57%** | 49% | **52%** | **46%** |

Fine-tuning V2 **doubled the number of potholes found** and has the best overall scores. Fine-tuning V1 makes fewer false alarms, but misses 42 of 60 potholes.

### Training curves (Fine-tuning V2)

All charts from here to the end of Part 2 show **Fine-tuning V2** (Stage 1) only. These curves were saved by Ultralytics during training at `960 px` (`batch=8`, first 10 backbone layers frozen, `lr0=2e-4`), with metrics measured on the 33 Sarajevo validation photos.

![Fine-tuning V2 training curves](images/results/fine_tuning_v2/ultralytics_results.svg)

- **Stage 1 (`freeze=10`):** validation metrics climbed cleanly to **epoch 7** (validation mAP50 **32.1%** on the PR curve / 30.8% fused, mAP50-95 **15.7%**), avoiding the epoch-1 collapse seen in Fine-tuning V1. After epoch 7 the model began to overfit the 109 training photos, and early stopping ended Stage 1 at **epoch 22** (4.14 min on T4).
- **Stage 2 (`freeze=0`, `lr0=5e-5`):** unfreezing the full network immediately peaked at epoch 1 with lower validation mAP50-95 (15.4% vs. 15.7%), so the automatic validation gate kept **Stage 1**.

| Precision–recall curve (Fine-tuning V2) | F1 vs. confidence (Fine-tuning V2) |
| --- | --- |
| ![Precision-recall curve](images/results/fine_tuning_v2/ultralytics_BoxPR_curve.svg) | ![F1 vs confidence](images/results/fine_tuning_v2/ultralytics_BoxF1_curve.svg) |

On the validation curves, Ultralytics' PR curve reaches **32.1% mAP50** and the F1 curve peaks at **39.9%** around confidence **0.335** (the separate greedy IoU ≥ 0.50 sweep below tests finer thresholds down to 0.05 to favour recall).

### Choosing the confidence threshold

A lower threshold finds more potholes but also gives more false alarms. The threshold was chosen on validation, so the test set stayed unseen.

![Validation threshold sweep](images/results/fine_tuning_v2/val_threshold_sweep.png)

### Confusion matrices

These use the actual test counts, not values calculated from precision and recall.

![Confusion matrices at three thresholds](images/results/fine_tuning_v2/test_confusion_matrices.png)

| Threshold | Found | Missed | Incorrect | Roads without potholes with a false alarm |
| --- | ---: | ---: | ---: | ---: |
| 0.25 (default) | 34 | 26 | 36 | 14/30 |
| 0.21 (best F1) | 38 | 22 | 50 | 17/30 |
| 0.11 (best F2, favours recall) | 47 | 13 | 105 | 22/30 |

At 0.11 the model finds almost 8 of 10 potholes, but makes two incorrect boxes for every correct one.

### Results per road section

![Potholes found per road section](images/results/fine_tuning_v2/recall_by_section.png)

Every pothole was found in four sections. Most misses are in `apartments` and `brick`, where potholes are small or blend into the road texture. Both improved on Fine-tuning V1: `apartments` from 5 to 14 of 30, `brick` from 1 to 4 of 12.

### Pothole size classification (Fine-tuning V2)

To validate severity grading (**Small, Medium, Large, Critical**) on the 34 test potholes correctly localized by Fine-tuning V2 at `conf=0.25` (IoU ≥ 0.50), predicted boxes were classified using the Sarajevo Phase 1 area-share cutoffs (`0.304% / 0.740% / 1.439%`, matching `annotation-editor/editor.py`) and compared against the ground-truth boxes. Because no manual `<pothole_size>` XML labels were included in the exported test split, ground-truth size classes were computed from the human-drawn YOLO `.txt` boxes (measuring how accurately predicted box geometry preserves the severity tier); predicted Pascal VOC `.xml` files with `<pothole_size>` tags were also exported for direct review in the Annotation Editor.

![Size classification confusion matrix (Fine-tuning V2)](images/results/fine_tuning_v2/size_confusion_matrix.png)

| Size class | Support | Predicted | Correct | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Small | 8 | 11 | 7 | 63.6% | 87.5% | 73.7% |
| Medium | 23 | 20 | 18 | 90.0% | 78.3% | 83.7% |
| Large | 3 | 3 | 2 | 66.7% | 66.7% | 66.7% |
| Critical | 0 | 0 | 0 | — | — | — |

- **Exact size-class accuracy:** **79.4%** (27 of 34 matched potholes), with **74.7% macro-F1** across the three present classes.
- **Within ±1 size class:** **100.0%** (34 of 34) — no matched pothole was misclassified by more than one severity tier (mean absolute tier error: **0.21 classes**).
- The small bias leans slightly conservative (4 of 7 errors placed a Medium pothole into Small, reflecting slightly tighter predicted boxes around faint edges). Real-world centimetre accuracy still requires tape-measure validation (Phase 2) or manual `<pothole_size>` XML ground truth.

## Part 3. YOLOv8 comparison

Amir trained YOLOv8s, an older YOLO architecture, to check whether a different model does better. Both versions use the same Kaggle and Sarajevo splits as above. Details are in [YOLOV8.md](YOLOV8.md).

| Version | How it was trained |
| --- | --- |
| **YOLOv8 V1** | Kaggle and Sarajevo photos together, in one training |
| **YOLOv8 V2** | Kaggle first, then fine-tuned on Sarajevo, the same way as Fine-tuning V2 |

### Kaggle test set

158 photos, 593 potholes, 25% confidence. For YOLOv8 V2 this is the model before the Sarajevo fine-tuning. All three models were measured again in the same way, so the V3 numbers differ slightly from Part 1.

| Model | Found | False boxes | Recall | Precision | mAP50 | mAP50-95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| YOLOv8 V1 | 434 | **172** | 73.2% | 71.6% | 75.3% | 44.9% |
| YOLOv8 V2 | **444** | 173 | **74.9%** | **72.0%** | 76.7% | 45.9% |
| V3 (YOLO26s) | 431 | 177 | 72.7% | 70.9% | **77.3%** | **49.2%** |

On Kaggle all three are close. YOLOv8 finds a few more potholes, while V3 places its boxes most precisely (highest mAP50-95).

### Sarajevo test set

Each model uses its own confidence threshold, chosen on the validation photos (best F1). Test photos at 960 px.

![YOLOv8 and Fine-tuning V2 on the Sarajevo test set](images/yolov8_comparison/thresholds.png)

| Model | Threshold | Found / 60 | False boxes | Recall | F1 | Roads without potholes with a false alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| YOLOv8 V1 | 0.154 | 38 | 56 | 63% | 49% | 15/30 |
| **YOLOv8 V2** | 0.063 | **46** | 64 | **77%** | 54% | 19/30 |
| Fine-tuning V2 (YOLO26s) | 0.171 | 42 | **52** | 70% | **55%** | 17/30 |

- **Training on Kaggle first, then Sarajevo, works better** than mixing both datasets: YOLOv8 V2 found 46 potholes, V1 38. In joint training the 109 Sarajevo photos make up only 7% of the data, so the model learns them poorly.
- **YOLOv8 V2 finds the most potholes**, but with more false alarms. Fine-tuning V2 has slightly fewer false boxes and the best F1, so the two are close overall.
- These numbers come from a new, shared evaluation of all three models, so Fine-tuning V2 differs slightly from Part 2.

## Final results

**Initial training and V1: a working baseline**

YOLO26n on the Kaggle dataset reached validation mAP50 0.79. V1 added a Small/Medium/Large/Critical rating based on how much of the photo each box covers.

**V2: honest evaluation**

A separate test set and repaired images made the scores reliable (test mAP50 0.762). Training for 100 epochs instead of 30 did not help: the small model had reached its limit.

**V3: best model on Kaggle**

The larger YOLO26s model with stronger regularisation raised test mAP50 to **0.776**. On Sarajevo photos, though, it found only 17 of 60 potholes, because the public data has no local roads.

**Fine-tuning V1: better labels matter most**

Adapting V3 to 209 Sarajevo photos cut false boxes from 58 to 10. Correcting the labels changed the score more than any training setting, but recall stayed low (18 of 60).

**Fine-tuning V2: best balance on Sarajevo roads**

Training at 960 px with the first layers frozen **doubled the potholes found to 34 of 60**, with the best F1. At a threshold chosen on validation it finds 42 of 60. On the 34 matched test potholes at 25% confidence, Phase 1 size classification achieved **79.4% exact accuracy** and **100% within ±1 severity class** (macro-F1 74.7%).

**Recall optimization: more found, more false alarms**

Running V3 on several processed versions of each photo raised Sarajevo recall from 28% to 43% without retraining, but false alarms rose as well.

**YOLOv8: similar results with another architecture**

Training on Kaggle first and then on Sarajevo beat training on both together (46 vs 38 potholes found). YOLOv8 V2 finds the most potholes; Fine-tuning V2 has fewer false alarms.

| Data | Best model | Result |
| --- | --- | --- |
| Kaggle | V3 (YOLO26s) | Test mAP50 0.776 |
| Sarajevo | Fine-tuning V2 (YOLO26s) | Best balance: 42 of 60 potholes found, best F1 |
| Sarajevo | YOLOv8 V2 | Most potholes found: 46 of 60, with more false alarms |

**Conclusion**

A model trained only on public data does not transfer to Sarajevo roads. Fine-tuning on a small set of carefully labelled local photos more than doubled the potholes found. The main remaining problem is false alarms on roads without potholes: about half of those photos still get at least one false box. More local photos, especially of clean roads, are the clearest next step.
