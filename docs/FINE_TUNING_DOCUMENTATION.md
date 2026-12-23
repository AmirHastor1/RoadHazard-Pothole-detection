# RoadHazard | Fine-tuning YOLO26s za detekciju rupa u Sarajevu

> Datoteke eksperimenata i grafikoni dostupni su u lokalnom paketu `Drive_upload`.

**23. decembar 2026.** · 209 fotografija · 21 dionica · 4 verzije podataka · 7 završenih treninga

**Koji model koristiti za narednu probu na cesti?** Za početnu probu pri pragu sigurnosti od 25% odabrao bih **model D**, treniran na 109 kropovanih originala s dorađenim oznakama. Na 67 testnih slika smanjio je broj pogrešnih okvira sa 58 na 10 u odnosu na Arminov početni model. Ispravno je locirao 18 od 60 označenih rupa, jednu više od početnog modela. Glavni dobitak je manje pogrešnih upozorenja. **Još 42 rupe ostale su neotkrivene.**

[Model D · best.pt](../Drive_upload/modeli/sarajevo_dorada_originali_armin_gpu/best.pt) · [Notebook](../training/Pothole_detection_sarajevo_fine_tuning.ipynb) · [Test po fotografiji](../Drive_upload/analiza/test_po_slici.csv) · [Galerija oznaka](../Drive_upload/data/sarajevo_dorada_yolo/review_labels/index.html)

![Poređenje pogodaka i pogrešnih okvira na svih 67 testnih fotografija](../Drive_upload/analiza/poredjenje.png)

## Rezultati na istom testu

Svih pet modela ocijenjeno je na **istih 67 kropovanih fotografija s dorađenim oznakama**. Na 37 slika nalazi se ukupno 60 označenih rupa, a 30 slika je bez označenih rupa. Jedna fotografija može sadržavati više pogodaka i više lažnih alarma.

| Model i podaci za trening | mAP@50 | mAP@50–95 | Slike s pogotkom / 37 | Slike s lažnim alarmom / 30 |
|---|---:|---:|---:|---:|
| [Armin · početni model](../Drive_upload/modeli/best_model_armin.pt) | 15,93% | 5,59% | 13 | 15 |
| [A · puni kadar, početne oznake](../Drive_upload/modeli/sarajevo_armin_gpu/best.pt) | 31,08% | 11,73% | 9 | 6 |
| [B · kropovano, početne oznake](../Drive_upload/modeli/sarajevo_cropped_armin_gpu/best.pt) | 37,21% | 14,10% | **17** | 6 |
| [C · dorada, 244 dodatne kopije](../Drive_upload/modeli/sarajevo_dorada_armin_gpu/best.pt) | **43,85%** | 14,04% | 4 | **1** |
| [D · dorada, samo originali](../Drive_upload/modeli/sarajevo_dorada_originali_armin_gpu/best.pt) | 42,71% | **16,13%** | 15 | 5 |

**Čitanje tabele.** Posljednje dvije kolone koriste prag sigurnosti od 25%. Slika s pogotkom ima barem jednu predikciju čiji se okvir s oznakom preklapa dovoljno da IoU bude najmanje 0,50. IoU je površina presjeka podijeljena površinom unije dva okvira. Lažni alarm u posljednjoj koloni znači da je model prijavio barem jednu rupu na slici bez oznaka.

**Zašto C ima najveći mAP@50 i samo četiri pogođene slike?** mAP@50 sažima odnos preciznosti i odziva kroz više pragova sigurnosti. Za jednu klasu to je AP pri IoU od 0,50. Model C visoko rangira dio ispravnih detekcija, ali pri fiksnom pragu od 25% prijavi ukupno samo osam okvira. Od toga je pet ispravnih. mAP@50–95 dodatno vrednuje preciznost položaja okvira kroz deset pragova IoU od 0,50 do 0,95.

### Svaka označena rupa računa se zasebno

