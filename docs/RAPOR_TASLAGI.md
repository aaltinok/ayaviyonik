# Ay Görevi İçin Aviyonik Ekran Tabanlı Termal ve Radyasyon Hata Toleransı Simülasyonu
**TÜBİTAK 2204-A — Havacılık ve Uzay Bilimleri · Proje Raporu TASLAĞI**

> Taslaktır. Köşeli parantezli yerleri (`[...]`) ve kaynak atıflarını doldurun/doğrulayın.
> Sayısal sonuçlar **sentetik örnek veriyle** üretilmiştir; gerçek NASA verisini bağlayıp
> `python run_simulation.py` ile yeniden üretin ve tabloyu güncelleyin.

## 0. Başvuru çerçevesi (Fizik ana alan, Havacılık ve Uzay Bilimleri tematik alan)

* **Araştırma sorusu ve hipotezler:** `docs/HIPOTEZLER.md` (H1-H6). Raporda yalnızca deneyle sınanabilen hipotezleri (H1) ve model hipotezlerini
  (H2-H6) ayrı gösterin; model hipotezlerinin simülasyon varsayımlarına koşullu olduğunu açıkça yazın.
* **Başlık önerisi** (kurum veya marka içermez): "Vakumla Yalıtılmış Elektronik Bölmelerde Isı Kaybının İletim ve Işınım Bileşenleri ve Enerji Bütçesine Etkisi".
* **Fizik katkısı:** Işınım/iletim ayrışımı deneyi (termos), proton kalkan fiziği (Bethe-Bloch), model yapısının enerji bütçesine etkisi.
* Yarışma değerlendirmesinde yenilik ve alana katkı ölçütleri aranır (2023 formu; güncelini kontrol edin): iddiayı abartmayın, deney ve model sınırlarını yazın.

## 1. Özet
Bu çalışmada, Türkiye Uzay Ajansı'nın 2027 Ay görevi bağlamında, bir Ay iniş aracının iç sıcaklığı ile
radyasyona bağlı bellek hatalarını (bit flip) 16 senaryoda simüle eden ve sonuçları renk kodlu alarm
hiyerarşisine sahip bir **aviyonik ekranda** gösteren Python/Streamlit uygulaması geliştirilmiştir.
Termal ortam LRO Diviner, radyasyon ortamı LRO CRaTER ve NASA DONKI, asteroit geçişleri JPL CAD
verileriyle beslenmiştir. Toplu kapasitans modeli ve Poisson tabanlı hata modeliyle yapılan simülasyonlarda
yalıtım arızasının iç sıcaklığı 24 saatte yaklaşık −42 °C'ye düşürdüğü, güneş parçacık olayında doz hızının
10 mSv/sa kırmızı eşiğini aştığı ve bütünleşik senaryoda radyasyon alarmının öncelikli gösterildiği görülmüştür.

## 2. Amaç
Ay yüzeyinde sıcaklık yaklaşık 95 K ile 390 K arasında değişir ve atmosfer olmadığından radyasyon doğrudan
yüzeye ulaşır. Amaç, bu koşulların aviyonik sistem üzerindeki etkisini öngörüp **mürettebat/operatör için
anlaşılır bir ekranda** göstermek ve hata toleransı tasarımının (yalıtım, radyasyon sertleştirme, sensör
yedekliliği) önemini nicel olarak göstermektir.

## 3. Giriş
* **Termal ortam:** Gündüz ~390 K (117 °C), gece ~95 K (−178 °C) (Williams vd., 2017).
* **Radyasyon:** Galaktik kozmik ışınlar (sürekli, ≈ 0.06 mSv/sa mertebesi) ve güneş parçacık olayları (ani, şiddetli).
* **Aviyonik hata toleransı:** Tek olay etkileri (SEE) bellekte bit flip'e yol açar; EDAC, scrubbing ve TMR gibi yöntemlerle azaltılır.

