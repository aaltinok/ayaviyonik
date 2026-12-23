# Analiz sonuçları (otomatik üretildi)

> `python run_analysis.py` çıktılarından üretilir; elle düzenlemeyin. **Girdi verisi sentetikse sonuçlar gerçek ölçüm değil, model varsayımlarının sonucudur.** Girdi belirsizlik dağılımlarının çoğu VARSAYIMDIR.

## 1. Hassasiyet (her parametre ±%20)

| Sonuç | Nominal | Birim | 1. parametre | 2. | 3. |
|---|---|---|---|---|---|
| C2: en düşük optik verim | 85 | % | Toz kayıp katsayısı β (-5.53) [KALİBRASYON] | — | — |
| R2: 24 sa birikimli doz | 201 | mSv | SPE doz büyüklüğü (+79.9) [VARSAYIM] | Baz GCR doz hızı (+0.543) | — |
| R2: toplam bit flip | 1.2e+03 | adet | SEE katsayısı K_SEE (+493) [VARSAYIM] | SPE doz büyüklüğü (+491) | Baz GCR doz hızı (+1) |
| R4: doz limiti alarmı zamanı | 276 | sa | Baz GCR doz hızı (-6.9) [ÖLÇÜM] | — | — |
| T2: 24 sa sonu iç sıcaklık | -1.95 | °C | Yalıtım direnci R (+13) [KALİBRASYON] | Isıl kapasite C (+8.38) | İç ısı üretimi Q_iç (+4.44) |
| T4: en düşük iç sıcaklık | -41.6 | °C | Yalıtım direnci R (+24.2) [KALİBRASYON] | Isıl kapasite C (+20.9) | İç ısı üretimi Q_iç (+3.19) |
| T5: en yüksek iç sıcaklık | 66.5 | °C | İç ısı üretimi Q_iç (+20.2) [VARSAYIM] | Isıl kapasite C (-16.8) | Ay yüzeyi görüş faktörü F (+6.27) |
| T6: gece sonu batarya SOC | 20.6 | % | Yalıtım direnci R (+27) [KALİBRASYON] | Ay yüzeyi görüş faktörü F (+3.14) | Isıl kapasite C (+1.87) |
| T7: ısıtıcı kilidi zamanı | 304 | sa | Ay yüzeyi görüş faktörü F (+9.98) [KALİBRASYON] | Isıl kapasite C (+2.33) | İç ısı üretimi Q_iç (-0.433) |

Parantez içi sayı, parametre −%20 → +%20 giderken sonuçtaki değişimdir (sonucun biriminde). Köşeli parantez parametrenin kaynak sınıfıdır.

## 2. Kalkan taraması (SPE, öğretici model)

| kalkan_gcm2 | doz_max | kum_doz | doz_30gun_max | tid_krad | bit_flip_toplam | t_R2_sa | kirmizi_sure_sa |
|---|---|---|---|---|---|---|---|
| 0 | 60.1 | 201 | 201 | 0.0134 | 1.2e+03 | 2.12 | 6.27 |
| 1 | 49.2 | 165 | 165 | 0.0109 | 1.02e+03 | 2.15 | 5.63 |
| 2 | 40.3 | 135 | 135 | 0.00896 | 826 | 2.17 | 5.02 |
| 5 | 22.1 | 74.9 | 74.9 | 0.00493 | 463 | 2.32 | 3.07 |
| 10 | 8.18 | 28.4 | 28.4 | 0.00183 | 195 | — | 0 |
| 20 | 1.16 | 5.02 | 5.02 | 0.000276 | 50 | — | 0 |

## 3. Monte Carlo A — rastgele tohum (bit flip)

| senaryo | n | ort | std | p2_5 | p97_5 | teorik_ort | teorik_std | z_ort |
|---|---|---|---|---|---|---|---|---|
| R1 | 200 | 22.5 | 4.66 | 13 | 31 | 22.6 | 4.75 | -0.212 |
| R2 | 200 | 1.22e+03 | 33.8 | 1.16e+03 | 1.29e+03 | 1.22e+03 | 35 | 0.463 |
| R3 | 200 | 202 | 12.8 | 180 | 228 | 202 | 14.2 | -0.442 |

