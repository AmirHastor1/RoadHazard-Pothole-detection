# Pothole Detection on the Roads of Kanton Sarajevo

**Applying deep learning to detect potholes in road surfaces automatically**

Team: Amir Hastor, Emina Sirbubalo, Amer Mujalo, Armin Begić

Project journal: [Google Drive](https://drive.google.com/drive/folders/1og4wYMJOKf1eTFbt8V65yV9iZigZ5Xt-?usp=drive_link)

## 1. Task

The goal of the project is a model that takes a photo of a road and **finds every pothole and marks where it is**.

- **Input:** a photo or video frame of the road, taken from a vehicle or with a phone.
- **Output:** a bounding box around every pothole found, with a confidence score. This is object detection, not just a "pothole / no pothole" answer.
- **In addition:** every pothole found gets a severity rating (**small, medium, large or critical**) based on the size of its box in the image, so it is clear which potholes should be repaired first.
- **Success measures:** precision, recall and mAP. Recall matters most, because a missed pothole is a bigger safety problem than a false alarm.

The task is hard because potholes are often small and far from the camera, light, shadows and wet surfaces change, and patches, manholes, cracks and puddles look similar to potholes. Earlier work on smartphone road images also found that recall for the damage class that includes potholes was low compared with other types of damage [1].

## 2. Motivation

**Safety and cost.** Potholes damage vehicles and endanger traffic. The American Automobile Association (AAA) estimated that pothole damage costs drivers in the USA about 3 billion dollars a year [2]. These are US figures and are used here only to show the scale of the problem.

**Manual inspection is slow and expensive.** Regular road inspections take people and time. Research shows that road damage can be detected with a low-cost camera or phone in a vehicle [1], and convolutional neural networks are now the main approach to this task [3].

**A real problem in Sarajevo.** Potholes are a common sight on the roads of Kanton Sarajevo. Many of them are never reported, so they stay unrepaired for a long time and keep damaging vehicles and putting drivers at risk. A tool that finds potholes automatically from ordinary road photos makes it easier to record them and report them to those responsible for repairs.

**Local context.** The traffic law of Kanton Sarajevo requires road managers to monitor road condition continuously and to act urgently when road damage endangers traffic safety [4]. In 2023 the Cantonal Assembly also called for urgent action based on a study of dangerous road sections [5]. Automatic pothole detection can help monitor roads systematically and with less effort.

**Lack of local data.** Public pothole datasets contain images from other countries, but not from Bosnia and Herzegovina. Checking how well the model works on local roads is therefore an important part of the project.

## 3. Data

| Dataset | Description | Role in the project |
| --- | --- | --- |
| Kaggle Potholes Detection [7] | About 2,000 photos with one class (pothole), already in YOLO format | Training and evaluating the models |
| Own photos from Kanton Sarajevo | Road photos taken by the team ([Google Drive](https://drive.google.com/drive/folders/1SxX-tdxKzlUZd1wmjlcispqJCvmiWaoN?usp=sharing)) | Fine-tuning and testing the model on local roads |

| Dataset | Training | Validation | Test |
| --- | ---: | ---: | ---: |
| Kaggle | 1,423 | 396 | 158 (593 potholes) |
| Sarajevo | 109 | 33 | 67 (60 potholes, plus 30 photos of roads without potholes) |

The test sets are never used during training, so they give an honest estimate of accuracy on new photos. The Sarajevo photos are split **by road section**, so photos of the same street never appear in both training and test. They were labelled with the team's own [annotation editor](annotation-editor/README.md).

## 4. Approach

We use models from the **YOLO** family [6], in the Ultralytics implementation [8], with transfer learning: we start from pretrained weights and train them for one class, pothole. The work had three steps.

**1. Training on the public Kaggle dataset (YOLO26)**

| Version | What was done | Kaggle test mAP50 |
| --- | --- | --- |
| V1 | YOLO26n (30 epochs) and pothole severity from box size | (validation only: 0.786) |
| V2 | Data repair, separate test set, longer training (100 epochs) | 0.762 |
| V3 | Larger YOLO26s model, with stronger regularisation and data augmentation | **0.776** |

**2. Fine-tuning on Sarajevo photos**

V3 found only 17 of 60 potholes on Sarajevo roads, so it was fine-tuned on the team's own labelled photos.

| Version | What was done | Sarajevo test: potholes found / 60 |
| --- | --- | --- |
| V3 without fine-tuning | Trained on Kaggle only | 17 |
| Fine-tuning V1 | Corrected labels, 640 px | 18 |
| Fine-tuning V2 | 960 px, first layers frozen, threshold chosen on validation | **34** (42 at the validation threshold) |

**3. Comparison with YOLOv8**

To check whether another architecture does better, YOLOv8s was trained in two ways:

| Version | What was done | Sarajevo test: potholes found / 60 |
| --- | --- | --- |
| YOLOv8 V1 | Kaggle and Sarajevo photos trained together | 38 |
| YOLOv8 V2 | Kaggle first, then fine-tuned on Sarajevo | **46** |

The YOLOv8 numbers use each model's validation-selected threshold. Training on Kaggle first and then on Sarajevo works better than mixing both datasets.

**Also tested: recall optimization.** Without retraining, V3 was run on several processed versions of each photo (higher contrast, mirrored). On Sarajevo, recall rose from 28% to 43%, but false alarms rose as well.

## 5. Results

| Data | Best model | Result |
| --- | --- | --- |
| Kaggle | V3 (YOLO26s) | Test mAP50 **0.776** |
| Sarajevo | Fine-tuning V2 (YOLO26s) | **42 of 60** potholes found, best F1 (best balance) |
| Sarajevo | YOLOv8 V2 | **46 of 60** potholes found, with more false alarms |

A model trained only on public data found 17 of 60 potholes on Sarajevo roads. Fine-tuning on local photos more than doubled that. The main remaining problem is false alarms on roads without potholes.

> **All results, charts and confusion matrices are in [docs/RESULTS.md](docs/RESULTS.md).** Who did what at each stage is in [docs/IMPLEMENTATION_WORKFLOW.md](docs/IMPLEMENTATION_WORKFLOW.md).

## 6. Testing in the Rupolov app

The model was tested in real use through **Rupolov**, a web app for reporting potholes, which is in a separate repository. In Rupolov the model runs on new photos sent by citizens, outside the training notebooks, and its output decides which reports the road service handles first.

**How a report moves through the app:**

1. **A citizen reports a pothole.** They take a photo of the pothole, enter the address or use their GPS location, and can add a short description.
2. **The AI model analyses the photo.** The model checks whether the photo shows a pothole, gives its confidence, and rates the pothole's size (for example, "large" with 83.4 % confidence).
3. **An inspector reviews the report.** The road service inspector checks the report, creates a work order and sends a repair crew to the site. Reports rated as the most critical are handled first.
4. **The citizen follows the status.** The report status (for example, "pending") is shown in the app until the pothole is repaired.

| Home page | New report | Report with AI analysis |
| --- | --- | --- |
| ![Rupolov home page](docs/images/rupolov/01_home.png) | ![New pothole report form](docs/images/rupolov/02_new_report.png) | ![Report details with AI size rating and confidence](docs/images/rupolov/03_report_details.png) |

This shows how the detector fits into a real process: instead of potholes staying unreported, citizens can report them in a few steps, and the model's size rating helps the road service decide what to repair first.

## 7. Repository structure

```
training/                        Notebooks, in the order they were made
  1. Kaggle training
    Pothole_detection_initial_training.ipynb            First baseline
    Pothole_detection_new_pipeline_with_size.ipynb      V1: detection + size rating
    Pothole_detection_pipeline_v2.ipynb                 V2
    Pothole_detection_pipeline_v3.ipynb                 V3, best on Kaggle
    Pothole_detection_training_v3_recall_optimization.ipynb   V3 recall optimization
  2. Sarajevo fine-tuning
    Pothole_detection_sarajevo_fine_tuning.ipynb        Fine-tuning V1
    Pothole_detection_sarajevo_fine_tuning_v2.ipynb     Fine-tuning V2, best balance
  3. YOLOv8 comparison
    Pothole_detection_YOLOv8_v1.ipynb                   Kaggle + Sarajevo together
    Pothole_detection_YOLOv8_v2.ipynb                   Kaggle, then Sarajevo

docs/
  RESULTS.md                     All results, charts and confusion matrices
  IMPLEMENTATION_WORKFLOW.md     Course of the work: what, why and who
  TRAINING_V2.md, TRAINING_V3.md, TRAINING_V3_RECALL_OPTIMIZATION.md
  FINE_TUNING_V1.md, FINE_TUNING_V2.md, YOLOV8.md     Details of each stage
  images/                        Charts and screenshots

annotation-editor/               Local tool for labelling potholes (start: Start Editor.cmd)
```

All notebooks are in the `training/` folder; the grouping above is only for reading. V2, V3 and Fine-tuning V2 run in Google Colab with a T4 GPU, the others run locally.

## 8. References

[1] Maeda, H., Sekimoto, Y., Seto, T., Kashiyama, T., Omata, H. (2018). *Road damage detection using deep neural networks with images captured through a smartphone.* arXiv:1801.09454. https://arxiv.org/abs/1801.09454

[2] AAA (2016). *Pothole damage costs U.S. drivers $3 billion annually.* AAA Oregon/Idaho, 16 February 2016. https://info.oregon.aaa.com/pothole-damage-costs-u-s-drivers-3-billion-annually

[3] Ma, N., Fan, J., Wang, W., Wu, J., Jiang, Y., Xie, L., Fan, R. (2022). *Computer vision for road imaging and pothole detection: a state-of-the-art review of systems and algorithms.* **Transportation Safety and Environment**. arXiv:2204.13590. https://arxiv.org/abs/2204.13590

[4] Skupština Kantona Sarajevo (2017). *Zakon o uređenju saobraćaja na području Kantona Sarajevo* [Law on Traffic Regulation in Kanton Sarajevo]. Adopted 5 July 2017. https://www.centar.ba/upload/modules/documents/2023/bfcf9b49c1044ad0c442a4dc1ddc3099.pdf

[5] Skupština Kantona Sarajevo (2023). *Zaključci Skupštine Kantona Sarajevo s Prve hitne sjednice, 9. juni 2023.* [Conclusions of the First Urgent Session of the Assembly of Kanton Sarajevo, 9 June 2023], No. 01-04-27085/23. https://ks105.ks.gov.ba/sites/default/files/2024-08/zakljucci_sigurnost_saobracaja.pdf

[6] Redmon, J., Divvala, S., Girshick, R., Farhadi, A. (2016). *You Only Look Once: Unified, real-time object detection.* **Proc. IEEE CVPR 2016**, 779-788. https://doi.org/10.1109/CVPR.2016.91

[7] anggadwisunarto. *Potholes Detection YOLOv8* [Data set]. Kaggle. https://www.kaggle.com/datasets/anggadwisunarto/potholes-detection-yolov8

[8] Ultralytics. *Ultralytics YOLO* [Software]. https://github.com/ultralytics/ultralytics