| Model | Pogoci | Pogrešni okviri | Propuštene rupe | Preciznost | Odziv | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Armin | 17 | 58 | 43 | 22,67% | 28,33% | 25,19% |
| A | 11 | 13 | 49 | 45,83% | 18,33% | 26,19% |
| B | **20** | 15 | **40** | 57,14% | **33,33%** | **42,11%** |
| C | 5 | **3** | 55 | 62,50% | 8,33% | 14,71% |
| D | 18 | 10 | 42 | **64,29%** | 30,00% | 40,91% |

Za fiksni prag od 25% svaki predviđeni okvir redom od najviše sigurnosti uparen je s preostalom oznakom najvećeg IoU, uz minimum 0,50. Svaka oznaka može biti pogođena jednom. Pogrešni okviri uključuju i greške na fotografijama s rupama. Preciznost pokazuje udio pogodaka među prijavljenim okvirima, odziv udio pronađenih rupa, a F1 njihovu harmonijsku sredinu. [Svih 335 kombinacija modela i slike](../Drive_upload/analiza/test_po_slici.csv)

**Odluka zavisi od cijene greške.** Model B nalazi dvije dodatne rupe u odnosu na D, uz pet dodatnih pogrešnih okvira. Model C daje najmanje lažnih alarma, ali propušta 55 od 60 rupa. Model D ima najveću preciznost na ovom pragu i najviši mAP@50–95. Razlika od dvije rupe između B i D dovoljno je mala da na drugoj vožnji redoslijed može biti drugačiji.

## Kako su nastale četiri verzije dataseta

Fotografije su podijeljene po dionicama. Trening koristi 11 dionica, validacija tri, a test sedam. U sva četiri eksperimenta sačuvan je isti raspored 109 izvornih trening slika, 33 validacijske i 67 testnih. Modeli A, B i C dobili su i po 244 unaprijed pripremljene kopije u treningu.

| Verzija | Šta se mijenjalo | Train | Val | Test | Oznake na originalima |
|---|---|---:|---:|---:|---:|
| [A · sarajevo](../Drive_upload/data/sarajevo/manifest.csv) | Puni kadar iz vozila | 353 | 33 | 67 | 122 |
| [B · sarajevo_cropped](../Drive_upload/data/sarajevo_cropped/manifest.csv) | Rez kadra i preračunate koordinate | 353 | 33 | 67 | 122 |
| [C · sarajevo_dorada_yolo](../Drive_upload/data/sarajevo_dorada_yolo/manifest.csv) | Ručno dorađene oznake, postojeće kopije | 353 | 33 | 67 | 206 |
| [D · sarajevo_dorada_originali](../Drive_upload/data/sarajevo_dorada_originali/manifest.csv) | Samo dorađeni originali | 109 | 33 | 67 | 206 |

### 1. Puni kadar i prag sigurnosti

Na prvim vizuelizacijama početni model povremeno je označavao dijelove vozila iz kojeg je snimano. Na prvobitnom testu pri pragu 25% i početni model i A locirali su rupu na 2 od 19 pozitivnih slika. Broj negativnih slika s alarmom pao je sa 31 na 8 od 48.

| Prag sigurnosti | Armin · pogoci / 19 slika | Armin · alarmi / 48 slika | A · pogoci / 19 slika | A · alarmi / 48 slika |
|---|---:|---:|---:|---:|
| 10% | 3 | 39 | 7 | 27 |
| 25% | 2 | 31 | 2 | 8 |
| 50% | 0 | 19 | 0 | 0 |

Spuštanje praga modela A sa 25% na 10% vratilo je pet pozitivnih slika, uz 19 dodatnih negativa s lažnim alarmom. U galerijama prvog eksperimenta zeleni okviri su oznake, a narandžasti predikcije s procjenom sigurnosti. [Prije fine-tuninga](../Drive_upload/rezultati/sarajevo_armin_gpu/vizuelizacije/prije_fine_tuninga/) · [Nakon fine-tuninga](../Drive_upload/rezultati/sarajevo_armin_gpu/vizuelizacije/poslije_fine_tuninga/)

