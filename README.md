# 🌕 Ay Görevi İçin Aviyonik Ekran Tabanlı Termal ve Radyasyon Hata Toleransı Simülasyonu

TÜBİTAK 2204-A · Havacılık ve Uzay Bilimleri · Python 3.10+ · Streamlit + Plotly

Ay yüzeyindeki bir uzay aracının **iç sıcaklığını**, **radyasyon dozunu / bellek hatalarını (bit flip)**,
**toz**, **asteroit** ve **sensör kesintisi** olaylarını 16 senaryoda simüle eder; sonuçları bir
**aviyonik ekranda** (renk kodlu alarm hiyerarşisi, olay günlüğü, önerilen eylem) gösterir.

---

## 1. Hızlı başlangıç

```bash
pip install -r requirements.txt

python run_simulation.py          # CLI: 16 senaryo + doğrulama + CSV çıktıları
python tests/test_models.py       # 38 test (veya: pytest -q)
python tests/test_analiz.py       # 30 test: ayar çarpanları, TID, yakınsama, Monte Carlo, FDIR, kutu deneyi, parametre tablosu
python run_analysis.py            # ağır analizler (≈5 dk): hassasiyet, Monte Carlo, yakınsama, FDIR -> data/processed/analiz/ + docs/*.md
python run_analysis.py --hizli    # küçük örneklemle hızlı deneme (≈1 dk)
python tests/stub_ui_tum_olaylar.py   # arayüz akışı: 11 olay + 16 senaryo karşılaştırma (mock)
streamlit run app.py              # aviyonik ekran (http://localhost:8501)
```

Proje, `data/raw/` altında **SENTETİK ÖRNEK veri** ile gelir; böylece hemen çalışır.
Arayüzün sol çubuğunda veri kaynağı rozeti (SENTETİK / GERÇEK) görünür.

## 2. Gerçek NASA/JPL verisini bağlama

```bash
python download_data.py                       # DONKI (SEP) + JPL CAD (Ay'a yakın asteroitler)
python download_data.py --diviner-url <URL>   # lat_deg, local_time_h, tbol_K sütunlu CSV
python download_data.py --crater-url  <URL>   # utc, dose_rate_msv_gun (veya _msv_sa, _usv_h)
```

* Her dosya, yerine yazılmadan önce **doğrulanır** (biçim + fiziksel aralık); geçersizse eski dosya korunur.
* Başarılı olunca o klasördeki `SENTETIK.flag` silinir ve rozet "GERÇEK" olur.
* Loader sütun adlarını otomatik eşleştirir (`local_time`/`lt`/`hour`, `tbol`/`temperature` …) ve
  doz birimini sütun adından anlar (mSv/gün, mSv/sa, µSv/sa).
* Diviner'ın ham PDS ürünleri karmaşıktır (plandaki risk tablosu); **Zenodo'daki işlenmiş seti** CSV'ye
  çevirip `--diviner-url` ile verin.
* ⚠ **Bu sürüm hazırlanırken internet erişimi yoktu**: indirme betiği ağ üzerinde denenemedi
  (yalnızca yerel dosya ile doğrulama yolu test edildi). İlk çalıştırmada URL/yanıt biçimi
  uyarıları çıkarsa mesajlar neyin düzeltileceğini söyler.

## 3. Dizin yapısı

```
app.py                      Streamlit giriş noktası (3 sekme: canlı ekran / karşılaştırma / notlar)
run_simulation.py           CLI toplu çalıştırma -> data/processed/simulation_results.csv
download_data.py            Gerçek veri indirme + doğrulama
src/config/                 constants.py (sabitler) · thresholds.py (alarm eşikleri)
src/data/                   loader · preprocessor · cache_manager · synthetic (örnek veri üretici)
src/models/                 thermal · radiation · dust · asteroid · sensor_fault · power (ısıtıcı+batarya)
src/scenarios/              definitions (T1-T7,R1-R4,C1-C3,S1) · executor · comparator
src/avionics/               alarm_manager (hiyerarşi + histerezis) · event_logger (kara kutu)
src/ui/                     layout · charts · styles · panels/{thermal,radiation,environment,status,power}_panel
src/analysis/               ortak · sensitivity · monte_carlo · convergence · fdir_analiz · kutu_deneyi · rapor
src/avionics/fdir.py        Kalman gözlemcisi + CUSUM (model tabanlı sensör arızası tespiti)
src/config/provenance.py    her parametrenin sınıfı (ölçüm/literatür/kalibrasyon/varsayım/sentetik) ve kaynağı
src/ui/sekmeler/            arayüz sekmeleri (görev kontrol, karşılaştırma, analizler, deney, parametreler, bilimsel durum)
deney/veri_kaydedici.ino    kutu deneyi için Arduino taslağı (DONANIMDA TEST EDİLMEDİ)
tests/                      test_models.py (38) · test_analiz.py (30) · test_animasyon.py (3) · stub_ui_test.py · stub_ui_tum_olaylar.py (mock)
docs/RAPOR_TASLAGI.md       TÜBİTAK 2204-A rapor taslağı (sonuçlarla doldurulmuş)
```