`z_ort`: örnek ortalamasının Poisson beklentisinden sapması (standart hata biriminde). |z| < 3 beklenir.

## 4. Monte Carlo B — parametre belirsizliği (senaryo başına ≥ 150 koşu)

### Alarm görülme olasılıkları

| senaryo | alarm | olasilik_pct | t_p5_sa | t_medyan_sa | t_p95_sa |
|---|---|---|---|---|---|
| C2 | C2 | 100 | 4.6 | 4.6 | 4.6 |
| R2 | R2 | 100 | 2.1 | 2.1 | 2.3 |
| R2 | R4 | 25.3 | 3.8 | 7.1 | 12.8 |
| R2 | R4U | 78 | 3.2 | 5.2 | 11.4 |
| R2 | R3 | 69.3 | 2.2 | 2.5 | 3 |
| T2 | T4 | 0.7 | 29.9 | 29.9 | 29.9 |
| T4 | T4 | 100 | 9.2 | 10.9 | 12.9 |
| T5 | T5 | 97.3 | 35.9 | 40.2 | 45.7 |
| T6 | T4 | 2 | 341 | 343 | 352 |
| T6 | P1 | 92.7 | 274 | 311 | 350 |
| T6 | P2 | 8.7 | 323 | 346 | 352 |
| T7 | T4 | 78.7 | 284 | 320 | 350 |
| T7 | P1 | 100 | 210 | 240 | 277 |
| T7 | P2 | 96 | 265 | 302 | 342 |

### Çıktı dağılımları (p5 / medyan / p95)

| senaryo | metrik | n | ort | std | p5 | medyan | p95 |
|---|---|---|---|---|---|---|---|
| C2 | T_ic_min | 150 | 20 | 0 | 20 | 20 | 20 |
| C2 | T_ic_max | 150 | 26.8 | 0.99 | 25.3 | 26.9 | 28.3 |
| C2 | kum_doz | 150 | 1.36 | 0.24 | 0.94 | 1.36 | 1.74 |
| C2 | bit_flip_toplam | 150 | 23 | 6.52 | 13.4 | 23 | 34 |
| C2 | optik_min | 150 | 85.2 | 4.16 | 77.6 | 85.4 | 91.6 |
| R2 | T_ic_min | 150 | 1.93 | 2.56 | -2.43 | 1.95 | 5.67 |
| R2 | T_ic_max | 150 | 20 | 0 | 20 | 20 | 20 |
| R2 | kum_doz | 150 | 209 | 117 | 84.8 | 179 | 454 |
| R2 | bit_flip_toplam | 150 | 1.43e+03 | 1.39e+03 | 381 | 1.03e+03 | 4.5e+03 |
| R2 | optik_min | 150 | 97.8 | 0.66 | 96.6 | 97.9 | 98.8 |
| R2 | t_R4_sa | 38 | 7.41 | 2.68 | 3.82 | 7.11 | 12.8 |
| T2 | T_ic_min | 150 | -2.25 | 3.12 | -7.55 | -2.23 | 2.31 |
| T2 | T_ic_max | 150 | 20 | 0 | 20 | 20 | 20 |
| T2 | kum_doz | 150 | 1.71 | 0.3 | 1.18 | 1.7 | 2.18 |
| T2 | bit_flip_toplam | 150 | 28.9 | 7.7 | 17.4 | 28 | 42 |
| T2 | optik_min | 150 | 97.3 | 0.82 | 95.8 | 97.4 | 98.5 |
| T2 | t_T4_sa | 1 | 29.9 | — | 29.9 | 29.9 | 29.9 |
| T4 | T_ic_min | 150 | -42.3 | 5.99 | -52.6 | -42.3 | -33.5 |
| T4 | T_ic_max | 150 | 20 | 0 | 20 | 20 | 20 |
| T4 | kum_doz | 150 | 1.36 | 0.24 | 0.94 | 1.36 | 1.74 |
| T4 | bit_flip_toplam | 150 | 23 | 6.52 | 13.4 | 23 | 34 |
| T4 | optik_min | 150 | 97.8 | 0.66 | 96.6 | 97.9 | 98.8 |
| T4 | t_T4_sa | 150 | 11 | 1.23 | 9.16 | 10.9 | 12.9 |
| T5 | T_ic_min | 150 | 20 | 0 | 20 | 20 | 20 |
| T5 | T_ic_max | 150 | 66.6 | 3.37 | 61.2 | 66.8 | 71.9 |
| T5 | kum_doz | 150 | 2.73 | 0.48 | 1.89 | 2.72 | 3.48 |
| T5 | bit_flip_toplam | 150 | 45.2 | 10.9 | 30 | 44 | 65.5 |
| T5 | optik_min | 150 | 95.7 | 1.29 | 93.3 | 95.8 | 97.7 |
| T6 | T_ic_min | 150 | 4.3 | 3.4 | 1.68 | 4.99 | 4.99 |
| T6 | T_ic_max | 150 | 20 | 0 | 20 | 20 | 20 |
| T6 | kum_doz | 150 | 20.2 | 3.53 | 14 | 20.1 | 25.7 |
| T6 | bit_flip_toplam | 150 | 342 | 66.2 | 255 | 332 | 465 |
| T6 | optik_min | 150 | 100 | 0 | 100 | 100 | 100 |
| T6 | soc_son | 150 | 20.6 | 6.85 | 9.38 | 20.4 | 31.4 |
| T6 | t_P2_sa | 13 | 342 | 10.1 | 323 | 346 | 352 |
| T6 | t_T4_sa | 3 | 346 | 6.25 | 341 | 343 | 352 |
| T7 | T_ic_min | 150 | -25.4 | 17.8 | -56.2 | -25.1 | 4.69 |
| T7 | T_ic_max | 150 | 20 | 0 | 20 | 20 | 20 |
| T7 | kum_doz | 150 | 20.2 | 3.53 | 14 | 20.1 | 25.7 |
| T7 | bit_flip_toplam | 150 | 342 | 66.2 | 255 | 332 | 465 |
| T7 | optik_min | 150 | 100 | 0 | 100 | 100 | 100 |
| T7 | soc_son | 150 | 4.77 | 3.2 | 0.07 | 4.27 | 9.28 |
| T7 | t_P2_sa | 144 | 303 | 23.2 | 265 | 302 | 342 |
| T7 | t_T4_sa | 118 | 320 | 20.4 | 284 | 320 | 351 |

