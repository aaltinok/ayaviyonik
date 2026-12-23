"""Parametre kaynak tablosu: her sayının SINIFI ve DAYANAĞI."""
from __future__ import annotations

import pandas as pd

from src.config import constants as C
from src.config import thresholds as TH

SINIFLAR = ["ÖLÇÜM", "LİTERATÜR", "KALİBRASYON", "VARSAYIM", "SENTETİK"]

LND = "Zhang vd. (2020), Sci. Adv. 6, eaaz1334 (Chang'E-4/LND)"
STD3001 = "NASA-STD-3001 (SPE olay başına etkin doz limiti 250 mSv)"

_SATIRLAR = [
    ("GCR_DOZ_HIZI_MSV_SA", "Baz GCR doz eşdeğeri hızı", "H_GCR", C.GCR_DOZ_HIZI_MSV_SA, "mSv/sa", "ÖLÇÜM",
     f"{LND}: 57.1 ± 10.6 µSv/sa (güneş minimumu, ay yüzeyi). Yerleşim ve güneş çevrimi değişimini kapsamaz.",
     "DOĞRULANDI", "±%18.6", "radiation, executor"),
    ("KALITE_GCR", "GCR ortalama kalite faktörü", "<Q>", C.KALITE_GCR, "—", "ÖLÇÜM",
     f"{LND}: <Q> = 4.3 ± 0.7 (silikonda soğurulan doz 13.2 µGy/sa ile tutarlı).", "DOĞRULANDI", "±%16", "TID dönüşümü"),
    ("KALITE_SPE", "SPE kalite faktörü", "Q_SPE", C.KALITE_SPE, "—", "VARSAYIM",
     "SPE protonları düşük LET'lidir (Q≈1–2); 1.5 muhafazakâr bir seçimdir (küçük Q → büyük TID).",
     "DOĞRULANMADI", "belirsiz", "TID dönüşümü"),
    ("SPE_ZIRVE_MSV_SA", "SPE zirve doz hızı", "H_SPE,max", C.SPE_ZIRVE_MSV_SA, "mSv/sa", "VARSAYIM",
     "Orta büyüklükte senaryo: olay toplamı ≈ 200 mSv. Tarihsel büyük olay (Ağustos 1972) ay yüzeyinde kan yapıcı organ için ~1300 mSv, cilt için ~6000 mSv (NCRP 98); bu ölçek R5 senaryosundadır.",
     "DOĞRULANMADI", "yüksek (log-normal σ≈0.5)", "R2, C3"),
    ("SPE_BASLANGIC_S", "SPE başlangıç zamanı", "t_SPE", C.SPE_BASLANGIC_S, "s", "VARSAYIM", "Senaryo seçimi.", "—", "—", "R2, C3"),
    ("SPE_SONUM_TAU_S", "SPE sönüm zaman sabiti", "τ_SPE", C.SPE_SONUM_TAU_S, "s", "VARSAYIM",
     "Ampirik hızlı-yükselen/yavaş-sönen profil biçimi; spektrum içermez.", "DOĞRULANMADI", "yüksek", "R2, C3"),
    ("SEE_LAMBDA0", "Bit flip arka plan oranı", "λ0", C.SEE_LAMBDA0, "1/dk", "VARSAYIM",
     "Fenomenolojik. Gerçek oran ∫σ(LET)·Φ(LET)dLET (CREME96/OMERE türü araç) ile hesaplanmalıdır.",
     "DOĞRULANMADI", "büyüklük mertebesi", "radiation"),
    ("SEE_K", "Bit flip doz katsayısı", "K_SEE", C.SEE_K, "(1/dk)/(mSv/sa)", "VARSAYIM",
     "Fenomenolojik doğrusal bağıntı; fiziksel temeli yok. Tesir kesiti bilinen bir cihaz için yeniden türetilmeli.",
     "DOĞRULANMADI", "yüksek (log-normal σ≈0.5)", "radiation"),
    ("KALKAN_X0_GCM2", "SPE kalkan azalma uzunluğu", "X0", C.KALKAN_X0_GCM2, "g/cm² Al", "VARSAYIM",
     "ÖĞRETİCİ: SPE dozu exp(−x/X0) ile azalır. Gerçek azalma spektruma bağlıdır; ölçülmüş/hesaplanmış eğriyle değiştirilmeli.",
     "DOĞRULANMADI", "yüksek", "kalkan taraması"),
    ("TID_TOLERANS_KRAD", "Elektronik TID toleransı (örnek)", "TID_tol", C.TID_TOLERANS_KRAD, "krad(Si)", "VARSAYIM",
     "Genel amaçlı ticari parça için muhafazakâr örnek değer. Gerçek parçanın veri sayfası/test raporu kullanılmalı.",
     "DOĞRULANMADI", "parçaya göre büyük", "alarm E1/E2"),
    ("BIRIKIMLI_DOZ_LIMIT_MSV", "Mürettebat doz limiti", "H_lim", TH.BIRIKIMLI_DOZ_LIMIT_MSV, "mSv", "LİTERATÜR",
     f"{STD3001}. Mürettebat içindir; elektronik hasarı için geçerli değildir (bkz. TID).", "DOĞRULANDI", "—", "alarm R4/R4U"),
    ("DOZ_HIZI_KIRMIZI", "Doz hızı kırmızı eşik", "H'_kırm", TH.DOZ_HIZI_KIRMIZI, "mSv/sa", "VARSAYIM",
     "250 mSv ÷ ~25 sa türetmesi (tasarım kararı).", "—", "—", "alarm R2"),
    ("DOZ_HIZI_SARI", "Doz hızı sarı eşik", "H'_sarı", TH.DOZ_HIZI_SARI, "mSv/sa", "VARSAYIM", "≈17 × baz GCR (tasarım kararı).", "—", "—", "alarm R2U"),
    ("ARAC_KUTLE", "Araç kütlesi", "m", C.ARAC_KUTLE, "kg", "VARSAYIM", "Plan değeri (tipik küçük iniş aracı).", "—", "±%10 varsayıldı", "thermal"),
    ("OZGUL_ISI", "Özgül ısı", "c_p", C.OZGUL_ISI, "J/(kg·K)", "LİTERATÜR",
     "Alüminyum alaşımları için tipik değer (~900). Tüm kütlenin tek sıcaklıkta olması VARSAYIMDIR.", "DOĞRULANMADI", "±%5 varsayıldı", "thermal"),
    ("IC_ISI_URETIMI", "İç ısı üretimi", "Q_iç", C.IC_ISI_URETIMI, "W", "VARSAYIM", "Sabit 50 W; görev profilindeki iş çevrimlerini içermez.", "—", "±%5 varsayıldı", "thermal"),
    ("R_YALITIM_NOMINAL", "Yalıtım ısıl direnci", "R", C.R_YALITIM_NOMINAL, "K/W", "KALİBRASYON",
     "Plandaki 0.9 değeri T1 hedefini sağlamadığı için 1.5'e ayarlandı. MLI yüzeyinden TÜRETİLMEDİ; "
     "kutu deneyiyle (R·C) ölçülmeli.", "DOĞRULANMADI", "±%10 varsayıldı", "thermal"),
    ("R_YALITIM_ARIZALI", "Hasarlı yalıtım direnci", "R_arıza", C.R_YALITIM_ARIZALI, "K/W", "VARSAYIM", "T4 senaryosu: nominalin 1/3'ü.", "—", "—", "T4"),
    ("GORUS_F", "Ay yüzeyi görüş faktörü", "F", C.GORUS_F, "—", "KALİBRASYON",
     "T_ort⁴ = F·T_yüzey⁴ + (1−F)·T_uzay⁴. Geometri analizinden türetilmedi.", "DOĞRULANMADI", "±%10 varsayıldı", "thermal"),
    ("T_OGLE_EKVATOR", "Ekvator öğle yüzey sıcaklığı", "T_öğle", C.T_OGLE_EKVATOR, "K", "SENTETİK",
     "Sentetik eğri kullanılıyor; gerçek Diviner verisi bağlanmalı. Yayınlanmış aralıkla tutarlı: ekvator öğle ~387-397 K (Williams vd. 2017), 385 K (Vasavada vd. 2012).", "DOĞRULANDI", "—", "thermal"),
    ("T_GECE_EKVATOR", "Ekvator gece yüzey sıcaklığı", "T_gece", C.T_GECE_EKVATOR, "K", "SENTETİK",
     "Sentetik eğri; gerçek veriyle değiştirilmeli. Yayınlanmış: şafak öncesi ~95 K, gece yarısı ~101 K (Vasavada vd. 2012); alacakaranlık terminatörü şafaktan ~30 K sıcak (Williams vd. 2017). "
     "Sentetik eğri gece yarısı 96 K ve gün batımında şafaktan ~55 K sıcak: yayınlanmış değerlerden bir miktar sapar.", "DOĞRULANDI", "—", "thermal"),
    ("TOZ_BETA", "Toz kayıp katsayısı", "β", C.TOZ_BETA, "cm²/parçacık", "KALİBRASYON",
     "η = 100·exp(−β∫Φdt); C2'de −%15 verim kaybına oturtuldu. Ölçüme dayanmaz.", "DOĞRULANMADI", "yüksek (log-normal σ≈0.3)", "dust"),
    ("TOZ_ZIRVE_AKI", "Toz akısı zirvesi", "Φ_zirve", C.TOZ_ZIRVE_AKI, "parçacık/cm²/s", "VARSAYIM",
     "LDEX ölçümlerine doğrudan dayanmaz; alarm eşiği (0.5) de dayanaksızdır.", "DOĞRULANMADI", "yüksek", "dust"),
    ("ISITICI_GUC_W", "Isıtıcı gücü", "P_ısıtıcı", C.ISITICI_GUC_W, "W", "VARSAYIM", "Senaryo (T6/T7).", "—", "—", "power"),
    ("BATARYA_T6_WH", "Batarya kapasitesi (T6)", "E_T6", C.BATARYA_T6_WH, "Wh", "VARSAYIM",
     "Kalibre yalıtım ölçeğinin sonucu; gerçek araç büyüklüğünü temsil etmez (gerçekte RHU/RTG kullanılır).", "—", "—", "power"),
    ("BATARYA_T7_WH", "Batarya kapasitesi (T7)", "E_T7", C.BATARYA_T7_WH, "Wh", "VARSAYIM", "Yetersiz bütçe senaryosu.", "—", "—", "power"),
    ("F_RAD_VARSAYILAN", "Isı kaybında ışınım payı", "f_rad", C.F_RAD_VARSAYILAN, "—", "VARSAYIM",
     "Fiziksel ısıl modelde referans kaybın ışınım kesri. H1 termos deneyiyle ölçülecek; ölçülene dek bilinmiyor.",
     "DOĞRULANMADI", "0-1 aralığında taranır", "coz_fizik"),
    ("SPE_GAMMA", "SPE proton tayf indisi", "gamma", C.SPE_GAMMA, "—", "VARSAYIM",
     "Güç yasası J(E) ~ E^-gamma; SPE'ler için tipik aralık 2-4. Belirli bir olaya dayanmaz.", "DOĞRULANMADI",
     "2-4 aralığında taranır", "shielding"),
    ("SPE_1972_BFO_MSV", "Ağustos 1972 olayı, kan yapıcı organ dozu (ay yüzeyi)", "H_1972", C.SPE_1972_BFO_MSV, "mSv", "LİTERATÜR",
     "NCRP Rapor 98 tahmini, NASA ALSJ 'Working on the Moon' sayfasında aktarılıyor: BFO 130 rem, cilt 600 rem (korumasız mürettebat). "
     "R5 senaryosu BFO ölçeğine göre ölçeklendi; zamansal profil varsayımdır.", "DOĞRULANDI", "büyük (tahmin)", "R5"),
    ("R5_SPE_CARPAN", "R5 SPE ölçek çarpanı", "k_R5", C.R5_SPE_CARPAN, "—", "KALİBRASYON",
     "R2 profilinin 24 saatlik SPE toplamı (~200 mSv) 1300 mSv'ye ölçeklenir.", "—", "—", "R5"),
    ("DT", "Zaman adımı", "Δt", C.DT, "s", "VARSAYIM", "Yakınsama analizi: dt ≤ 120 s için T hatası < 0.01 K; birikimli doz hatası 1. mertebe.", "DOĞRULANDI", "—", "tüm"),
]


