# Fine-tuning V1

**Author**  Amir

**23 December 2026** - 209 photographs - 21 road sections - 4 dataset versions - 7 completed runs

Model D, trained on the 109 cropped originals with revised labels, had the highest test mAP@50–95 at **16.13%**. At 25% confidence it localized **18 of 60 annotated potholes** and produced **10 incorrect boxes**, compared with 17 correct detections and 58 incorrect boxes for Armin’s baseline. Model B found two more potholes than D at the same threshold and produced five more incorrect boxes.

## Common test results

All five distinct checkpoints were evaluated on the same 67 cropped test photographs with the revised labels. There are 60 annotated potholes across 37 positive photos and 30 photos without annotations.

| Model and training data | mAP@50 | mAP@50–95 | Positive photos with a hit / 37 | Negative photos with an alarm / 30 |
|---|---:|---:|---:|---:|
| Armin · baseline | 15.93% | 5.59% | 13 | 15 |
| A · full frames, initial labels | 31.08% | 11.73% | 9 | 6 |
| B · cropped frames, initial labels | 37.21% | 14.10% | **17** | 6 |
| C · revised labels, augmented copies included | **43.85%** | 14.04% | 4 | **1** |
| D · revised labels, originals only | 42.71% | **16.13%** | 15 | 5 |

The last two columns use 25% confidence. A hit requires at least one predicted box with intersection over union (IoU) of 0.50 or higher against an annotation. An alarm is any detection on a photo without annotations.

| Model | Correct boxes | Incorrect boxes | Missed annotations | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Armin | 17 | 58 | 43 | 22.67% | 28.33% | 25.19% |
| A | 11 | 13 | 49 | 45.83% | 18.33% | 26.19% |
| B | **20** | 15 | **40** | 57.14% | **33.33%** | **42.11%** |
| C | 5 | **3** | 55 | 62.50% | 8.33% | 14.71% |
| D | 18 | 10 | 42 | **64.29%** | 30.00% | 40.91% |

At 25% confidence, predictions were matched in descending confidence order to the remaining annotation with the highest IoU, with a minimum IoU of 0.50. Each annotation could be matched once. Incorrect boxes include false detections on positive photos. Precision is the fraction of detections that matched a label, recall is the fraction of labels found, and F1 is their harmonic mean.

mAP@50 summarizes the precision–recall curve at IoU 0.50. mAP@50–95 averages over ten IoU thresholds from 0.50 to 0.95. Model C had the highest mAP@50, while only eight of its predicted boxes reached 25% confidence. Five of those boxes matched annotations. Its performance at a single confidence threshold therefore captures a different property from its average precision.

## Dataset development

The split by road section stayed fixed. Training used 109 originals from 11 sections, validation used 33 photographs from three sections, and test used 67 photographs from seven sections. A, B, and C each included 244 stored training copies.

| Version | Change | Train | Validation | Test | Boxes on originals |
|---|---|---:|---:|---:|---:|
| A · `sarajevo_full_frames` | Full frames captured from the vehicle | 353 | 33 | 67 | 122 |
| B · `sarajevo_cropped` | Cropped frames with remapped boxes | 353 | 33 | 67 | 122 |
| C · `sarajevo_revised_augmented` | Revised labels applied to originals and copies | 353 | 33 | 67 | 206 |
| D · `sarajevo_revised_originals` | Revised originals with stored copies removed | 109 | 33 | 67 | 206 |

### Full frames and confidence thresholds

The baseline sometimes marked parts of the recording vehicle as potholes. On the initial full-frame test, fine-tuning reduced negative photos with alarms from 31 to 8 at 25% confidence. Both checkpoints produced a correct detection on 2 of 19 positive photos.

| Confidence | Baseline hits / 19 | Baseline alarms / 48 | Model A hits / 19 | Model A alarms / 48 |
|---|---:|---:|---:|---:|
| 10% | 3 | 39 | 7 | 27 |
| 25% | 2 | 31 | 2 | 8 |
| 50% | 0 | 19 | 0 | 0 |

### Cropping and input format

The crop was adjusted per image to retain annotated potholes. The bottom edge of IMG_2792 was extended to keep its box intact. Models A and B were each tested on both input formats using the initial labels.

| Model | Test input | mAP@50 | mAP@50–95 | Positive photos with a hit / 19 | Negative photos with an alarm / 48 |
|---|---|---:|---:|---:|---:|
| A | Full frame | 7.12% | 3.12% | 2 | 8 |
| A | Cropped | 10.33% | 3.40% | 1 | 11 |
| B | Full frame | 11.34% | 3.65% | 2 | 7 |
| B | Cropped | 9.67% | 2.88% | 5 | 15 |