Plana eklenen dosyalar: `download_data.py`, `src/data/synthetic.py`, `src/models/power.py`, `src/ui/panels/power_panel.py`, `tests/`, `docs/`.

## 4. Model

**Termal (toplu kapasitans):**  `C·dT_iç/dt = Q_iç + (T_ort − T_iç)/R`,  `T_ort⁴ = F·T_yüzey⁴ + (1−F)·T_uzay⁴`

C = 500 kg × 900 J/kg·K = 450 000 J/K · Q_iç = 50 W · F = 0.25 · R = 1.5 K/W (arızalı 0.5).
Çözüm adımı (dt = 60 s) parçalı-sabit girdiler için **analitik üstel adımdır** → koşulsuz kararlı;
birim testle analitik çözüme karşı doğrulanmıştır.

**Radyasyon:** doz hızı = baz GCR (≈ 0.057 mSv/sa) + SPE profili. Bit flip ~ Poisson(λ·dt),
`λ [1/dk] = 0.01 + 0.10·doz_hızı[mSv/sa]`. Sabit rastgele tohum → tekrarlanabilir.
**Birikimli doz:** `D(t) = ∫ doz_hızı dt` simülasyon başlangıcından itibaren; NASA-STD-3001'in 250 mSv kısa süreli
limitine göre **%50 → R4U (sarı)**, **%100 → R4 (kırmızı)**. Doz *hızı* alarmları (R2U/R2) yavaş ama uzun süren
dozu göremez; R4 senaryosu bunu gösterir.
**Isıtıcı + batarya (T6/T7):** termostatik ısıtıcı (130 W, 5 °C'de açılır / 10 °C'de kapanır). Elektrik yükü =
Q_iç + ısıtıcı; SOC ≤ %10 olunca ısıtıcı yük atma ile **kilitlenir** (P2, kırmızı); SOC < %30 → P1 (sarı).
Isıtıcı verilmeyen senaryolarda termal sonuçlar eklemeden önceki sürümle birebir aynıdır.
**Toz:** sentetik trapezoit akı; optik verim `100·exp(−β·∫akı dt)`.
**Asteroit:** JPL CAD'den en yakın geçiş; `d(t)=√(d_min²+(v·(t−t_TCA))²)`; < 1 milyon km → gözlem modu.
**Sensör:** kesinti boyunca son geçerli değer tutulur, `KESİNTİ` (ilk 60 s) → `TAHMİNİ`.

## 4b. Bilimsel titizlik katmanı

Hakem eleştirisine yanıt olarak eklendi (ayrıntı: `docs/ANALIZ_SONUCLARI.md`, `docs/PARAMETRE_TABLOSU.md`, `docs/DENEY_PROTOKOLU.md`):