def tablo() -> pd.DataFrame:
    df = pd.DataFrame(_SATIRLAR, columns=["anahtar", "ad", "sembol", "deger", "birim", "sinif", "kaynak",
                                          "durum", "belirsizlik", "kullanildigi"])
    assert set(df["sinif"]) <= set(SINIFLAR)
    return df


def sinif_sayilari() -> pd.Series:
    return tablo()["sinif"].value_counts().reindex(SINIFLAR, fill_value=0)


def markdown() -> str:
    df = tablo()
    sat = ["| Parametre | Sembol | Değer | Birim | Sınıf | Belirsizlik | Kaynak / not | Durum |", "|---|---|---|---|---|---|---|---|"]
    for r in df.itertuples():
        sat.append(f"| {r.ad} | {r.sembol} | {r.deger:g} | {r.birim} | **{r.sinif}** | {r.belirsizlik} | {r.kaynak} | {r.durum} |")
    return "\n".join(sat)


HASSASIYET_ESLEME = {"R": "R_YALITIM_NOMINAL", "C": "OZGUL_ISI", "Q": "IC_ISI_URETIMI", "F": "GORUS_F",
                     "baz_doz": "GCR_DOZ_HIZI_MSV_SA", "spe": "SPE_ZIRVE_MSV_SA", "see_k": "SEE_K",
                     "toz_beta": "TOZ_BETA"}


def sinif_of(carpan: str) -> str:
    """Analiz çarpanının (R, C, Q, ...) kaynak sınıfı."""
    df = tablo().set_index("anahtar")
    return str(df.loc[HASSASIYET_ESLEME[carpan], "sinif"])
