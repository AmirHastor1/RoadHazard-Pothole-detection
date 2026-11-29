# Podaci za detekciju rupa

Glavni izvor je RDD2022 v1 (Arya i saradnici), objavljen pod CC BY 4.0. Službeni označeni dio ima slike i Pascal VOC XML, a službeni test ima samo slike. Interni označeni test izdvaja se iz službenog treninga po grupama. Manifest `rdd2022-czech-india-v1` obuhvata češki i indijski dio, izabran da isti izvor s dvije zemlje bude dostupan i za probu na jednoj kartici. Generalizaciju na ostale zemlje treba posebno izmjeriti. [Službena arhiva i licenca](https://doi.org/10.6084/m9.figshare.21431547.v1) · [Šifrarnik autora i opis strukture](https://github.com/sekilab/RoadDamageDetector#damage-categories-to-be-considered)

Arhiva je lokalno preuzeta u `data/raw/RDD2022.zip`. Ima 13.264.172.619 bajtova i potvrđen Figshare MD5 `b62bd51d2ffcfaa76c60f234f0cc2bb3`. Manifest sadrži zaseban SHA-256 preuzetih čeških i indijskih ZIP-ova.

| Izvorna oznaka | Značenje | U ovom modelu |
|---|---|---|
| D00 | Uzdužna pukotina | Kontekst |
| D10 | Poprečna pukotina | Kontekst |
| D20 | Mrežasta pukotina | Kandidat za naredni eksperiment |
| D40 | Rupa | Jedina aktivna klasa, ID 1 u evaluatoru i TorchVisionu, ID 0 u YOLO-u |

Skup iz notebooka `anggadwisunarto/potholes-detection-yolov8` sadrži jednoklasne YOLO oznake. Notebook očekuje `train`, `valid` i `test`. Dostupni ispis potvrđuje 395 validacijskih slika i 1.394 objekta. Na javnoj stranici u ovoj sesiji nije bilo moguće potvrditi verziju, licencu, originalne rute ni porijeklo eventualnih augmentacija. Nije provjereno preklapanje s RDD2022. Zbog toga se rezultati notebooka navode odvojeno, a podaci se ne miješaju. [Kaggle stranica autora](https://www.kaggle.com/datasets/anggadwisunarto/potholes-detection-yolov8) · [Notebook](../Pothole_detection_initial_training.ipynb)

## Uvoz i granice podjele

XML mora biti čitljiv i dimenzije moraju odgovarati dekodiranoj slici. Prazan važeći XML ili XML s drugim klasama ima nula D40 objekata. Izostalu ili nevažeću oznaku validator evidentira i izdvaja. Okviri se prevode iz VOC konvencije 1-based inclusive u `[x1,y1,x2,y2]` s početkom u nuli i ekskluzivnim desnim/donjim rubom, režu na sliku i provjeravaju na pozitivnu površinu.

Identitet vožnje nije dostupan u korištenim metapodacima. Početna grupa je izvor i blok od 25 uzastopnih brojeva u izvornom ID-ju. Dodatno se povezuju parovi s Hamming udaljenošću pHash ≤3, uključujući parove iz različitih početnih blokova. Sadržajno identične slike se uklanjaju, a grupe s konfliktnim D40 oznakama izdvajaju. Cilj alokacije cijelih grupa je 70/15/15 po broju slika. Susjedni kadrovi preko granice bloka, posebno nakon veće promjene ugla ili osvjetljenja, i dalje mogu pripadati istoj vožnji. Broj grupa je broj procijenjenih grupa, a stvarni broj vožnji ostaje nepoznat.

Uz manifest idu CSV sa statistikom, datoteke izdvojene po razlogu i bliski parovi za pregled. Manifest sadrži SHA-256 arhiva, slike i procijenjene grupe, originalne okvire i fiksni razvojni podskup iz treninga. Kontakt lista audita uzorkuje 20 trening slika i prikazuje oznake u zelenoj boji.

Dva uvoza iz istih arhiva dala su identičan SHA-256 manifesta `e5556a909f51b63dd66c7cfef8a0b64d53bec2529b9b63925a17bc3400b0cf16`. Tehnički uvoz nije izdvojio nijednu sliku. Evidentirana su 42 pHash para različitih sadržajnih hashova. D40 je jedina mapirana klasa. D01, D11, D43, D44, D50 i D0w0 zadržani su kao izvorni metapodaci.

Vizuelno sam pregledao 20 trening kadrova sa 11 okvira. `Czech_002541` ima tri odvojena, mala označena objekta. `India_002875` obuhvata mokro oštećenje, a široki okvir `India_002713` pokriva prelaz između asfaltiranog i oštećenog dijela. Posljednja dva primjera pokazuju varijaciju konzistentnosti granice koju treba uzeti u obzir pri tumačenju AP na višem IoU-u. Sačuvane su objavljene oznake. [Kontakt lista](../reports/pilot/figures/audit-train.jpg) · [Statistika](../data/manifests/rdd2022-czech-india-v1.stats.csv)

Vizuelno sam pregledao osam od 29 bliskih parova unutar treninga. Uzorak je izabran sjemenom 17. Parovi prikazuju vrlo slične perspektive iste vrste dionice, a nekoliko ih se nalazi na istom prepoznatljivom raskršću s promijenjenim vozilima ili pješacima. `Czech_001761` i `Czech_003447` pokazuju zašto pHash grupiše i daleke ID-jeve. [Kontakt lista parova](../reports/pilot/figures/audit-near.jpg)

Pregledano je i 20 okvira uzorkovanih direktno iz liste trening objekata. Primjer `India_001820` prikazuje oštećenje u dubokoj sjeni, `India_004958` oštećenje na granici kadra, a `India_004629` široki prelaz na oštećenu podlogu. Ovaj pregled uključuje 19 indijskih i jedan češki okvir. [Uzorak okvira](../reports/pilot/figures/audit-boxes.jpg)

## Vodič za granice okvira

| Kadar | Pravilo |
|---|---|
| Vidljiv obod, npr. elipsa na sredini kolovoza | Najmanji vodoravni pravougaonik koji obuhvata vidljivi oštećeni rub |
| Rupa ulazi s lijevog ruba kadra | Okvir ide do lijevog ruba slike, obuhvata samo vidljivi dio |
| Tamna sjena bez oštećenog ruba | Negativan primjer. Sjena preko vidljive rupe ostaje izvan okvira ako prelazi rub |
| Lokva | Označiti vidljivi obod rupe ako je jasan. Ako voda skriva dijagnozu, u zapis ručne revizije unijeti neizvjesno |
| Ravan šaht ili zakrpa | Negativni primjeri za D40 |
| Šaht s jasno vidljivom visinskom razlikom | Kandidat za `sumnja_na_ulegnut_saht`, odvojiti ga od D40 i predati drugom označivaču |
| Dvije rupe s vidljivim pojasom asfalta između | Dva okvira, po jedan za svaki rub |

Pri ručnom označavanju kadar sa nerazriješenim objektom izuzeti iz nadzora i evaluacije zahvaćene klase dok ga ne pregledaju dva označivača. Javni manifest prenosi oznake autora uz tehničke provjere. Druga nezavisna lokalna anotacija, lokalne rute, fino podešavanje i mjerenje uticaja vode ili osvjetljenja čekaju takve podatke.
