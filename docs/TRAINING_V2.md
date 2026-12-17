# Training V2: what we changed and why

Branch: `training-v2` (started from `new-training-with-size`)
Notebook: `Pothole_detection_pipeline_v2.ipynb`

`Pothole_detection_new_pipeline_with_size.ipynb` (V1) is left unchanged, with its outputs, as the record of the first results.
V2 is a copy of it with the changes below and no outputs.

## 1. Starting point (V1)

V1 trained a single-class **YOLO26n** detector for 30 epochs at 640 px on a Tesla T4, using the
[Kaggle potholes dataset](https://www.kaggle.com/datasets/anggadwisunarto/potholes-detection-yolov8): 1581 train and 396 validation images.

| Metric (validation, 391 images, 1350 potholes) | V1 |
| --- | --- |
| Precision | 0.776 |
| Recall | 0.700 |
| mAP50 | 0.786 |
| mAP50-95 | 0.528 |

Training took 0.37 h, about 45 s per epoch. mAP50-95 was still rising slowly in the last epochs (0.522 → 0.530),
so the model had not finished learning.

The training log also shows a problem that the V1 notes do not mention:

```
train: Scanning .../train/labels.cache... 1560 images, 0 backgrounds, 21 corrupt
val:   Scanning .../valid/labels.cache...  391 images, 0 backgrounds,  5 corrupt
```

YOLO skipped **21 training images and 5 validation images** as unreadable (`cannot identify image file`), yet the
notebook's repair step reported "repaired 0 | unreadable 0". The V2 repair step showed why (section 2.4): Pillow cannot
open these files but OpenCV can. YOLO checks every image with Pillow before training, so it dropped them, while the V1
repair step did not count a file it could not open as a problem.

## 2. Changes

### 2.1 Longer training (30 → 100 epochs, patience 10 → 25)

**Why:** The metrics were still improving at epoch 30, and 30 epochs is short for a model trained from COCO weights.
Ultralytics' early stopping (`patience`) ends the run if validation fitness has not improved for 25 epochs, so 100 is an
upper limit, not a fixed cost. With patience 10, a temporary plateau could stop training too soon.

**Cost:** about 75 min on a T4 for `yolo26n` (from the 45 s/epoch measured in V1).

### 2.2 Model size is a setting (`yolo26n` / `yolo26s`)

**Why:** The nano model has 2.4 M parameters. With more epochs alone, its capacity may limit accuracy. `yolo26s` is
the next size up and still trains on a free T4 (roughly 2–3× slower). It is a separate experiment (see section 3), so
we can tell whether the gain came from more epochs or from the larger model.

### 2.3 Backup to Google Drive after every epoch, and resume

**Why:** Free Colab sessions disconnect after inactivity or a few hours. In V1, the weights were copied to Drive only
after training ended, so a disconnect lost the whole run. Now a callback (`on_model_save`) copies `last.pt`, `best.pt` and
`results.csv` to `MyDrive/Sarajevo_Potholes/runs/<run_name>/` after every epoch. Running the notebook again with the
same settings resumes from the last epoch (`YOLO(last.pt).train(resume=True)`). If that run already finished, the notebook
loads its weights and skips training.

Each experiment gets its own folder, named from the settings (e.g. `V2_yolo26n_e100_640`), so a new run never
overwrites an old one. V1's `weights/best_detector.pt` is not touched.

### 2.4 Repair of images that YOLO skipped

**Why:** 26 images (1.3 % of the data, 21 of them training images) were silently left out. Every image is now fully
decoded by both libraries YOLO uses (Pillow to check, OpenCV to train). If either library fails, or the file is not a
plain JPEG/PNG/BMP (e.g. a GIF, HEIF or WEBP with a `.jpg` name), the image is rewritten as a real JPEG with the same name
stem, so its label still matches. Files that neither library can read are moved, together with their label, to
`dataset/_quarantine/`. All `*.cache` files are deleted afterwards so YOLO scans the images again.

**Result (first V2 run):**

```
train: converted to JPEG 22 ['pothole_146.jpg (OpenCV only)', 'pothole_184.jpg (OpenCV only)', ...] | removed as unreadable 0
val  : converted to JPEG  6 ['pothole_129.jpg (OpenCV only)', 'pothole_186.jpg (OpenCV only)', 'pothole_1870.jpg (GIF)'] | removed as unreadable 0
```

The "OpenCV only" files are exactly the 21 + 5 images that V1 skipped. Each split also had one GIF saved as `.jpg`. All
were converted and **no image was lost**. The training log should now say `0 corrupt`.

### 2.5 Held-out test split

**Why:** The dataset has only train and validation. Validation is used during training to choose the best epoch
(`best.pt`) and to decide when to stop early, so its score is slightly optimistic. Reporting it as the final result
would overstate accuracy. V2 moves a fixed random 10 % of the **training** images (seed 42) into a new `test` split that
training never sees.

We took the test images from train, not from validation, so that **validation stays exactly the same images as in V1**.
V1 and V2 can therefore be compared directly on validation. V1 cannot be scored fairly on the new test split, because
it was trained on those images, so the notebook scores V1 on validation only.

**Cost:** 158 fewer training images (10 %).

| Split | Images | Labelled potholes |
| --- | --- | --- |
| train | 1423 | 5349 |
| val | 396 | 1395 |
| test | 158 | 593 |

Note: V1 was scored on 391 validation images (1350 potholes) because 5 were skipped. V2 validation has all 396 images
(1395 potholes), so the V1 numbers in section 1 are not exactly comparable. The notebook therefore scores the V1 model again
on the full validation split ("V1 baseline" rows). Use those rows for the comparison.

### 2.6 Evaluation at 640 and 960 px, plus an experiment log

**Why:** Many potholes are small in the photo (median box = 0.9 % of the image). At 640 px they shrink to a few pixels, so
running the detector at 960 px may find more of them even when it was trained at 640. We measure this instead of
guessing. The notebook scores the model on val and test at both sizes, scores V1 on val, and appends the rows to
`MyDrive/Sarajevo_Potholes/experiments.csv`. If 960 is clearly better, set `infer_imgsz=960` for the rest of the pipeline.

### 2.7 Cluster rule for crowded photos

**Problem (from V1 testing):** in photos with many potholes, almost every box was raised one class.

**Cause:** two potholes counted as neighbours if their centres were closer than 1.5 × the **larger** of their two box
widths. One big box therefore linked every pothole within 1.5 of its own widths, and those potholes were then linked into one
large "cluster". A cluster could also raise a Large pothole to Critical.

**Change:**
- Neighbours are now measured against the **smaller** width. Two small potholes must be close to each other to
  count; a large box nearby no longer links them.
- A cluster on its own raises a pothole to **Large** at most (`cluster_max_tier=2`). Only the driving-lane rule can still
  make a pothole Critical.
- `cluster_factor`, `cluster_min` and `cluster_max_tier` are now in `CFG`.
- Two self-tests were added: a cluster of Medium/Large potholes ends at Large, and a big box next to three spread-out
  small ones no longer forms a cluster (V1 made all four a cluster).

This is still a heuristic. It has not been checked against expert severity labels.

### 2.8 Smaller fixes

- The tape-measurement folder (`validation/`) is now on Drive, so measurements and photos survive the session.
- The notebook prints the Ultralytics version, because results can differ slightly between versions (V1 used 8.4.228).
- Phase 3: the mask model is now backed up and can be resumed like the detector. It replaces the box detector only if
  its box mAP50 is no more than 0.02 below the detector's on the same images. In V1 it always replaced the detector,
  even though it is trained on SAM-generated masks and could detect worse.

### 2.9 Filter for nested duplicate boxes (added after experiment A)

**Problem:** the visual review (section 4) showed the detector sometimes returns a box for a whole damaged area plus a
second box inside it. The same pothole is then counted twice, often in two classes (e.g. Critical and Large).

**Change:** if one box lies at least 80 % inside another (`CFG["nested_overlap"]=0.8`), only the more confident box is
kept. On the 40 Phase 4 photos from experiment A this removes 7 of 105 detections. It runs only in the pipeline
(Phases 1–4), not in `model.val()`, so the mAP numbers are unchanged. Set `nested_overlap=None` to switch it off.
A self-test covers it.

## 3. Experiment plan

Run one experiment at a time and change one thing at a time.

| ID | Settings (`CFG`) | Question it answers | Approx. T4 time |
| --- | --- | --- | --- |
| A | `base_model="yolo26n.pt"`, `epochs=100` | Does longer training (and the cleaned data) help? | ~75 min |
| B | `base_model="yolo26s.pt"`, `epochs=100` | Does a larger model help beyond that? | ~2.5–3.5 h |
| C (optional) | best of A/B, `imgsz=960`, `batch=8` | Does training at a higher resolution help small potholes? | ~2× A or B |

Experiment A also measures inference at 960 px (section 2.6) at no extra cost.

## 4. Results

Fill this in from `experiments.csv` on Drive after each run.

| Run | Split | Inference px | Precision | Recall | mAP50 | mAP50-95 | Epochs run (best) | Hours |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V1 (as logged, 391 val images) | val | 640 | 0.776 | 0.700 | 0.786 | 0.528 | 30 (30) | 0.37 |
| V1 baseline (re-scored, 396 val images) | val | 640 | | | | | | |
| V1 baseline (re-scored, 396 val images) | val | 960 | | | | | | |
| A (`V2_yolo26n_e100_640`) | val | 640 | 0.786 | 0.718 | 0.779 | 0.516 | 100 (82) | 1.12 |
| A | val | 960 | 0.786 | 0.715 | 0.785 | 0.503 | | |
| A | test | 640 | **0.780** | **0.702** | **0.762** | **0.480** | | |
| A | test | 960 | 0.752 | 0.693 | 0.767 | 0.482 | | |
| B | val | 640 | | | | | | |
| B | test | 640 | | | | | | |

The V1 baseline rows are still empty: the V1 weights (`best_detector.pt`) are on the Drive of the person who trained V1,
so the notebook could not find them. Copy that file to `MyDrive/Sarajevo_Potholes/weights/` and run the evaluation cell again.

### Findings from experiment A (2026-12-06)

- **Longer training did not improve the detector.** V2 at 100 epochs scores within about 1 point of V1 at 30 epochs
  (recall +0.02, mAP −0.01). That is within the run-to-run variation seen in V1, and V2 trained on 10 % fewer images.
- **The model plateaus around epoch 50–60.** mAP50-95 stays at about 0.51 after that. Validation loss flattens and rises
  slightly near the end while training loss keeps falling, an early sign of overfitting. The best epoch was 82.
  More epochs will not help this model.
- **Test (0.762 mAP50) is a little below validation (0.779),** as expected: validation was used to choose the best epoch.
  The test row is the honest estimate for unseen photos.
- **Inference at 960 px does not help** (val mAP50 +0.006, mAP50-95 −0.013; test about the same) and is twice as slow.
  `infer_imgsz` stays at 640.
- **Conclusion:** `yolo26n` on this dataset is close to its limit at about 0.78 mAP50. The next step is experiment B (a
  larger model). If that does not help either, the limit is the data, and labelled local photos become the priority.

### Visual review of experiment A (Phase 4 on 40 validation photos)

The metrics above say nothing about how the boxes and size classes look, so the annotated photos and `potholes.csv`
(105 detections) from Phase 4 were reviewed by hand.

**Detection**
- The main pothole is found in almost every photo, and the boxes fit well. In crowded street photos most potholes and
  puddles are found.
- **Missed faint or shadowed damage:** no detection at all in `pothole_1103` (worn surface in shade), and in
  `pothole_1085` only a piece at the image edge is found, not the large round depression. This is the 0.70 recall in practice.
- **Nested duplicate boxes:** in `pothole_10`, `1057`, `1090`, `1100` and `1159` the model returns one box for a whole
  damaged area and another box inside it. One pothole is then counted twice, often with two different classes.
  Fixed in V2 by a filter (section 2.9).
- **Likely false positives:** thin boxes on shadow stripes (`pothole_1037`) and a small box at the grass edge (`pothole_1129`).

**Size (Phase 2)**
- None of the dataset photos has EXIF data, so the scale always comes from the depth model's own focal-length guess.
- Where a car is visible, it measures only 0.34–0.53× its expected height, so the depth scale is off by about 2× in those
  photos. The reliability check catches this correctly and falls back to Phase 1.
- Close-ups without context get implausibly large sizes (`pothole_1044` 164 cm, `1091` 129 cm, `1003` 124 cm).
- Only 49 of 105 estimates passed the reliability checks, and the relative and metric classes agree in only 41 % of the
  cases. The metric class leans high (36 Critical against 14 relative).
- Final classes lean large: 6 Small, 27 Medium, 50 Large, 22 Critical.

**Conclusion:** the detector is usable on clear potholes and weak on faint and shadowed ones. Centimetre sizes cannot
be trusted on web photos without EXIF data. Until Phase 2 has been checked against tape measurements, the relative class
(Phase 1) is the more dependable severity.

How to read it:
- Compare models on **val**: it holds the same images for V1 and V2.
- Report the **test** row of the chosen model as the final number.
- Recall matters most for this project: a missed pothole is worse than a false alarm.

## 5. Not changed in V2, and why

- **Phase 2 (size in cm):** needs real tape measurements to validate. The template and validation code are ready
  (Phase 2 section of the notebook). This needs fieldwork, not more training.
- **Phase 3 (masks):** left off. Recall (0.70) is the main weakness, and masks do not help find more potholes. They only
  refine the size of potholes already found. Revisit once the detector is good enough.
- **Water-filled areas graded as one large pothole:** the training data has no separate class for puddles, so this cannot
  be fixed in the code alone. It needs labelled examples.
- **Local data:** the largest expected gain is still labelled photos from Sarajevo roads and our own cameras (see the
  README plan). V1 missed a pothole in one of our own photos.

## 6. How to run

1. Open `Pothole_detection_pipeline_v2.ipynb` in Colab (File → Open notebook → GitHub tab, repository
   `AmirHastor1/RoadHazard-Pothole-detection`, branch `training-v2`).
2. Runtime → Change runtime type → T4 GPU.
3. Secrets (key icon): `KAGGLE_USERNAME` and `KAGGLE_KEY`, with Notebook access on.
4. Set the experiment in the `CFG` cell, then Runtime → Run all. Allow Google Drive access when asked.
5. If the session disconnects, open the notebook again and Run all with the same settings: training resumes.
6. Copy the results from `MyDrive/Sarajevo_Potholes/experiments.csv` into section 4.