| Eleştiri | Çözüm | Nerede |
|---|---|---|
| "Doğrulama" aslında tutarlılık kontrolü | Sütun **Tutarlılık** olarak yeniden adlandırıldı; arayüz ve rapor farkı açıkça belirtir | `comparator.py`, arayüz |
| Hassasiyet/belirsizlik yok | ±%20 tornado; tohum ve parametre Monte Carlo; alarm olasılıkları; Δt yakınsaması | `src/analysis/` |
| Parametre dayanakları belirsiz | Her sayı sınıflandırıldı (27 parametre; yalnız 4'ü ölçüm/literatür); baz doz LND ölçümüne (57.1 ± 10.6 µSv/sa) bağlandı | `provenance.py` |
| Mürettebat limiti ≠ elektronik hasarı | Elektronik için TID (krad(Si)) ayrı izlenir (E1/E2); mürettebat dozu kayan 30 gün | `radiation.py`, `alarm_manager.py` |
| Hata toleransı ölçülmüyor | Kalman + CUSUM; tespit gecikmesi, yanlış alarm, kaçırma; kesinti tahmini | `fdir.py`, `fdir_analiz.py` |
| R kalibre, deneyle ölçülmedi | Kutu deneyi uydurma + çapraz doğrulama hattı, protokol, Arduino taslağı (veri henüz yok) | `kutu_deneyi.py`, `docs/` |
| Kalkan etkisi yok | SPE için öğretici kalkan modeli (varsayım) ve tarama | `radiation.py` |

**Arayüz sekmeleri:** Görev Kontrol · Hipotezler · Animasyonlar · Karşılaştırma · Hassasiyet · Monte Carlo · Yakınsama · FDIR · Deney Doğrulama · Parametreler · Bilimsel Durum · Rapor Şekilleri.
Kenar çubuğundaki **"Model parametreleri — ne olursa?"** kaydırıcıları (R, C, Q, baz doz, SPE, kalkan, K_SEE) simülasyonu anında günceller.

## 4c. Fizik odaklı katman (Fizik ana alan, Havacılık ve Uzay Bilimleri tematik alan)

Araştırma sorusu ve altı hipotez: `docs/HIPOTEZLER.md` (arayüzde Hipotezler sekmesi; her hipotez H0/H1, ölçülebilir tahmin, çürütme ölçütü ve
mevcut kanıt içerir).

| Bileşen | Ne yapıyor | Sınırı |
|---|---|---|
| `models/shielding.py` | Bethe-Bloch durdurma gücü, CSDA proton menzili, kalkan arkası doz çarpanı | Nükleer etkileşim, ikincil parçacık ve saçılma yok; sonuç alt sınırdır. Su menzili NIST PSTAR değerleriyle %1,5 içinde (değerleri teyit edin) |
| `thermal.coz_fizik` | Kayıp = iletim + ışınım (T^4); f_rad = 0 doğrusal modelle birebir aynı | f_rad deneyle ölçülmeden varsayımdır |
| `analysis/kutu_deneyi.py` | Termos soğuma eğrisi: iletim vs iletim + ışınım, AIC ile model seçimi; deney tasarımı güç analizi | Gerçek deney verisi henüz yok |
| `ui/animasyon.py` | Ay günü, proton yağmuru ve kalkan, görev oynatıcı (Plotly kareleri) | Gerçek tarayıcıda görsel olarak denenmedi |

## 4d. Yayınlanmış değerlerle sınama ve rapor şekilleri

Gerçek veri setleri bu ortamdan indirilemedi; bunun yerine yayınlanmış ölçüm ve hesaplar kaynaklarıyla toplanıp modelle karşılaştırıldı
(`docs/LITERATUR_KARSILASTIRMASI.md`, arayüzde Bilimsel Durum sekmesi):

* Ekvator öğle sıcaklığı (385-397 K) ve şafak öncesi (~95 K) tutarlı; gece yarısı ve alacakaranlık-şafak farkı sentetik eğride yayınlanmış
  değerden sapıyor (eğride 18. saatte görünür bir kırılma ve 6. saatte ani yükseliş var). Gerçek Diviner verisi bunları düzeltecek.
* Baz GCR dozu LND ölçümüne (13,2 uGy/sa silikon; 57,1 uSv/sa doz eşdeğeri) dayanır; Apollo dozimetreleri (10-20 uGy/sa) ve CRaTER
  (~130 mGy/yıl) ile tutarlı.
* **R5 senaryosu:** Ağustos 1972 olayının ay yüzeyindeki kan yapıcı organ dozu (~1300 mSv, NCRP 98) ölçeğinde büyük güneş patlaması.
  Beklenen alarmlar R2 ve R4 çıkar. Zamansal profil varsayımdır (gerçek olay günlere yayılır).
* **Kalkan uyarısı:** Tam taşınım hesabında BFO dozu 5 g/cm2 regolit arkasında 0,165'e iner; CSDA silikon hesabımız çok daha düşük (0,011).
  İki büyüklük farklıdır, ama CSDA sonuçları mutlak doz tahmini olarak değil, alt sınır olarak okunmalıdır.

`python run_analysis.py` ayrıca `docs/sekiller/` altına 11 yüksek çözünürlüklü rapor şekli üretir (matplotlib gerekir); köşedeki damga girdinin
sentetik olduğunu belirtir.

## 5. Alarm hiyerarşisi

`R2 > R4 > E2 > T4 > T5 > P2 > R3 > R2U > R4U > E1 > T6 > T2 > P1 > C2 > S1 > C1` — planın sırası (R2 > T4 > T5 > C2 > S1 > C1)
korunmuş; planı tamamlayan ek alarmlar (R3 bellek hatası, R2U doz hızı uyarısı, **R4/R4U birikimli doz**,
**P1/P2 enerji**, T6/T2 sıcaklık uyarıları) araya eklenmiştir.
En yüksek öncelikli alarm banner'da, diğerleri "Diğer Uyarılar" listesinde görünür. R2 yanıp söner.
**Histerezis** (eşiğin biraz içine dönmeden alarm sönmez) ve bit flip için **5 dk kayan ortalama** uygulanır;
aksi halde Poisson gürültüsü alarmı saniyeler içinde açıp kapatıyordu.

## 6. Sonuçlar (varsayılan, sentetik örnek veriyle)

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

## 7. ⚠ Plan Revizyon Notları (neyi neden değiştirdik — jüriye açıkça söyleyin)

| # | Plandaki ifade | Sorun | Yapılan |
|---|---|---|---|
| 1 | R_yalıtım = 0.9 K/W, `Q_net = Q_iç + (T_dış−T_iç)/R` | Bu denklemle denge `T_iç = T_dış + Q·R`; gündüz T_dış = 390 K (117 °C) iken T_iç **> 117 °C** çıkar, T1 hedefi (20–30 °C) fiziksel olarak sağlanamaz. | Aracın yüzeyi yalnızca kısmen "gördüğü" **radyatif etkin ortam sıcaklığı** (F = 0.25) kullanıldı; R **1.5 K/W**, arızalı R **0.5 K/W** (nominalin 1/3'ü, plandaki 0.9→0.3 oranı korundu). |
| 2 | T2: "T_iç 0–10 °C" ve alarm "Sarı" (eşik < 0 °C) | İki ifade aynı anda sağlanamaz (0–10 °C'de sarı alarm yok). | T2 süresi 30 sa; beklenen aralık −5…10 °C; sarı alarm 0 °C'nin altında devreye girer. |
| 3 | Süre belirtilmemiş | Isıl zaman sabiti ≈ 7.8 gün (R·C = 675 000 s); kısa sürede sonuçlar anlamsız kalır. | T2 = 30 sa, T3 = 48 sa, T5 = 48 sa, diğerleri 24 sa. |
| 4 | Doz eşiği "mSv/sa", CRaTER verisi "mSv/gün" | Birim uyumsuzluğu. | İçeride **mSv/sa**; loader birimi dönüştürür. |
| 5 | Yalnızca kırmızı doz eşiği, T5 için sıcaklık eşiği yok | T5 "T_iç > 60 °C kırmızı" beklentisinin eşiği tanımsız. | Ek eşikler: T_iç > 45 °C sarı / > 60 °C kırmızı; doz > 10 mSv/sa sarı (işaretli "(ek)" → `thresholds.py`). |
| 6 | DONKI: `ccmc.gsfc.nasa.gov/DONKI-API/` | Güncel erişim `api.nasa.gov/DONKI/SEP`. DONKI **doz zaman serisi vermez**, yalnızca olay meta verisi. | Olay kimliği DONKI'den, **doz profili senaryo ölçeklemesiyle** üretilir (zirve 60 mSv/sa, olay toplamı ≈ 200 mSv — NASA-STD-3001 SPE limiti (250 mSv) mertebesinde bir senaryo varsayımıdır; tahmin değildir). |
| 7 | Bit flip: "eşik aşılınca Poisson" | Süreksiz geçiş gerçekçi değil. | λ doz hızıyla sürekli artar; R3 için ayrıca SEE patlaması enjekte edilir. |
| 8 | Veri indirme adımları | Bu sürümün geliştirildiği ortamda internet yoktu. | Gerçek formatlı **sentetik örnek** dosyalar + `download_data.py`; her klasörde `SENTETIK.flag`. |
| 9 | Doz alarmı: kırmızı 100 mSv/sa | Eşik, ay yüzeyi baz hızının (≈ 0.057 mSv/sa) ~1700 katı ve çok geç: NASA-STD-3001 SPE olay limiti 250 mSv etkin doz olduğundan, 100 mSv/sa'da limit ~2.5 saatte dolar ve alarm ancak limit tükenirken çalışır. Plandaki değerin dayanağı da belirtilmemişti. | Kırmızı **10 mSv/sa** (250 mSv ÷ ~25 sa), sarı **1 mSv/sa** (~17 × baz GCR). SPE zirvesi 60 mSv/sa (olay toplamı ≈ 200 mSv), SEE katsayısı 0.05→0.10. Zirve değeri bir **senaryo varsayımıdır**, kaynaklı tahmin değildir. |
| 10 | T6, T7, R4 senaryoları ve birikimli doz / enerji alarmları (R4, R4U, P1, P2) | Plan 12 senaryo öngörüyordu; doz *hızı* alarmı yavaş birikimi, tek sıcaklık alarmı ise enerji bütçesini göremiyordu. | 3 senaryo ve 4 alarm **eklendi**, mevcut hiçbir senaryo/alarm değiştirilmedi (regresyon testi ve sıfır zaman serisi farkıyla doğrulandı). R4'te radyasyon izolasyonu için yalıtım R = 1.0 K/W ve optik sensörler kapakta; T6/T7'de optik kapakta (14 günlük taban toz birikimi alakasız C2 alarmı üretiyordu). Batarya kapasiteleri (60/45 kWh) **senaryo varsayımıdır**: kalibre yalıtım ölçeğinin sonucudur, gerçek araç büyüklüğü değildir. |

## 8. Dürüst sınırlamalar

* **Model kalibre edilmiştir.** F ve R değerleri, plandaki beklenen aralıkları sağlayacak şekilde seçildi; bu bir
  *doğrulama* değil *kalibrasyon*dur. Raporda "lumped-capacitance, öğrenci düzeyi, kalibre" diye belirtin.
* Varsayılan sonuçlar **sentetik** Diviner/CRaTER/DONKI/CAD örneklerine dayanır; gerçek veriyi bağlayıp
  `run_simulation.py`'ı yeniden çalıştırmadan rapora "NASA verisiyle" yazmayın.
* Toz (C2), yalıtım hasarı (T4) ve sensör kesintisi (S1) her durumda sentetiktir (plan da böyle öngörüyordu).
* T6/T7: batarya kapasitesi ve ısıtıcı gücü **senaryo varsayımıdır**; mutlak kWh değerleri gerçek bir iniş aracını temsil etmez
  (gerçek araçlar RHU/RTG ve çok daha iyi yalıtım kullanır). Öğretici olan *oran* ve *alarm sırasıdır* (P1 → P2 → T4). Enerji
  %0'a inerse gerçekte sistem kapanır; bu modellenmemiştir (enerji 0'da sabitlenir, T7'de SOC bu değere inmez).
* R4'teki +0.85 mSv/sa ek doz hız eşiğinin altında kalacak şekilde seçilmiş bir **gösterim senaryosudur**, gerçek bir ortam tahmini değildir.
* SPE profili ve baz doz değeri (≈ 57 µSv/sa, Chang'E-4 LND ölçümü mertebesi — kaynağı doğrulayıp raporda
  atıf verin) senaryo varsayımıdır; uçuş doz tahmini olarak sunulamaz.
* Arayüz (`app.py`) bu ortamda gerçek Streamlit ile çalıştırılamadı; kontrol akışı sahte (mock) modüllerle
  test edildi. İlk `streamlit run app.py` denemesinde Streamlit sürümüne bağlı küçük API uyarıları çıkabilir.
* "Neden FEM yok?" sorusu için: toplu kapasitans modeli lise düzeyine uygun, fiziksel dayanağı (enerji dengesi,
  Stefan–Boltzmann) açık ve test edilebilir; FEM gelecek çalışma olarak raporlanabilir.

## 9. Kaynakça

Williams, J.-P. vd. (2017). *The global surface temperatures of the Moon as measured by the Diviner Lunar
Radiometer Experiment.* Icarus 283, 300–325 · Spence, H. E. vd. (2010). CRaTER. Space Sci. Rev. 150, 243–284 ·
UNH PREDICCS (CRaTER) · NASA CCMC DONKI · NASA/JPL SBDB Close-Approach Data API · Zhang, S. vd. (2020).
Chang'E-4 LND, Science Advances 6, eaaz1334 · Bürger vd. (2023), Zenodo veri seti (planınızdaki atıf; künyeyi doğrulayın).
*(Atıf ayrıntılarını yayımlamadan önce kaynaktan kontrol edin.)*
