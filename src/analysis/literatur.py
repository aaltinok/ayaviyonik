import numpy as np
import pandas as pd

from src.config import constants as C
from src.models import shielding
from src.scenarios import executor

SIUTMA = "Chang'E-4/LND: Zhang vd. (2020), Sci. Adv. 6, eaaz1334"
DIVINER = "Diviner: Williams vd. (2017), Icarus 283; Vasavada vd. (2012)"
SPE_1972 = "NCRP Rapor 98 (NASA ALSJ, Working on the Moon)"
KALKAN = "Pak ve Cucinotta (2024), arXiv 2405.00143 (Tablo VI aktarımı)"


def _durum(model, lo, hi, tol=0.0):
    return "Tutarlı" if lo - tol <= model <= hi + tol else "Sapma"


def tablo(veri: dict) -> pd.DataFrame:
    egri = veri["termal"]
    lh, t = egri["yerel_saat_h"].to_numpy(), egri["T_K"].to_numpy()
    f = lambda h: float(np.interp(h, lh, t))
    satirlar = []

    def ekle(buyukluk, model, yayin, kaynak, durum, not_=""):
        satirlar.append({"büyüklük": buyukluk, "model": model, "yayınlanmış": yayin, "kaynak": kaynak,
                         "durum": durum, "not": not_})

    sentetik = veri["sentetik"]["diviner"]
    etiket = "sentetik eğri" if sentetik else "Diviner verisi"
    ekle("Ekvator öğle yüzey sıcaklığı [K]", f"{f(12.0):.0f}", "385-397", DIVINER, _durum(f(12.0), 385, 397), etiket)
    dawn = float(np.min(t[(lh >= 4.0) & (lh <= 6.0)]))
    ekle("Şafak öncesi en düşük sıcaklık [K]", f"{dawn:.0f}", "~95", DIVINER, _durum(dawn, 92, 98), etiket)
    ekle("Gece yarısı sıcaklığı [K]", f"{f(0.0):.0f}", "~101", DIVINER, _durum(f(0.0), 98, 104), etiket)
    fark = f(18.0) - f(6.0)
    ekle("Alacakaranlık - şafak terminatörü farkı [K]", f"{fark:.0f}", "~30", DIVINER, _durum(fark, 20, 40), etiket)
    si = C.GCR_DOZ_HIZI_MSV_SA / C.KALITE_GCR * 1000
    ekle("Baz GCR soğurulan doz (silikon) [uGy/sa]", f"{si:.1f}", "13.2 ± 1", SIUTMA, "Girdiden türetildi",
         "model bu ölçümden beslenir; bağımsız doğrulama değildir")
    ekle("Ay yüzeyi doz hızı, Apollo dozimetreleri [uGy/sa]", f"{si:.1f}", "10-20 (1-2 mrad/sa)",
         "NASA ALSJ, Working on the Moon", _durum(si, 10, 20))
    ekle("CRaTER, <2 cm Al arkası yıllık doz [mGy/yıl]", f"{si * 8.766:.0f}", "~130", "Physics Today (2020), CRaTER", _durum(si * 8.766, 100, 160))
    r5 = executor.calistir("R5", veri)
    kum = float(r5.df["birikimli_doz_msv"].iloc[-1])
    ekle("Ağustos 1972 olayı, ay yüzeyi, kan yapıcı organ dozu [mSv]", f"{kum:.0f}", "~1300 (130 rem)", SPE_1972,
         "Girdiden türetildi", "R5 bu değere göre ölçeklendi; zamansal profil varsayımdır")
    ekle("Ağustos 1972 olayı, ay yüzeyi, cilt dozu [mSv]", "-", "~6000 (600 rem)", SPE_1972,
         "Bilgi", "R5 doz ölçeği BFO'ya göredir; cilt dozu daha yüksektir")
    for x, ref in ((5, 0.165), (10, 0.069), (20, 0.027)):
        m = shielding.doz_carpani(x, C.SPE_GAMMA)
        ekle(f"{x} g/cm2 kalkan arkası göreli doz", f"{m:.3f}", f"{ref:.3f} (BFO, regolit)", KALKAN,
             "Karşılaştırılamaz", f"CSDA silikon dozu {ref / max(m, 1e-9):.0f} kat daha düşük: farklı büyüklük, ikincil parçacıklar dahil değil")
    ekle("Su içinde 10 MeV proton menzili [g/cm2]", f"{float(shielding.menzil(10, 'su')):.4f}", "0.1230 (PSTAR, hatırdan)", "NIST PSTAR",
         "Teyit bekliyor")
    ekle("Su içinde 100 MeV proton menzili [g/cm2]", f"{float(shielding.menzil(100, 'su')):.3f}", "7.718 (PSTAR, hatırdan)", "NIST PSTAR",
         "Teyit bekliyor")
    return pd.DataFrame(satirlar)


def markdown(df: pd.DataFrame) -> str:
    s = ["# Literatür karşılaştırması (otomatik üretildi)", "",
         "Model çıktıları yayınlanmış ölçüm ve hesaplarla karşılaştırılır. Durum: Tutarlı, Sapma, Girdiden türetildi (bağımsız değil), "
         "Karşılaştırılamaz (farklı büyüklük), Teyit bekliyor (kaynak değeri sizin kontrol etmeniz gerekir).", "",
         "| Büyüklük | Model | Yayınlanmış | Kaynak | Durum | Not |", "|---|---|---|---|---|---|"]
    for r in df.itertuples(index=False):
        s.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | **{r[4]}** | {r[5]} |")
    s += ["", "Sapma satırları, sentetik Diviner eğrisinin yayınlanmış değerlerle birebir örtüşmediğini gösterir; gerçek veriyle değişecektir. "
          "CSDA kalkan hesabı bir alt sınırdır ve organ dozlarıyla doğrudan karşılaştırılamaz."]
    return "\n".join(s)
