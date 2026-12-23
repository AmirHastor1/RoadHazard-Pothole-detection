# Implementation Workflow

This document describes what the team did at each stage, why, and who did it. Charts and confusion matrices for the public-dataset runs are in [RESULTS.md](RESULTS.md). Details of individual stages are in [TRAINING_V2.md](TRAINING_V2.md), [TRAINING_V3.md](TRAINING_V3.md), [FINE_TUNING_V1.md](FINE_TUNING_V1.md) and [TRAINING_V4.md](TRAINING_V4.md).

## Team

| Name | Main contributions |
| --- | --- |
| Amir Hastor | Problem definition, evaluation on deduplicated data, annotation editor, fine-tuning on Sarajevo photos (Fine-tuning V1), recall optimisation (V4) |
| Emina Sirbubalo | First training, full pipeline with pothole size classification (V1), project documentation and results analysis |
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
| 18–22 Dec 2026 | Annotation editor for local photos | Amir |
| 22–23 Dec 2026 | Documentation, results analysis and testing in the Rupolov app | Emina |
| 23 Dec 2026 | Fine-tuning V1 on Sarajevo photos | Amir |
| 23 Dec 2026 | Training V4: recall optimisation on Kaggle and evaluation in Sarajevo | Amir |

## 1. Problem definition

**Who:** Amir

The goal is to automatically detect potholes on the roads of Kanton Sarajevo from photos or video frames taken from a vehicle.

- **Input:** a photo of the road, for example from a phone on the windshield.
- **Output:** a bounding box and a confidence score for every pothole (object detection).
- **Success measures:** precision, recall, F1 and mAP. Recall matters most, because a missed pothole is a bigger safety problem than a false alarm.

**Why:** potholes damage vehicles and endanger traffic, and the Sarajevo Canton traffic law requires road managers to monitor road condition. Public pothole datasets do not include roads from Bosnia and Herzegovina, so testing how well a model trained elsewhere works on local roads is part of the project.

**Planned approach:** YOLO object detection with transfer learning. Start from pretrained weights, train on public data, then fine-tune and test the model on local photos.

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

The team's own road photos from Kanton Sarajevo were collected in a shared Google Drive folder, linked in the README. To use them, every pothole needs a correct box, so a simple local labelling tool was built.

- It runs on Windows with a double-click and needs only Python and a browser, with no extra packages or internet access.
- Boxes are drawn, moved and deleted on the photo and saved in the standard Pascal VOC format. Photos with no potholes can be saved as negative examples.
- The first version had several damage classes. It was reduced to a single class, pothole, to match the detector.
- The final version also **estimates the size class** (Small, Medium, Large, Critical) of each box with the same method as Phase 1 of the pipeline. The size limits were set from the 33rd, 66th and 90th percentiles of the boxes in the Sarajevo photos. The estimate can be changed by hand.
- An optional **car perspective correction** for photos taken from a car: potholes higher in the photo are further away and look smaller, so their size is scaled up.
- **Export for training:** the labelled photos can be exported as a YOLO dataset with training, validation and test splits. The export checks that the same photo does not appear in two splits.

**Why:** to measure, and then improve, how well the model works on local roads, the Sarajevo photos need correct labels in a format YOLO can train on.

## 8. Documentation, results analysis and testing in the Rupolov app

**Who:** Emina

- **README rewritten in English.** It now explains the task, the motivation (including the many unreported potholes in Sarajevo), the data used, the model versions and the structure of the repository, with an updated list of references.
- **Results analysis.** A new [RESULTS.md](RESULTS.md) compares all training runs with charts. Since the original confusion matrices were not saved, they were calculated from the reported precision, recall and number of labelled potholes. They show that in every run the model misses more potholes than it reports falsely, so recall is the main thing to improve.
- **Testing in the Rupolov app.** The model was tested in real use through Rupolov, a web app for reporting potholes, which is in a separate repository. A citizen photographs a pothole and enters its location, the model rates its size and confidence, and an inspector reviews the report, creates a work order and sends a repair crew. The citizen follows the status until the pothole is repaired.
- **Repository cleanup.** The notebooks were moved to the `training/` folder, and earlier data-preparation files that were no longer used were removed.

## 9. Fine-tuning V1 on Sarajevo photos