Cropping increased the baseline’s total negative photos with alarms from 31 to 33. These totals do not identify where in the frame the alarms occurred.

### Manual annotation review

All 209 cropped originals were prepared for editing with Pascal VOC XML boxes. The revised labels were exported as single-class YOLO labels, with class `0` for potholes. Labels were added to 46 previously negative photos and removed from two previously positive photos.

| Split | Positive photos, initial → revised | Boxes, initial → revised |
|---|---:|---:|
| Training originals | 61 → 73 | 91 → 117 |
| Validation | 6 → 20 | 7 → 29 |
| Test | 19 → 37 | 24 → 60 |
| **Total** | **86 → 130** | **122 → 206** |

The same model B and cropped inputs scored 9.67% mAP@50 under the initial labels and 37.21% under the revised labels. The 27.54-point change came from evaluating the same weights against different annotations. The common test table uses the revised labels for every checkpoint.

### Stored augmentations

The training export included four variants for each of 61 original frames: horizontal mirror, darkening, brightening, and blur. All 244 copies were checked against the revised XML. Mirroring moved the center to `1 - x`, while the photometric variants retained box coordinates. The check covered 396 boxes and eight empty label files.

The copies predated annotation review, so their source frames remained overrepresented after the edits. Removing those copies increased positive photos with a hit from 4 to 15 and negative photos with an alarm from 1 to 5 at 25% confidence. mAP@50 declined by 1.14 percentage points, while mAP@50–95 increased by 2.09 points. Both runs lasted six epochs, with more optimization steps per epoch in C. Ultralytics’ training-time transforms were retained and mosaic was disabled.

### Early stopping and reproducibility

Model D stopped after six epochs with `patience=5` and after 13 epochs with `patience=12`. Both runs selected epoch 1, with 19.54% validation mAP@50–95. The longer run recovered from 11.75% in epoch 3 to 16.59% in epoch 13. It took about 100 seconds longer and produced identical best-checkpoint tensors. The notebook is back to `patience=5`.

The repeat of B loaded the original cropped dataset. C was the first run with revised labels. The best-checkpoint tensors were identical between each original run and its corresponding repeat for B and C. The seed was 17.

## Error concentration by road section

Model D detected 5 of 30 annotations in `apartments` and 1 of 12 in `brick`. Those sections accounted for 36 of its 42 misses. It found 12 of 18 annotations across the other five sections. Counts refer to labeled instances per photograph, so the same physical pothole can appear in multiple frames.

The test photos were reviewed and their labels revised during these experiments. A new drive with independently prepared labels would allow a fresh evaluation at a confidence threshold selected on validation.

## Seven-run record

All runs started from Armin’s YOLO26s checkpoint. The training environment used Python 3.12, PyTorch 2.6.0+cu124, Ultralytics 8.4.244, and an RTX 3050 Ti Laptop GPU with 4 GB VRAM. Runs used 640 px inputs, batch size 2, mixed precision, AdamW with an initial learning rate of 0.001, a cosine schedule, and a maximum of 15 epochs. The total recorded training time was approximately 38 minutes 43 seconds.

The table reports each run’s original test results. A used full frames with initial labels, B used cropped frames with initial labels, and C and D used cropped frames with revised labels.

| Run | Selected / final epoch | Time | mAP@50 | mAP@50–95 |
|---|---:|---:|---:|---:|
| A · full frame | 15 / 15 | 9:49 | 7.12% | 3.12% |
| B · cropped | 8 / 13 | 8:16 | 9.67% | 2.88% |
| B · repeat | 8 / 13 | 8:19 | 9.67% | 2.88% |
| C · revised labels and copies | 1 / 6 | 3:57 | 43.85% | 14.04% |
| C · repeat | 1 / 6 | 3:53 | 43.85% | 14.04% |
| D · originals, patience 5 | 1 / 6 | 1:25 | 42.71% | 16.13% |
| D · originals, patience 12 | 1 / 13 | 3:05 | 42.71% | 16.13% |

The archive contains all dataset variants, Armin’s baseline and fine-tuned checkpoints, and the experiment results, including plots and per-image counts. [View the fine-tuning archive on Google Drive](https://drive.google.com/drive/folders/1NmKFJtkinfnBzPto3SAl1-eRpKnIUmnt?usp=sharing)

The notebook expects the revised original dataset and Armin’s checkpoint in the repository layout. [Fine-tuning notebook](../training/Pothole_detection_sarajevo_fine_tuning.ipynb)
