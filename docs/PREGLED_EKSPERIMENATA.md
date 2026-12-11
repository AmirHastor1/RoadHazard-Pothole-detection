# Pregled eksperimenata i priprema odbrane

Projekt izvodi detekciju jedne klase, **rupe na kolovozu**. YOLO26 daje okvir i pouzdanost, a demonstracija može dopisati relativnu veličinu okvira kao udio površine slike. Za provjeru primjenjivosti u Sarajevu potreban je odvojeni skup označenih sarajevskih snimaka.

## Šta su kolege dodale

| Grana | Doprinos | Nalaz |
| --- | --- | --- |
| `new-training-with-size` (`a1356b7`) | YOLO26n na javnom Kaggle skupu, relativna veličina okvira, eksperimentalna procjena centimetara uz Depth Pro i opcionalne maske | Prikaz okvira i relativne veličine može se objasniti direktno. Trening je preskočio 21 sliku, a validacija još 5 zbog formata koje YOLO nije mogao pročitati. |
| `training-v2` (`0b07b3d`) | Uključuje prethodnu granu. Popravlja formate slika, izdvaja test iz treninga, sprema trening na Drive, ispituje 640 i 960 px te filtrira ugniježđene okvire u demonstraciji. | Eksperiment A ima dokumentovan test. Na 40 pregledanih fotografija dodatni filter uklonio je 7 od 105 detekcija. Taj filter nije primijenjen pri izračunu mAP-a. |

