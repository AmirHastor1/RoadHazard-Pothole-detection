# Implementation Workflow

This document describes how the pothole detection project was carried out: what was done at each stage, why, and who did it. Detailed results of individual training runs are in [TRAINING_V2.md](TRAINING_V2.md) and [TRAINING_V3.md](TRAINING_V3.md).

## Team

| Name | Main contributions |
| --- | --- |
| Amir Hastor | Problem definition, evaluation on deduplicated data, annotation editor |
| Emina Sirbubalo | First training, full pipeline with pothole size classification (V1) |
| Amer Mujalo | Training V2: data repair, test split, experiment A and its visual review |
| Armin Begić | Training V3: larger model and first fine-tuning recipe |

## Overview

| Date | Stage | Who |
| --- | --- | --- |
| 21 Oct 2026 | Problem definition | Amir |
| 8 Nov 2026 | First training on a public dataset | Emina |
| 6 Dec 2026 | Full pipeline with size classification (V1) | Emina |
| 6 Dec 2026 | Training V2 and experiment A | Amer |
| 11 Dec 2026 | Evaluation on deduplicated data | Amir |
| 17 Dec 2026 | Training V3: larger model and fine-tuning | Armin |
| 18 Dec 2026 | Annotation editor for local photos | Amir |

## 1. Problem definition

**Who:** Amir

The goal is to automatically detect potholes on the roads of Kanton Sarajevo from photos or video frames taken from a vehicle.

- **Input:** a photo of the road, for example from a phone on the windshield.
- **Output:** a bounding box and a confidence score for every pothole (object detection).
- **Success measures:** precision, recall, F1 and mAP. Recall matters most, because a missed pothole is a bigger safety problem than a false alarm.

**Why:** potholes damage vehicles and endanger traffic, and the Sarajevo Canton traffic law requires road managers to monitor road condition. Public pothole datasets do not include roads from Bosnia and Herzegovina, so testing how well a model trained elsewhere works on local roads is part of the project.

**Planned approach:** YOLO object detection with transfer learning. Start from pretrained weights, train on public data, then test the model on local photos.

## 2. First training on a public dataset

**Who:** Emina

A **YOLO26n** detector was trained in Google Colab on a public [Kaggle potholes dataset](https://www.kaggle.com/datasets/anggadwisunarto/potholes-detection-yolov8).

**Why:** to get a working baseline quickly. The dataset is small, already in YOLO format and has a single "pothole" class, so it was a fast way to test the whole training setup on a free Colab GPU.

## 3. Full pipeline with pothole size classification (V1)

**Who:** Emina

The first training was extended into a complete pipeline that detects potholes and also rates each one as **Small, Medium, Large or Critical**.

- The detector (YOLO26n, 30 epochs, 640 px) finds the potholes.
- **Phase 1:** the size class comes from how much of the photo the box covers.
- **Phase 2 (experimental):** a depth model (Apple Depth Pro) estimates the size in centimetres. If the estimate is unreliable, Phase 1 is used.
- Extra rules raise the class of potholes that are in a cluster or in the driving lane.

**Why:** a box alone does not tell road managers which potholes to repair first. A severity class makes the output more useful.

**Result:** validation precision 0.776, recall 0.700, mAP50 0.786.

**Problems found:** distant potholes were rated too small, almost every pothole in a crowded photo was raised one class, and puddles were rated as one large pothole.

## 4. Training V2 and experiment A

**Who:** Amer

V2 fixes the problems found in V1 and makes the evaluation more reliable.

| Change | Why |
| --- | --- |
| 30 → 100 epochs | V1 metrics were still rising at epoch 30. |
| Backup to Google Drive after every epoch, with resume | Free Colab sessions disconnect, and a whole run was lost when that happened. |
| Repair of 26 images that were skipped during training | They were saved in formats YOLO could not read. After conversion, no image was lost. |
| Separate test split (10 % of training images) | Validation is used to choose the best model, so its score is too optimistic. The test split gives an honest final score. |
| Evaluation at 640 and 960 px | To check whether a larger input size finds more small potholes. |
| Fixed cluster rule | It raised almost every pothole in crowded photos. |
| Filter for duplicate boxes inside each other | The same pothole was sometimes counted twice. |

**Results:** validation mAP50 0.779, test mAP50 **0.762**, test recall **0.702**.

**Findings:**

- Longer training did not improve the model. It stopped improving around epoch 50–60.
- Evaluating at 960 px did not help and was twice as slow, so 640 px was kept.
- A visual review of 40 photos showed that clear potholes are found well, but faint and shadowed damage is often missed.
- Sizes in centimetres were not reliable on internet photos, so the relative size (Phase 1) remains the more dependable severity.
- Conclusion: the small YOLO26n model has reached its limit on this dataset. The next steps are a larger model, and then more data.

## 5. Evaluation on deduplicated data

**Who:** Amir

A check of the Kaggle dataset found **157 images that appear in more than one split** with identical pixels (for example, the same image in both training and validation). These were removed, and YOLO26n was trained and evaluated again.

**Why:** duplicates between training and test make the results look better than they are.

**Results:** test precision 0.727, recall 0.728, mAP50 0.783.

A summary of all experiments up to this point was also written to support the project presentation.

## 6. Training V3: larger model and fine-tuning

**Who:** Armin

V3 uses the same data and the same train/validation/test split as V2, so the results can be compared directly.

**Why:** V2 showed that YOLO26n had reached its limit. A larger model can learn more, but it also overfits faster on about 1,400 training images, so it was combined with stronger regularisation and data augmentation.

**Changes:**

- **Larger model:** YOLO26n → **YOLO26s** (about four times as many parameters).
- **Fine-tuning settings:** a smoother learning-rate schedule, stronger weight decay, and more varied training images (brightness changes for potholes in shadow, mixed images, wider scale range, small rotations for handheld and dashcam photos).

**Results** (best epoch 83 of 100):

| Split | Precision | Recall | mAP50 | mAP50-95 |
| --- | --- | --- | --- | --- |
| Validation | 0.826 | 0.724 | 0.805 | 0.534 |
| Test | 0.793 | 0.673 | 0.776 | 0.494 |

This is the best result so far. Test mAP50 rose from 0.762 (V2) to **0.776**.

**Suggested next steps:** train at 960 px, and add images without potholes (clean asphalt, shadows, manholes), because the current training data has none, which leads to false alarms on shadows and patches.

## 7. Annotation editor for local photos

**Who:** Amir

A simple local tool was built for drawing and correcting pothole boxes on photos. It runs on Windows with a double-click, needs only Python and a browser, and saves boxes in the standard Pascal VOC format. It supports a single class, pothole, to match the detector.

The team's own road photos from Kanton Sarajevo were collected in a shared Google Drive folder, linked in the README.

**Why:** to measure how well the model works on local roads, the Sarajevo photos need correct pothole boxes. The editor is used to label them so they can be used for testing.

## Results summary

| Model | Test mAP50 | Test recall |
| --- | --- | --- |
| V2: YOLO26n, 100 epochs | 0.762 | 0.702 |
| V3: YOLO26s with fine-tuning | **0.776** | 0.673 |

Both models were evaluated on the same 158 test images. The deduplicated evaluation (section 5) used a different, smaller test set, so its numbers are not directly comparable.

## Next steps

1. Label the Sarajevo photos and use them as a local test set.
2. Add images without potholes to reduce false alarms.
3. Check the centimetre size estimates against tape measurements of real potholes.