Olasılıklar, `src/analysis/monte_carlo.py → DAGILIMLAR` içindeki girdi dağılımlarına KOŞULLUDUR (yalnızca baz doz belirsizliği ölçüme dayanır).

## 5. Zaman adımı yakınsaması (referans Δt = 15 s)

| senaryo | dt_s | T_hata_maks_K | doz_hata_bagil_pct | mertebe_T | mertebe_doz |
|---|---|---|---|---|---|
| R2 | 30 | 1.101e-05 | 0.000169 | — | — |
| R2 | 60 | 3.303e-05 | 0.0005069 | 1.585 | 1.585 |
| R2 | 120 | 7.709e-05 | 0.001862 | 1.223 | 1.877 |
| R2 | 300 | 0.0002093 | 0.008717 | 1.09 | 1.685 |
| R2 | 600 | 0.0004297 | 0.02931 | 1.038 | 1.749 |
| T1 | 30 | 4.203e-06 | 0.01752 | — | — |
| T1 | 60 | 1.261e-05 | 0.05256 | 1.585 | 1.585 |
| T1 | 120 | 2.944e-05 | 0.1224 | 1.223 | 1.219 |
| T1 | 300 | 8.003e-05 | 0.333 | 1.091 | 1.092 |
| T1 | 600 | 0.0001646 | 0.6829 | 1.041 | 1.036 |
| T3 | 30 | 0.0008257 | 0.008683 | — | — |
| T3 | 60 | 0.002477 | 0.02605 | 1.585 | 1.585 |
| T3 | 120 | 0.005782 | 0.06074 | 1.223 | 1.221 |
| T3 | 300 | 0.0157 | 0.1649 | 1.09 | 1.09 |
| T3 | 600 | 0.03223 | 0.3386 | 1.038 | 1.038 |
| T4 | 30 | 2.815e-05 | 0.01752 | — | — |
| T4 | 60 | 8.446e-05 | 0.05256 | 1.585 | 1.585 |
| T4 | 120 | 0.0001971 | 0.1224 | 1.223 | 1.219 |
| T4 | 300 | 0.0005352 | 0.333 | 1.09 | 1.092 |
| T4 | 600 | 0.001099 | 0.6829 | 1.038 | 1.036 |
| T5 | 30 | 1.608e-05 | 0.008683 | — | — |
| T5 | 60 | 4.825e-05 | 0.02605 | 1.585 | 1.585 |
| T5 | 120 | 0.0001126 | 0.06074 | 1.223 | 1.221 |
| T5 | 300 | 0.0003059 | 0.1649 | 1.091 | 1.09 |
| T5 | 600 | 0.0006286 | 0.3386 | 1.039 | 1.038 |