### 2. Uklanjanje haube i provjera uticaja kadra

Rez je prilagođen fotografijama, uz očuvanje označenih rupa i preračunavanje koordinata prema novim dimenzijama. Kod fotografije IMG_2792 donji rub je proširen zbog oznake blizu haube. [Pregled rezova](../Drive_upload/data/sarajevo_cropped/review/index.html) · [Koordinate rezova](../Drive_upload/data/sarajevo_cropped/crops.csv)

![Lijevo je original s rubom reza, desno kadar za trening. Zelena oznaka ostaje iznad donjeg ruba.](../Drive_upload/data/sarajevo_cropped/review/par_130.jpg)

Oba checkpointa isprobana su na punom i kropovanom kadru s početnim oznakama. Time se vidi koliko rezultat zavisi i od obrade fotografije pri predikciji.

| Model | Kadar pri testiranju | mAP@50 | mAP@50–95 | Slike s pogotkom / 19 | Slike s alarmom / 48 |
|---|---|---:|---:|---:|---:|
| A | Puni | 7,12% | 3,12% | 2 | 8 |
| A | Kropovani | 10,33% | 3,40% | 1 | 11 |
| B | Puni | 11,34% | 3,65% | 2 | 7 |
| B | Kropovani | 9,67% | 2,88% | 5 | 15 |

Kod početnog modela kropovanje je promijenilo broj negativnih slika s alarmom sa 31 na 33. Na osnovu ukupnog broja alarma ne može se utvrditi koliko se odnosilo baš na haubu. Model B je na kropovanim slikama pronašao najviše pozitivnih fotografija u ovoj provjeri, uz najveći broj lažnih alarma među četiri kombinacije.

### 3. Ručna dorada oznaka

Svih 209 kropovanih originala pripremljeno je za lokalni editor s izmjenjivim Pascal VOC XML okvirima. Nakon pregleda oznake su izvezene u YOLO format s jednom klasom `0 pothole`. Na 46 ranije negativnih fotografija dodane su oznake, a dvije ranije pozitivne ostale su bez oznaka. [Izvorni XML](../Drive_upload/izvori/Originalne_slike/annotations/xmls/) · [Dorađeni XML](../Drive_upload/izvori/sarajevo_dorada/annotations/xmls/)

| Dio skupa | Slike s rupama prije → poslije | Označene rupe prije → poslije |
|---|---:|---:|
| Train, samo originali | 61 → 73 | 91 → 117 |
| Val | 6 → 20 | 7 → 29 |
| Test | 19 → 37 | 24 → 60 |
| **Ukupno** | **86 → 130** | **122 → 206** |

**Promjena oznaka mijenja i rezultat mjerenja.** Isti model B na istim kropovanim fotografijama imao je 9,67% mAP@50 prema početnim oznakama i 37,21% prema dorađenim. Razlika od 27,54 procentna poena nastala je pri ponovnoj ocjeni istih težina. Zato se modeli za izbor na početku izvještaja porede prema istoj verziji oznaka.

### 4. Provjera augmentacija i trening samo na originalima

Za 61 kadar napravljene su četiri varijante po slici, zrcaljenje, zatamnjenje, posvjetljivanje i zamućenje. Svih 244 kopije u C provjerene su prema dorađenom XML-u. Zrcaljenje mijenja horizontalnu koordinatu centra u `1 − x`. Ostale tri transformacije zadržavaju položaj okvira. Ukupno je potvrđeno 396 okvira i osam praznih oznaka. [Galerija originala i kopija](../Drive_upload/data/sarajevo_dorada_yolo/review_labels/index.html) · [Veza kopija s originalima](../Drive_upload/data/sarajevo_dorada_yolo/variants.csv)

Kopije su napravljene prije dorade, pa 61 odabrani kadar ima veću težinu u modelu C. Nove pozitivne slike nisu dobile isti broj kopija. Model D koristi svaki od 109 originala jednom po epohi prije ugrađenih transformacija. Trening zadržava Ultralyticsove transformacije tokom učitavanja podataka. Mosaic je isključen u svim runovima.

