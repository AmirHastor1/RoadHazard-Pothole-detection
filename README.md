# Pothole Detection on the Roads of Kanton Sarajevo

**Applying deep learning to detect potholes in road surfaces automatically**

Team: Amir Hastor, Emina Sirbubalo, Amer Mujalo, Armin Begić

Project journal: [Google_Docs](https://docs.google.com/document/d/1_OgQjzoGcBOIHnUtnlJXDWU63KY9wT9o/edit?usp=sharing&ouid=109065811350450648840&rtpof=true&sd=true)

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
| Own photos from Kanton Sarajevo | Road photos taken by the team ([Google Drive](https://drive.google.com/drive/folders/1SxX-tdxKzlUZd1wmjlcispqJCvmiWaoN?usp=sharing)) | Checking the model on local roads |

The Kaggle dataset is split into training (1,423 images), validation (396) and test (158). The test set is never used during training, so it gives an honest estimate of accuracy on new images. Before training, images that YOLO could not read were repaired, so that no image was lost.

A simple tool for drawing boxes around potholes was built to label the team's own photos.

## 4. Approach

We use models from the **YOLO** family [6], in the Ultralytics YOLO26 implementation [8], with transfer learning: we start from pretrained weights and fine-tune them for one class, pothole. The work went through three versions:

| Version | What was done | Test mAP50 |
| --- | --- | --- |
| V1 | YOLO26n (30 epochs) and pothole severity from box size | (validation only: 0.786) |
| V2 | Data repair, separate test set, longer training (100 epochs), training saved to Google Drive | 0.762 |
| V3 | Larger YOLO26s model, with stronger regularisation and data augmentation | **0.776** |

V3 is currently the best model. Charts and confusion matrices for every training run are in [docs/RESULTS.md](docs/RESULTS.md). Details are in [docs/TRAINING_V2.md](docs/TRAINING_V2.md) and [docs/TRAINING_V3.md](docs/TRAINING_V3.md), and the full course of the work, with the authors of each stage, is in [docs/IMPLEMENTATION_WORKFLOW.md](docs/IMPLEMENTATION_WORKFLOW.md).

## 5. Testing in the Rupolov app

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

## 6. Repository structure

| Path | Contents |
| --- | --- |
| `training/Pothole_detection_initial_training.ipynb` | First training on the Kaggle dataset |
| `training/Pothole_detection_new_pipeline_with_size.ipynb` | V1: detection and severity rating |
| `training/Pothole_detection_pipeline_v2.ipynb` | V2 |
| `training/Pothole_detection_pipeline_v3.ipynb` | V3 (best public-dataset model) |
| `training/Pothole_detection_training_v3_recall_optimization.ipynb` | Training V3 Recall Optimization |
| `training/Pothole_detection_YOLOv8_v1.ipynb` | Pothole Detection YOLOv8 Version 1, joint Kaggle and Sarajevo training |
| `training/Pothole_detection_YOLOv8_v2.ipynb` | Pothole Detection YOLOv8 Version 2, Kaggle training followed by Sarajevo fine-tuning |
| `training/Pothole_detection_sarajevo_fine_tuning.ipynb` | Fine-tuning V1 on Sarajevo road photos |
| `training/Pothole_detection_sarajevo_fine_tuning_v2.ipynb` | Fine-tuning V2 on Sarajevo road photos (960 px, frozen backbone, val threshold sweep) |
| `annotation-editor/` | Local tool for labelling potholes and exporting YOLO datasets |
| `docs/` | Documentation of the experiments and the course of the work |

Training V2, Training V3 and Fine-tuning V2 run in Google Colab with a T4 GPU. Training V3 Recall Optimization, Fine-tuning V1 and both YOLOv8 notebooks run locally. [The YOLOv8 report](docs/YOLOV8.md) covers both versions and compares them with Fine-tuning V2. See the [Training V3 Recall Optimization results](docs/TRAINING_V3_RECALL_OPTIMIZATION.md), [Fine-tuning V1 results](docs/FINE_TUNING_V1.md), [Fine-tuning V2 results](docs/FINE_TUNING_V2.md) and [annotation editor guide](annotation-editor/README.md).

## 7. References

[1] Maeda, H., Sekimoto, Y., Seto, T., Kashiyama, T., Omata, H. (2018). *Road damage detection using deep neural networks with images captured through a smartphone.* arXiv:1801.09454. https://arxiv.org/abs/1801.09454

[2] AAA (2016). *Pothole damage costs U.S. drivers $3 billion annually.* AAA Oregon/Idaho, 16 February 2016. https://info.oregon.aaa.com/pothole-damage-costs-u-s-drivers-3-billion-annually

[3] Ma, N., Fan, J., Wang, W., Wu, J., Jiang, Y., Xie, L., Fan, R. (2022). *Computer vision for road imaging and pothole detection: a state-of-the-art review of systems and algorithms.* **Transportation Safety and Environment**. arXiv:2204.13590. https://arxiv.org/abs/2204.13590

[4] Skupština Kantona Sarajevo (2017). *Zakon o uređenju saobraćaja na području Kantona Sarajevo* [Law on Traffic Regulation in Kanton Sarajevo]. Adopted 5 July 2017. https://www.centar.ba/upload/modules/documents/2023/bfcf9b49c1044ad0c442a4dc1ddc3099.pdf

[5] Skupština Kantona Sarajevo (2023). *Zaključci Skupštine Kantona Sarajevo s Prve hitne sjednice, 9. juni 2023.* [Conclusions of the First Urgent Session of the Assembly of Kanton Sarajevo, 9 June 2023], No. 01-04-27085/23. https://ks105.ks.gov.ba/sites/default/files/2024-08/zakljucci_sigurnost_saobracaja.pdf

[6] Redmon, J., Divvala, S., Girshick, R., Farhadi, A. (2016). *You Only Look Once: Unified, real-time object detection.* **Proc. IEEE CVPR 2016**, 779-788. https://doi.org/10.1109/CVPR.2016.91

[7] anggadwisunarto. *Potholes Detection YOLOv8* [Data set]. Kaggle. https://www.kaggle.com/datasets/anggadwisunarto/potholes-detection-yolov8

[8] Ultralytics. *Ultralytics YOLO* [Software]. https://github.com/ultralytics/ultralytics