**Who:** Amir

Armin's V3 **YOLO26s** checkpoint was fine-tuned on the team's 209 Sarajevo road photos. The split was fixed by road section across all four dataset versions, with 109 original photos for training, 33 for validation and 67 for testing.

**Why**

The public dataset did not include Sarajevo roads. The first local evaluation also showed that the baseline sometimes marked parts of the recording vehicle as potholes.

**Changes**

| Version | Training data |
| --- | --- |
| A | Full frames with the initial labels |
| B | Cropped frames with the initial labels, with boxes adjusted to match the crops |
| C | Cropped frames with revised labels and augmented copies |
| D | Cropped originals with revised labels, using higher patience |

All seven runs started from the V3 checkpoint and used 640 px inputs, a low learning rate and validation-based early stopping.

**Results** on the same 67 cropped Sarajevo test photos with revised labels, including 60 annotated potholes. Box counts use 25% confidence.

| Model | mAP50 | mAP50-95 | Potholes found | Incorrect boxes |
| --- | ---: | ---: | ---: | ---: |
| V3 baseline | 15.93% | 5.59% | 17 | 58 |
| Fine-tuning V1, model D | 42.71% | **16.13%** | 18 | 10 |

**Findings**

- Model D had the highest mAP50-95. At 25% confidence, model B found two more potholes and produced five more incorrect boxes than D.
- Two road sections accounted for 36 of model D's 42 missed annotations. The test labels were revised during the experiments.

The full experiment record and notebook link are in [FINE_TUNING_V1.md](FINE_TUNING_V1.md).

## 10. Training V4: recall optimisation with Armin's V3 model

**Who:** Amir

Amir kept Armin's YOLO26s weights unchanged and tested whether processing each photo in different ways would help the detector find more potholes.

**Why**

At 25% confidence the original model missed 162 of 593 labelled potholes on Kaggle and 43 of 60 in Sarajevo. Lowering the confidence threshold can recover some missed potholes, but it also lets more incorrect boxes through.

**Changes**

- Selected the settings on the original 396 Kaggle validation photos. The search allowed precision to drop by up to five percentage points and required F2 to stay at least as high as the baseline.
- Compared changing confidence alone with changing the input size, brightness, contrast and crop layout. The selected method combined the original 640 px view with two 768 px views with increased contrast, one of them mirrored.
- Applied the same settings to the 158 Kaggle test photos and the 67 revised Sarajevo test photos.

**Results**

| Test set | Default recall | V4 recall | Extra potholes found | Extra incorrect boxes |
| --- | ---: | ---: | ---: | ---: |
| Kaggle | 72.68% | **75.89%** | 19 | 53 |
| Sarajevo | 28.33% | **43.33%** | 9 | 52 |

**Findings**

- On Kaggle, V4 found four more potholes and produced 14 fewer incorrect boxes than lowering confidence alone.
- In Sarajevo, all nine additional detections came from two road sections, `apartments` and `brick`. False alarms on the 30 negative photos rose from 15 to 22. This limits the usefulness of V4 for automatic reporting in Rupolov.

The full experiment record and notebook link are in [TRAINING_V4.md](TRAINING_V4.md).

## Results summary for the public dataset

| Model | Test mAP50 | Test recall |
| --- | --- | --- |
| V2: YOLO26n, 100 epochs | 0.762 | 0.702 |
| V3: YOLO26s with fine-tuning | **0.776** | 0.673 |

Both models were evaluated on the same 158 test images. The deduplicated evaluation (section 5) used a different, smaller test set, so its numbers are not directly comparable. Charts and confusion matrices for the public-dataset runs are in [RESULTS.md](RESULTS.md).

The table uses the original Ultralytics scores. V4 measured the same V3 weights again at a fixed 25% confidence for its baseline. The recall comparison in section 10 uses that measurement. V4 did not measure mAP.

## Next steps

1. Test whether the V4 method can recover more of model D's 42 missed annotations while keeping false alarms low. Select settings on validation photos and measure the cost of processing three views per photo.
2. Check the centimetre size estimates against tape measurements of real potholes.
3. Evaluate on photos from a new Sarajevo drive with independently prepared labels and a confidence threshold selected on the validation set.