V2 je zabilježio primjere propuštenih rupa u sjeni i lažnih detekcija na rubovima i sjenama. U pregledu veličine na 105 detekcija, metrički i relativni razred složili su se u 41% slučajeva. Nedostaju terenska mjerenja koja bi potvrdila centimetre, pa demonstracija koristi samo površinu okvira na slici. [V1 notebook](https://github.com/AmirHastor1/RoadHazard-Pothole-detection/blob/a1356b72084b5cc1fa500f06541f04f4d850cc4d/Pothole_detection_new_pipeline_with_size.ipynb) · [Dokumentacija V2](https://github.com/AmirHastor1/RoadHazard-Pothole-detection/blob/0b07b3dcada0033535b712e794afd09fecbc314f/docs/TRAINING_V2.md)

## Colab trening i evaluacija

YOLO26n je treniran na Tesla T4 GPU-u uz Ultralytics 8.4.228. Veličina ulaza je 640 px, batch 16, seed 0, a limit 100 epoha. Trening je nastavljen od 22. epohe i završen nakon 87 epoha. Ultralytics je odabrao `best.pt` iz **62. epohe** prema validaciji i zaustavio trening nakon 25 epoha bez poboljšanja. [Konfiguracija i porijeklo artefakata](../rezultati/colab_yolo26n/eksperiment.json) · [Historija epoha](../rezultati/colab_yolo26n/results.csv) · [Graf treninga](../rezultati/colab_yolo26n/results.png)

| Podjela | Slike | Označene rupe | Precision | Recall | F1 | mAP50 | mAP50–95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Trening | 1.423 | 5.349 |  |  |  |  |  |
| Validacija | 296 | 1.056 | 0,793 | 0,706 | 0,747 | 0,785 | 0,515 |
| **Test** | **101** | **349** | **0,727** | **0,728** | **0,728** | **0,783** | **0,490** |

Notebook je pri pripremi ponovo zapisao 723 slike zbog formata ili čitljivosti. Među podjelama je izostavio **157 slika s identičnim dekodiranim pikselima**. Iz validacije je uklonjeno 100 kopija slika iz treninga. Iz testa su uklonjene 44 kopije iz treninga i 13 iz validacije. Slični kadrovi mogu proći provjeru identičnih piksela. [Manifest podjele](../data/manifests/potholes-kaggle-colab-v1.split.csv) · [Izostavljeni duplikati](../data/manifests/potholes-kaggle-colab-v1.duplicates.csv)

Testni odziv od 0,728 znači da je pri radnom pragu evaluacije pronađeno oko 73% označenih rupa. Test sadrži samo slike s označenim rupama. Za procjenu lažnih alarma na cestama bez rupa treba uključiti takve slike u lokalni test. [Izvorne metrike](../rezultati/colab_yolo26n/metrics.csv) · [Krivulja preciznosti i odziva](../rezultati/colab_yolo26n/BoxPR_curve.png)

### Demonstracija

Na osam validacijskih fotografija model je ispisao 14 okvira pri pragu pouzdanosti 0,25, uz filter ugniježđenih okvira od 0,80. Na `pothole_1681.jpg` ispisao je okvir s pouzdanošću 0,86 koji pokriva oko 28% slike. Na `pothole_1257.jpg`, koja ima jednu ljudsku oznaku, nije prikazao detekciju. Pragovi relativne veličine iz trening oznaka su 0,38%, 2,48% i 18,25% površine slike.

Slike i CSV-ovi demonstracije dostupni su lokalno u `modeli/colab_yolo26n/demo/`. Težine su u `modeli/colab_yolo26n/weights/best.pt`. Za ponovnu demonstraciju u Colabu koristi izvorni Kaggle ZIP, postavi `MODE = "evaluate"` i u `WEIGHTS` navedi težine s Drivea. Izvozni notebook s punim ispisima nalazi se lokalno u `Results_from_drive_after_run/`.

## Raniji eksperimenti

| Eksperiment | Skup | Slika | Precision | Recall | mAP50 | mAP50–95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| V1 YOLO26n, 30 epoha, 640 px | Kaggle val | 391 | 0,776 | 0,700 | 0,786 | 0,528 |
| V2 A YOLO26n, 100 epoha, 640 px | Kaggle val | 396 | 0,786 | 0,718 | 0,779 | 0,516 |
| V2 A YOLO26n, 100 epoha, 640 px | Kaggle test | 158 | 0,780 | 0,702 | 0,762 | 0,480 |
| V2 A YOLO26n, 100 epoha, 960 px pri evaluaciji | Kaggle test | 158 | 0,752 | 0,693 | 0,767 | 0,482 |
| Lokalni YOLO26n, 12 epoha, 640 px | RDD2022 Češka/Indija test | 1.585 | 0,209 | 0,102 | 0,087 | 0,030 |

Prva četiri reda prenesena su iz izvještaja kolega. Objavljeni rezultat V1 pokriva 391 validacijsku sliku, a V2 svih 396. Uz to su promijenjeni trajanje treninga, priprema slika i sastav trening skupa. Iz tih brojeva ne možemo izdvojiti efekat dužeg treninga. Uz V1 težine na Driveu može se ponoviti mjerenje na istoj validaciji. V1 je u izvornom trening skupu imao slike izdvojene za V2 test, pa njegovu evaluaciju ograničavamo na validaciju.

Za glavni prikaz koristimo 640 px. Na V2 testu je pri 960 px mAP50 porastao za 0,005, dok je recall pao za 0,009. V2 test obuhvata 158 slika, a Colab test nakon uklanjanja identičnih slika 101. Za poređenje V2 A i ovog Colab modela treba ih evaluirati na istoj izdvojenoj podjeli.

Posljednji red dolazi iz lokalne CPU evaluacije `modeli/rdd2022_yolo26n-2/weights/best.pt`. To je checkpoint kratkog RDD2022 treninga na 1.200 slika uz 300 za validaciju. Test sadrži 508 označenih rupa i 1.335 slika bez označene rupe. Ova provjera i Kaggle eksperimenti koriste različite snimke i postupke treninga. Zaključak o tome koji model se bolje prenosi mogao bi se izvesti iz evaluacije oba modela na istom, prethodno neviđenom testu. [RDD2022 manifest](../data/manifests/rdd2022-czech-india-v1.stats.csv)

Novi notebook je ponovio RDD2022 evaluaciju lokalno s Ultralytics 8.4.228. Na osam nasumično odabranih validacijskih fotografija RDD2022 model nije prikazao nijedan okvir pri pragu pouzdanosti 0,25.

## Pokretanje s postojećim podacima

Notebook po zadanim postavkama trenira YOLO26n na istom javnom izvoru koji su koristile obje grane. U `MyDrive/Sarajevo_Potholes/colab_runs/` čuva checkpoint i rezultate treninga. U `reports/` sprema metrike, manifest podjele i `demo.zip` s označenim fotografijama. [Colab notebook](../programi_za_treniranje/03_projekat_colab.ipynb)

- **Model kolega.** Ako imate V2 A `best.pt`, stavite ga na Drive i koristite `MODE = "evaluate"` sa njegovom putanjom u `WEIGHTS`. V2 ga je čuvao u `MyDrive/Sarajevo_Potholes/runs/V2_yolo26n_e100_640/weights/`. Za vanjski checkpoint uključite `EXTERNAL_TEST_CONFIRMED` samo kada ste provjerili porijeklo modela i da slike iz odabrane testne podjele nisu korištene za trening ili odabir modela.
- **RDD2022.** U radnom folderu je pripremljen `data/rdd/rdd2022-czech-india-v1-colab.zip` sa 1.200 trening, 300 validacijskih i 1.585 testnih slika. U Colabu postavite `DATASET = "rdd2022"` i `DATA_ZIP` na ZIP na Driveu. Za ponavljanje lokalne evaluacije koristite `MODE = "evaluate"`, kopirajte navedeni RDD2022 `best.pt` na Drive i postavite `EXTERNAL_TEST_CONFIRMED = True`. Ako na drugom računaru treba ponovo napraviti ZIP, spakujte foldere `images` i `labels` iz pripremljenog `data/rdd/yolo/rdd2022-czech-india-v1/`.
- **Sarajevo.** Pripremite označeni ZIP po uputama u notebooku i razdvojite vožnje ili dionice između treninga, validacije i testa. Pokrenite `DATASET = "sarajevo"` i `MODE = "train"` s javnim detektorom pod `WEIGHTS`. Notebook evaluira javni i lokalno dotrenirani model na istom lokalnom skupu. Za poređenje konfiguracija ostavite test za konačni izbor.

## Kako objasniti rezultat profesoru

1. **Zadatak.** Iz fotografije tražimo položaj svake rupe, pa kao izlaz koristimo okvire i pouzdanost detekcije.
2. **Trening.** Koristimo pretrenirani YOLO26n i dotreniramo ga za jednu klasu. Trening skup služi za učenje, validacija za izbor checkpointa, a izdvojeni test za završnu procjenu.
3. **Rezultat.** Colab YOLO26n na 101 izdvojenoj Kaggle slici pri 640 px ima mAP50 od 0,783 i recall od 0,728. U demonstraciji možemo pokazati jednu detekciju i jednu označenu rupu koju model nije prikazao pri pragu 0,25.
4. **Lokalna primjena.** Za potvrdu na sarajevskim cestama uporedit ćemo isti javni i dotrenirani model na označenim vožnjama koje nisu korištene za trening. Relativna veličina opisuje okvir u slici.