Uklanjanjem kopija broj pogođenih pozitivnih slika pri 25% porastao je sa 4 na 15. Broj negativa s alarmom porastao je s 1 na 5. mAP@50 je pao za 1,14 procentnih poena, dok je mAP@50–95 porastao za 2,09. Oba treninga trajala su šest epoha, ali je C po epohi obrađivao više slika. Učinak kopija zato je povezan i s brojem koraka optimizacije.

### 5. Rano zaustavljanje i ponovljivost

Uz `patience=5` trening D završio je nakon šest epoha. Uz `patience=12` završio je nakon 13. U oba slučaja najbolji validacijski mAP@50–95 bio je **19,54% u prvoj epohi**. Nakon pada na 11,75% u trećoj, rezultat se oporavio do 16,59% u trinaestoj. Produženje je koštalo oko 100 sekundi. Direktna provjera tenzora oba najbolja checkpointa potvrdila je identične težine. Notebook zato opet koristi `patience=5`.

![Validacijski rezultat po epohama uz označen kraj kraćeg treninga](../Drive_upload/analiza/epohe.png)

Ponovljeni trening B ponovo je učitao `sarajevo_cropped`, što se vidi u [zabilježenoj konfiguraciji](../Drive_upload/rezultati/sarajevo_cropped_armin_gpu-2/args.yaml). Prvi trening s novim oznakama je C. Kod ponavljanja modela B i C provjera je također potvrdila identične težine u odgovarajućim parovima `best.pt`. Sva ponavljanja koriste isti seed 17.

## Gdje model D propušta rupe

Na dionicama `apartments` i `brick` model je pogodio 6 od 42 oznake. Na preostalih pet dionica pogodio je 12 od 18. Prve dvije dionice čine **36 od 42 propuštene rupe**. Tu vrijedi prvo pregledati promašene okvire i prikupiti dodatne trening primjere sa sličnih lokacija. Brojke predstavljaju oznake na fotografijama. Ista fizička rupa može se pojaviti u više kadrova.

![Broj pogodaka modela D na sedam testnih dionica](../Drive_upload/analiza/dionice.png)

Testne slike su pregledane, njihove oznake dorađivane i rezultati više puta korišteni za poređenje. Za nezavisnu procjenu na novoj vožnji prag treba odabrati na validaciji i fiksirati ga prije evaluacije. Posebno vrijedi pratiti propuštene rupe i broj lažnih alarma po dionici.

## Evidencija sedam treninga

Svaki je trening krenuo od Arminovog YOLO26s checkpointa. Korišteni su Python 3.12, PyTorch 2.6.0+cu124, Ultralytics 8.4.244 i RTX 3050 Ti Laptop s 4 GB VRAM-a. Ulazna veličina je 640 px, batch 2, mješovita preciznost uključena, AdamW s početnim korakom 0,001 i kosinusnim rasporedom. Maksimum je 15 epoha. Ukupno vrijeme iz posljednjih redova trening CSV-ova iznosi približno 38 min 43 s.

Vrijednosti mAP u ovoj tabeli potiču iz originalnih testnih izvještaja svakog runa. A koristi puni kadar sa starim oznakama, B kropovane slike sa starim oznakama, a C i D kropovane slike s dorađenim oznakama.