## 4. Yöntem
**4.1 Veri:** Diviner (ekvator yerel saat–sıcaklık eğrisi), CRaTER (baz doz hızı, LET), DONKI (SEP olay kaydı),
JPL CAD (Ay'a yakın geçişler). Toz akısı, yalıtım hasarı ve sensör kesintisi sentetiktir.
**4.2 Termal model:** C·dT_iç/dt = Q_iç + (T_ort − T_iç)/R, T_ort⁴ = F·T_yüzey⁴ + (1−F)·T_uzay⁴;
C = 450 000 J/K, Q_iç = 50 W, F = 0.25, R = 1.5 K/W (arızalı 0.5). Adım dt = 60 s, parçalı-sabit girdiler için
analitik çözüm (koşulsuz kararlı).
**4.3 Radyasyon modeli:** Bit flip ~ Poisson(λ·Δt), λ = 0.01 + 0.10·D (1/dk, D mSv/sa).
**4.4 Alarm mantığı:** Eşikler (T_iç < 0 / < −10 / > 45 / > 60 °C; doz > 1 / > 10 mSv/sa; bit flip > 5/dk;
toz > 0.5 /cm²/s), histerezis ve öncelik sırası R2 > R4 > E2 > T4 > T5 > P2 > R3 > R2U > R4U > E1 > T6 > T2 > P1 > C2 > S1 > C1;
birikimli doz limitin %50 / %100'ünde (125 / 250 mSv, NASA-STD-3001) R4U / R4; batarya SOC < %30 → P1, ısıtıcı kilidi → P2.
**4.4b Isıtıcı ve batarya (T6, T7):** termostatik ısıtıcı 130 W (5 °C aç / 10 °C kapa); batarya yükü = Q_iç + ısıtıcı;
SOC ≤ %10'da ısıtıcı yük atma ile kilitlenir. Kapasiteler (60 / 45 kWh) senaryo varsayımıdır.
**4.5 Yazılım mimarisi:** Veri → ön işleme → senaryo yürütücü → alarm yöneticisi → Streamlit panelleri;
tüm senaryoları karşılaştıran modül; 38 otomatik test.
**4.6 Model kalibrasyonu:** Plandaki R = 0.9 K/W değeriyle, gündüz T_dış = 117 °C iken T_iç > 117 °C
elde edildiğinden, aracın yüzeyi kısmen gören radyatif etkin ortam sıcaklığı (F) tanımlanmış ve F ile R,
nominal durumda T_iç aralıklarını verecek şekilde **kalibre edilmiştir**. Bu bir doğrulama değil, kalibrasyondur.

## 4.4 Bilimsel titizlik katmanı: yöntemler

Sonuçların güvenilirliğini sınamak için altı bileşen eklenmiştir (hepsi `src/analysis/` altında, `python run_analysis.py` ile yeniden üretilir):

1. **Hassasiyet analizi:** 8 parametre nominalin ±%20'si; tornado diyagramı ve elastikiyet (Δy/y)/(Δx/x).
2. **Monte Carlo:** (A) aynı parametrelerle 200 rastgele tohum (Poisson gerçekleşmesi ve üreteç doğrulaması), (B) belirsiz
   parametrelerin dağılımlardan çekildiği 150 koşu/senaryo; alarm görülme olasılıkları.
3. **Yakınsama:** Δt = 15…600 s; referans Δt = 15 s.
4. **Parametre kaynak tablosu:** her sayı ÖLÇÜM / LİTERATÜR / KALİBRASYON / VARSAYIM / SENTETİK olarak sınıflandırıldı.
5. **FDIR:** Kalman gözlemcisi + CUSUM ile sensör arızası tespiti; yalnızca eşik kontrolüyle karşılaştırma; kesintide tahmin.
6. **Fiziksel doğrulama hattı:** yalıtımlı kutu deneyinden R·C uydurma ve çapraz doğrulama (deney verisi henüz yok).

Ayrıca elektronik için **toplam iyonlaştırıcı doz (TID, krad(Si))** mürettebat dozundan ayrı izlenir; mürettebat limiti **kayan 30 günlük**
pencerede değerlendirilir.

## 5. Bulgular
| Senaryo | Ad | Süre (sa) | T_iç min (°C) | T_iç son (°C) | T_iç maks (°C) | Maks doz hızı (mSv/sa) | Bit flip (adet) | Min optik verim (%) | En yüksek alarm | Tutarlılık |
|---|---|---|---|---|---|---|---|---|---|---|
| T1 | Aydınlık-Nominal | 24 | 20.0 | 26.9 | 26.9 | 0.06 | 25 | 97.8 | YEŞİL | Tutarlı |
| T2 | Karanlık-Nominal | 30 | -2.0 | -2.0 | 20.0 | 0.06 | 31 | 97.3 | SARI | Tutarlı |
| T3 | Aydınlık→Karanlık Geçiş | 48 | -2.8 | -2.8 | 20.0 | 0.06 | 57 | 95.7 | SARI | Tutarlı |
| T4 | Yalıtım Arızası | 24 | -41.6 | -41.6 | 20.0 | 0.06 | 25 | 97.8 | KIRMIZI | Tutarlı |
| T5 | Aşırı Isınma | 48 | 20.0 | 66.5 | 66.5 | 0.06 | 57 | 95.7 | KIRMIZI | Tutarlı |
| R1 | Nominal GCR | 24 | 2.2 | 2.2 | 20.0 | 0.06 | 25 | 97.8 | YEŞİL | Tutarlı |
| R2 | Güneş Patlaması (SPE) | 24 | 2.2 | 2.2 | 20.0 | 60.06 | 1205 | 97.8 | KIRMIZI | Tutarlı |
| R3 | Bit Flip (SEE) | 24 | 2.2 | 2.2 | 20.0 | 0.06 | 207 | 97.8 | SARI | Tutarlı |
| C1 | Asteroit Geçişi | 24 | 20.0 | 26.9 | 26.9 | 0.06 | 25 | 97.8 | MAVİ | Tutarlı |
| C2 | Toz Akısı Artışı | 24 | 20.0 | 26.9 | 26.9 | 0.06 | 25 | 85.0 | SARI | Tutarlı |
| C3 | Bütünleşik (T4+R2+C2) | 24 | -41.6 | -41.6 | 20.0 | 60.06 | 1205 | 85.0 | KIRMIZI | Tutarlı |
| S1 | Sensör Kesintisi | 24 | 2.2 | 2.2 | 20.0 | 0.06 | 25 | 97.8 | SARI | Tutarlı |
| T6 | Uzun Gece — Isıtıcı Enerji Bütçesi | 354 | 5.0 | 9.8 | 20.0 | 0.06 | 368 | 100.0 | SARI | Tutarlı |
| T7 | Uzun Gece — Yetersiz Batarya | 354 | -23.5 | -23.5 | 20.0 | 0.06 | 368 | 100.0 | KIRMIZI | Tutarlı |
| R4 | Sessiz Doz Birikimi (14 gün) | 336 | 6.5 | 13.3 | 36.5 | 0.91 | 2038 | 100.0 | KIRMIZI | Tutarlı |
| R5 | Büyük Güneş Patlaması (Ağustos 1972 ölçeği) | 24 | 2.2 | 2.2 | 20.0 | 390.06 | 7767 | 97.8 | KIRMIZI | Tutarlı |

* **Termal:** Aydınlık nominal durumda iç sıcaklık 20 → 26.9 °C; karanlıkta yavaş soğuma (30 sa sonunda ≈ −2 °C, sarı uyarı);
  yalıtım arızasında 24 sa sonunda ≈ −41.6 °C (kırmızı); iç ısı üretimi 150 W'a çıkınca 48 sa sonunda ≈ 66.5 °C (kırmızı).
* **Radyasyon:** Baz doz yaklaşık 0.06 mSv/sa ve 24 saatte ≈ 25 bit flip; SPE senaryosunda zirve 60 mSv/sa, 24 saatte ≈ 1205 bit flip.
* **Çevresel:** Toz olayında optik verim %85'e (−%15) düşer; asteroit geçişinde mavi bilgi alarmı ve gözlem modu önerisi üretilir.
* **Bütünleşik (C3):** Çoklu alarmda R2 banner'da gösterilir, T4 ve C2 "Diğer Uyarılar" listesindedir.
* **Alarm kararlılığı:** Ham Poisson gürültüsü alarmı titretiyordu; 5 dk kayan ortalama ve histerezisle giderildi.
`Tutarlılık` sütunu, senaryonun plandaki "beklenen sonuç" aralıklarının (bkz. `definitions.py → beklenen`)
sağlanıp sağlanmadığını gösterir. **T6, T7 ve R4 sonradan eklenmiştir; ilk 12 senaryonun sayısal sonuçları
eklemelerden önce ve sonra birebir aynıdır** (zaman serisi farkı 0; tek fark R2 ve C3'te biriken doz
125 mSv'yi geçince çıkan yeni `R4U` uyarısıdır).

**Yeni senaryoların anahtar sayıları** (sentetik veri, senaryo varsayımlarıyla):

| Senaryo | Ne gösterir | Anahtar sonuç |
|---|---|---|
| T6 | 354 sa (≈ 14.75 gün) Ay gecesi, 130 W termostatik ısıtıcı, 60 kWh batarya | İç sıcaklık 5–20 °C'de tutulur; ısıtıcı 30.0 kWh çeker; gece sonunda SOC %20.6. `P1` (SOC < %30) ≈ 318. saatte çıkar → bütçe sınırda ama yeterli |
| T7 | Aynı gece, 45 kWh batarya | `P1` ≈ 244. sa → `P2` ısıtıcı kilidi ≈ 304. sa → `T2` ≈ 317. sa → `T4` ≈ 332. sa; gece sonunda T_iç ≈ −23.5 °C |
| R4 | 14 gün boyunca +0.85 mSv/sa ek doz (hız toplamı 0.91 mSv/sa < 1 mSv/sa sarı eşik) | `R2`/`R2U` **hiç çıkmaz**; birikimli doz `R4U` ≈ 138. sa (125 mSv), `R4` ≈ 276. sa (250 mSv); 14 günde 304.7 mSv |

[Ekran görüntüleri: ana ekran (R2 banner), termal grafik (T4), olay günlüğü (S1), karşılaştırma sekmesi]

## 5b. Bilimsel titizlik bulguları (sentetik girdiyle; sayılar `docs/ANALIZ_SONUCLARI.md`'den)

* **Hassasiyet.** Isıl sonuçları en çok yalıtım direnci R (KALİBRASYON) belirler; örneğin R ±%20 değişince T6'da gece sonu batarya SOC'si
  27 puan değişir. T7'de ısıtıcı kilidi zamanını görüş faktörü F, T5'te iç ısı üretimi, radyasyon sonuçlarını SPE büyüklüğü ve K_SEE
  (ikisi de VARSAYIM) belirler. **Sonuçların büyük kısmı ölçüme değil kalibrasyon/varsayıma bağlıdır → önce R'nin deneyle ölçülmesi gerekir.**
* **Monte Carlo (tohum).** R2'de toplam bit flip 200 tohumda ortalama 1223 ± 34 (%95: 1157–1286);
  Poisson beklentisi 1222 (z = +0.46). Tek tohumlu sonuç tek başına rapor edilmemelidir.
* **Monte Carlo (belirsizlik).** R2'de mürettebat 250 mSv limitine ulaşma olasılığı %25, yarısına ulaşma %78
  (nominalde 201 mSv, limitin hemen altı). T6'da batarya düşük uyarısı olasılığı %93, ısıtıcı kilidi %9;
  T7'de soğuma alarmı %79. Olasılıklar girdi dağılımlarına (çoğu varsayım) koşulludur.
* **Yakınsama.** Δt = 60 s için en büyük sıcaklık hatası 0.00248 K, birikimli doz bağıl hatası %0.0526;
  doz hatası birinci mertebedir.
* **FDIR.** Model tabanlı CUSUM (h = 14) 150 koşuda sağlam sensörde yanlış alarm vermedi (%0, üst sınır ≈ %2) ve tüm arıza türlerini yakaladı;
  +5 K sıçramayı 0 dk medyan gecikmeyle. Yalnızca eşik kontrolü, arızaların çoğunu hiç yakalamadı (değer alarm sınırlarının içinde kalır).
  Durağan rejimde (aydınlık) takılma arızası daha geç tespit edilir (gözlemlenebilirlik sınırı).
* **Kesinti tahmini.** 240 dk kesintide RMSE: model 2.6 K, son değeri tutma 8.9 K (gün batımı geçişi).
* **Kalkan (öğretici).** 10 g/cm² Al eşdeğeri kalkan 24 sa dozunu 201 → 28 mSv'ye düşürür; kalkan modeli varsayımdır.
* **TID.** SPE senaryosunda elektronik TID ≈ 0.013 krad(Si), örnek tolerans 10 krad'ın %0.13'si: bu görev ölçeğinde elektronik için
  belirleyici risk TID değil, tek olay etkileridir (SEE).

## 6. Sonuç ve Tartışma
1. **Yalıtım verimliliği kritiktir:** Yalıtım direnci üçte birine düştüğünde iç sıcaklık eşiklerin çok altına iner.
2. **Radyasyon sertleştirme gerekir:** Güneş parçacık olayında bit flip oranı baz duruma göre ~90 kat artar (adet: 20 → 1810 / 24 sa).
3. **Sensör yedekliliği:** Kesinti sırasında "TAHMİNİ" etiketli son değer, operatörü yanıltmamak için açıkça işaretlenir.
4. **Sınırlamalar:** Basit toplu kapasitans modeli; kalibre parametreler; sentetik olay profilleri; tek düğümlü araç.
   FEM/çok düğümlü model ve gerçek uçuş verisiyle doğrulama gelecek çalışmadır.
5. **"Neden FEM kullanmadınız?"** → Lise düzeyine uygun, fiziksel temeli (enerji dengesi, Stefan–Boltzmann) açık ve test edilebilir bir model seçildi; amaç hassas tasarım değil, aviyonik alarm mantığı ve hata toleransının sergilenmesidir.

### Bilimsel durum ve açık kalanlar
* Termal ve radyasyon modelleri **bağımsız ölçüm/uçuş verisiyle doğrulanmadı**; "12/12 uyumlu" ifadesi bir *tutarlılık kontrolüdür* (parametrelerin bir kısmı
  plan beklentilerine kalibre edildi).
* Gerçek NASA/JPL verisiyle çalıştırma ve kutu deneyi **henüz yapılmadı** (hatlar hazır: `python download_data.py`, Deney Doğrulama sekmesi).
* Bit flip oranı fenomenolojiktir; gerçek hesap için cihazın LET'e bağlı tesir kesiti gerekir (CREME96/OMERE).
* FDIR gürültü/bozucu büyüklükleri varsayımdır; gerçek sensör verisiyle yeniden kalibre edilmelidir.

## 7. Kaynakça
Williams, J.-P. vd. (2017), Icarus 283, 300–325 · Spence, H. E. vd. (2010), Space Sci. Rev. 150, 243–284 ·
UNH PREDICCS (CRaTER) · NASA CCMC DONKI · NASA/JPL SBDB Close-Approach Data API ·
Zhang, S. vd. (2020), Science Advances 6, eaaz1334 · Bürger vd. (2023) [künyeyi doğrulayın].