## 6. FDIR performansı (sensör arızası tespiti)

### Rejim: aydinlik

| yontem | ariza_adi | tespit_olasiligi_pct | gecikme_medyan_dk | gecikme_p90_dk | yanlis_alarm_pct |
|---|---|---|---|---|---|
| cusum_14 | Sapma 0,5 K/sa | 100 | 83 | 99.1 | 0 |
| cusum_14 | Sapma 1 K/sa | 100 | 45 | 51 | 0 |
| cusum_14 | Sapma 2 K/sa | 100 | 26 | 29 | 0 |
| cusum_14 | Sıçrama +2 K | 100 | 2 | 2 | 0 |
| cusum_14 | Sıçrama +5 K | 100 | 0 | 0 | 0 |
| cusum_14 | Takılma (donmuş değer) | 100 | 202 | 267 | 0 |
| esik | Sapma 0,5 K/sa | 0 | — | — | 0 |
| esik | Sapma 1 K/sa | 0 | — | — | 0 |
| esik | Sapma 2 K/sa | 100 | 872 | 885 | 0 |
| esik | Sıçrama +2 K | 0 | — | — | 0 |
| esik | Sıçrama +5 K | 0 | — | — | 0 |
| esik | Takılma (donmuş değer) | 0 | — | — | 0 |

### Rejim: gecis

| yontem | ariza_adi | tespit_olasiligi_pct | gecikme_medyan_dk | gecikme_p90_dk | yanlis_alarm_pct |
|---|---|---|---|---|---|
| cusum_14 | Sapma 0,5 K/sa | 100 | 84.5 | 114 | 0 |
| cusum_14 | Sapma 1 K/sa | 100 | 45 | 57.1 | 0 |
| cusum_14 | Sapma 2 K/sa | 100 | 27 | 32 | 0 |
| cusum_14 | Sıçrama +2 K | 100 | 2 | 2 | 0 |
| cusum_14 | Sıçrama +5 K | 100 | 0 | 0 | 0 |
| cusum_14 | Takılma (donmuş değer) | 100 | 76.5 | 112 | 0 |
| esik | Sapma 0,5 K/sa | 0 | — | — | 0 |
| esik | Sapma 1 K/sa | 0 | — | — | 0 |
| esik | Sapma 2 K/sa | 0 | — | — | 0 |
| esik | Sıçrama +2 K | 0 | — | — | 0 |
| esik | Sıçrama +5 K | 0 | — | — | 0 |
| esik | Takılma (donmuş değer) | 0 | — | — | 0 |

## 7. Kesinti (dropout) tahmin hatası

| sure_dk | yontem | rmse_K | p95_mutlak_K | maks_mutlak_K |
|---|---|---|---|---|
| 5 | model | 0.8 | 1.61 | 3.43 |
| 5 | son_deger | 0.86 | 1.71 | 3.46 |
| 15 | model | 1.1 | 2.21 | 5.95 |
| 15 | son_deger | 1.31 | 2.63 | 7.09 |
| 30 | model | 1.54 | 3.24 | 6.92 |
| 30 | son_deger | 1.88 | 3.88 | 9.11 |
| 60 | model | 1.82 | 3.7 | 7.24 |
| 60 | son_deger | 2.82 | 5.82 | 14.4 |
| 120 | model | 2.23 | 4.46 | 10.2 |
| 120 | son_deger | 5.29 | 11.8 | 27.2 |
| 240 | model | 2.6 | 5.24 | 11 |
| 240 | son_deger | 8.86 | 21.4 | 47 |