| Eksperiment | Epoha izbora / završna | Vrijeme | mAP@50 | mAP@50–95 | Arhiva |
|---|---:|---:|---:|---:|---|
| A · puni kadar | 15 / 15 | 9:49 | 7,12% | 3,12% | [Test](../Drive_upload/rezultati/sarajevo_armin_gpu/compare.json) · [Epohe](../Drive_upload/rezultati/sarajevo_armin_gpu/results.csv) · [Modeli](../Drive_upload/modeli/sarajevo_armin_gpu/) |
| B · rez kadra | 8 / 13 | 8:16 | 9,67% | 2,88% | [Test](../Drive_upload/rezultati/sarajevo_cropped_armin_gpu/compare.json) · [Epohe](../Drive_upload/rezultati/sarajevo_cropped_armin_gpu/results.csv) · [Modeli](../Drive_upload/modeli/sarajevo_cropped_armin_gpu/) |
| B · ponavljanje | 8 / 13 | 8:19 | 9,67% | 2,88% | [Test](../Drive_upload/rezultati/sarajevo_cropped_armin_gpu-2/compare.json) · [Epohe](../Drive_upload/rezultati/sarajevo_cropped_armin_gpu-2/results.csv) · [Modeli](../Drive_upload/modeli/sarajevo_cropped_armin_gpu-2/) |
| C · dorada | 1 / 6 | 3:57 | 43,85% | 14,04% | [Test](../Drive_upload/rezultati/sarajevo_dorada_armin_gpu/compare.json) · [Epohe](../Drive_upload/rezultati/sarajevo_dorada_armin_gpu/results.csv) · [Modeli](../Drive_upload/modeli/sarajevo_dorada_armin_gpu/) |
| C · ponavljanje | 1 / 6 | 3:53 | 43,85% | 14,04% | [Test](../Drive_upload/rezultati/sarajevo_dorada_armin_gpu-2/compare.json) · [Epohe](../Drive_upload/rezultati/sarajevo_dorada_armin_gpu-2/results.csv) · [Modeli](../Drive_upload/modeli/sarajevo_dorada_armin_gpu-2/) |
| D · originali, patience 5 | 1 / 6 | 1:25 | 42,71% | 16,13% | [Test](../Drive_upload/rezultati/sarajevo_dorada_originali_armin_gpu/compare.json) · [Epohe](../Drive_upload/rezultati/sarajevo_dorada_originali_armin_gpu/results.csv) · [Modeli](../Drive_upload/modeli/sarajevo_dorada_originali_armin_gpu/) |
| D · originali, patience 12 | 1 / 13 | 3:05 | 42,71% | 16,13% | [Test](../Drive_upload/rezultati/sarajevo_dorada_originali_patience12_armin_gpu/compare.json) · [Epohe](../Drive_upload/rezultati/sarajevo_dorada_originali_patience12_armin_gpu/results.csv) · [Modeli](../Drive_upload/modeli/sarajevo_dorada_originali_patience12_armin_gpu/) |

## Kako koristiti arhivu

| Folder | Sadržaj |
|---|---|
| [data](../Drive_upload/data/) | Četiri korištena YOLO dataseta, manifesti, podjele, galerije i dodatni stress skupovi gdje postoje. Stress slike su izvan prijavljenog testa. |
| [modeli](../Drive_upload/modeli/) | Arminov početni model i sedam parova `best.pt` i `last.pt`. Za prikazane testove korišten je `best.pt`. |
| [rezultati](../Drive_upload/rezultati/) | Izvorni `args.yaml`, `results.csv`, `compare.json`, krive učenja, matrice zabune i primjeri predikcija. Naziv foldera povezuje rezultat s modelom. |
| [analiza](../Drive_upload/analiza/) | Grafikoni izvještaja i CSV po slici za zajednički test. |
| [izvori](../Drive_upload/izvori/) | Originalne fotografije i XML, kropovane fotografije i dorađeni XML te sačuvani fragmenti ranog pokušaja bez završnog checkpointa. |
| [training](../training/) | Prenosiva kopija notebooka, podešena za D i `patience=5`. |

Za ponavljanje preuzmi cijeli folder i otvori [notebook](../training/Pothole_detection_sarajevo_fine_tuning.ipynb) iz `training`. Konfiguracija traži `modeli/best_model_armin.pt` u paketu. Ćelija za provjeru dataseta generiše lokalni YAML na računaru na kojem se notebook pokreće. Novi treninzi idu u `runs`. Apsolutne putanje u arhiviranim logovima opisuju računar na kojem je obavljen izvorni eksperiment.
