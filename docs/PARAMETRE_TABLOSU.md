# Parametre kaynak tablosu (otomatik üretildi)

Sınıflar: **ÖLÇÜM** (yayımlanmış ölçüm) · **LİTERATÜR** · **KALİBRASYON** (hedefe oturtuldu, bağımsız doğrulanmadı) · **VARSAYIM** · **SENTETİK** (gerçek veri yokken yedek).

| Parametre | Sembol | Değer | Birim | Sınıf | Belirsizlik | Kaynak / not | Durum |
|---|---|---|---|---|---|---|---|
| Baz GCR doz eşdeğeri hızı | H_GCR | 0.057 | mSv/sa | **ÖLÇÜM** | ±%18.6 | Zhang vd. (2020), Sci. Adv. 6, eaaz1334 (Chang'E-4/LND): 57.1 ± 10.6 µSv/sa (güneş minimumu, ay yüzeyi). Yerleşim ve güneş çevrimi değişimini kapsamaz. | DOĞRULANDI |
| GCR ortalama kalite faktörü | <Q> | 4.3 | — | **ÖLÇÜM** | ±%16 | Zhang vd. (2020), Sci. Adv. 6, eaaz1334 (Chang'E-4/LND): <Q> = 4.3 ± 0.7 (silikonda soğurulan doz 13.2 µGy/sa ile tutarlı). | DOĞRULANDI |
| SPE kalite faktörü | Q_SPE | 1.5 | — | **VARSAYIM** | belirsiz | SPE protonları düşük LET'lidir (Q≈1–2); 1.5 muhafazakâr bir seçimdir (küçük Q → büyük TID). | DOĞRULANMADI |
| SPE zirve doz hızı | H_SPE,max | 60 | mSv/sa | **VARSAYIM** | yüksek (log-normal σ≈0.5) | Orta büyüklükte senaryo: olay toplamı ≈ 200 mSv. Tarihsel büyük olay (Ağustos 1972) ay yüzeyinde kan yapıcı organ için ~1300 mSv, cilt için ~6000 mSv (NCRP 98); bu ölçek R5 senaryosundadır. | DOĞRULANMADI |
| SPE başlangıç zamanı | t_SPE | 7200 | s | **VARSAYIM** | — | Senaryo seçimi. | — |
| SPE sönüm zaman sabiti | τ_SPE | 10800 | s | **VARSAYIM** | yüksek | Ampirik hızlı-yükselen/yavaş-sönen profil biçimi; spektrum içermez. | DOĞRULANMADI |
| Bit flip arka plan oranı | λ0 | 0.01 | 1/dk | **VARSAYIM** | büyüklük mertebesi | Fenomenolojik. Gerçek oran ∫σ(LET)·Φ(LET)dLET (CREME96/OMERE türü araç) ile hesaplanmalıdır. | DOĞRULANMADI |
| Bit flip doz katsayısı | K_SEE | 0.1 | (1/dk)/(mSv/sa) | **VARSAYIM** | yüksek (log-normal σ≈0.5) | Fenomenolojik doğrusal bağıntı; fiziksel temeli yok. Tesir kesiti bilinen bir cihaz için yeniden türetilmeli. | DOĞRULANMADI |
| SPE kalkan azalma uzunluğu | X0 | 5 | g/cm² Al | **VARSAYIM** | yüksek | ÖĞRETİCİ: SPE dozu exp(−x/X0) ile azalır. Gerçek azalma spektruma bağlıdır; ölçülmüş/hesaplanmış eğriyle değiştirilmeli. | DOĞRULANMADI |
| Elektronik TID toleransı (örnek) | TID_tol | 10 | krad(Si) | **VARSAYIM** | parçaya göre büyük | Genel amaçlı ticari parça için muhafazakâr örnek değer. Gerçek parçanın veri sayfası/test raporu kullanılmalı. | DOĞRULANMADI |
| Mürettebat doz limiti | H_lim | 250 | mSv | **LİTERATÜR** | — | NASA-STD-3001 (SPE olay başına etkin doz limiti 250 mSv). Mürettebat içindir; elektronik hasarı için geçerli değildir (bkz. TID). | DOĞRULANDI |
| Doz hızı kırmızı eşik | H'_kırm | 10 | mSv/sa | **VARSAYIM** | — | 250 mSv ÷ ~25 sa türetmesi (tasarım kararı). | — |
| Doz hızı sarı eşik | H'_sarı | 1 | mSv/sa | **VARSAYIM** | — | ≈17 × baz GCR (tasarım kararı). | — |
| Araç kütlesi | m | 500 | kg | **VARSAYIM** | ±%10 varsayıldı | Plan değeri (tipik küçük iniş aracı). | — |
| Özgül ısı | c_p | 900 | J/(kg·K) | **LİTERATÜR** | ±%5 varsayıldı | Alüminyum alaşımları için tipik değer (~900). Tüm kütlenin tek sıcaklıkta olması VARSAYIMDIR. | DOĞRULANMADI |
| İç ısı üretimi | Q_iç | 50 | W | **VARSAYIM** | ±%5 varsayıldı | Sabit 50 W; görev profilindeki iş çevrimlerini içermez. | — |
| Yalıtım ısıl direnci | R | 1.5 | K/W | **KALİBRASYON** | ±%10 varsayıldı | Plandaki 0.9 değeri T1 hedefini sağlamadığı için 1.5'e ayarlandı. MLI yüzeyinden TÜRETİLMEDİ; kutu deneyiyle (R·C) ölçülmeli. | DOĞRULANMADI |
| Hasarlı yalıtım direnci | R_arıza | 0.5 | K/W | **VARSAYIM** | — | T4 senaryosu: nominalin 1/3'ü. | — |
| Ay yüzeyi görüş faktörü | F | 0.25 | — | **KALİBRASYON** | ±%10 varsayıldı | T_ort⁴ = F·T_yüzey⁴ + (1−F)·T_uzay⁴. Geometri analizinden türetilmedi. | DOĞRULANMADI |
| Ekvator öğle yüzey sıcaklığı | T_öğle | 390 | K | **SENTETİK** | — | Sentetik eğri kullanılıyor; gerçek Diviner verisi bağlanmalı. Yayınlanmış aralıkla tutarlı: ekvator öğle ~387-397 K (Williams vd. 2017), 385 K (Vasavada vd. 2012). | DOĞRULANDI |
| Ekvator gece yüzey sıcaklığı | T_gece | 95 | K | **SENTETİK** | — | Sentetik eğri; gerçek veriyle değiştirilmeli. Yayınlanmış: şafak öncesi ~95 K, gece yarısı ~101 K (Vasavada vd. 2012); alacakaranlık terminatörü şafaktan ~30 K sıcak (Williams vd. 2017). Sentetik eğri gece yarısı 96 K ve gün batımında şafaktan ~55 K sıcak: yayınlanmış değerlerden bir miktar sapar. | DOĞRULANDI |
| Toz kayıp katsayısı | β | 5.1e-06 | cm²/parçacık | **KALİBRASYON** | yüksek (log-normal σ≈0.3) | η = 100·exp(−β∫Φdt); C2'de −%15 verim kaybına oturtuldu. Ölçüme dayanmaz. | DOĞRULANMADI |
| Toz akısı zirvesi | Φ_zirve | 0.9 | parçacık/cm²/s | **VARSAYIM** | yüksek | LDEX ölçümlerine doğrudan dayanmaz; alarm eşiği (0.5) de dayanaksızdır. | DOĞRULANMADI |
| Isıtıcı gücü | P_ısıtıcı | 130 | W | **VARSAYIM** | — | Senaryo (T6/T7). | — |
| Batarya kapasitesi (T6) | E_T6 | 60000 | Wh | **VARSAYIM** | — | Kalibre yalıtım ölçeğinin sonucu; gerçek araç büyüklüğünü temsil etmez (gerçekte RHU/RTG kullanılır). | — |
| Batarya kapasitesi (T7) | E_T7 | 45000 | Wh | **VARSAYIM** | — | Yetersiz bütçe senaryosu. | — |
| Isı kaybında ışınım payı | f_rad | 0.5 | — | **VARSAYIM** | 0-1 aralığında taranır | Fiziksel ısıl modelde referans kaybın ışınım kesri. H1 termos deneyiyle ölçülecek; ölçülene dek bilinmiyor. | DOĞRULANMADI |
| SPE proton tayf indisi | gamma | 3 | — | **VARSAYIM** | 2-4 aralığında taranır | Güç yasası J(E) ~ E^-gamma; SPE'ler için tipik aralık 2-4. Belirli bir olaya dayanmaz. | DOĞRULANMADI |
| Ağustos 1972 olayı, kan yapıcı organ dozu (ay yüzeyi) | H_1972 | 1300 | mSv | **LİTERATÜR** | büyük (tahmin) | NCRP Rapor 98 tahmini, NASA ALSJ 'Working on the Moon' sayfasında aktarılıyor: BFO 130 rem, cilt 600 rem (korumasız mürettebat). R5 senaryosu BFO ölçeğine göre ölçeklendi; zamansal profil varsayımdır. | DOĞRULANDI |
| R5 SPE ölçek çarpanı | k_R5 | 6.5 | — | **KALİBRASYON** | — | R2 profilinin 24 saatlik SPE toplamı (~200 mSv) 1300 mSv'ye ölçeklenir. | — |
| Zaman adımı | Δt | 60 | s | **VARSAYIM** | — | Yakınsama analizi: dt ≤ 120 s için T hatası < 0.01 K; birikimli doz hatası 1. mertebe. | DOĞRULANDI |

Durum = DOĞRULANDI: kaynak bu çalışmada kontrol edildi; DOĞRULANMADI: kullanmadan önce kaynağı kontrol edin.
