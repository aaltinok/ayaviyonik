"""Tek-parametreli (OAT) hassasiyet analizi — her parametre nominalin ±%20'si."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.analysis.ortak import calistir_metrik, kelvin_olcegi

PARAMETRELER = {
    "R": "Yalıtım direnci R",
    "C": "Isıl kapasite C",
    "Q": "İç ısı üretimi Q_iç",
    "F": "Ay yüzeyi görüş faktörü F",
    "baz_doz": "Baz GCR doz hızı",
    "spe": "SPE doz büyüklüğü",
    "see_k": "SEE katsayısı K_SEE",
    "toz_beta": "Toz kayıp katsayısı β",
}

ILGILI_METRIKLER = [
    ("T2", "T_ic_son", "T2: 24 sa sonu iç sıcaklık", "°C"),
    ("T4", "T_ic_min", "T4: en düşük iç sıcaklık", "°C"),
    ("T5", "T_ic_max", "T5: en yüksek iç sıcaklık", "°C"),
    ("T6", "soc_son", "T6: gece sonu batarya SOC", "%"),
    ("T7", "t_P2_sa", "T7: ısıtıcı kilidi zamanı", "sa"),
    ("R2", "kum_doz", "R2: 24 sa birikimli doz", "mSv"),
    ("R2", "bit_flip_toplam", "R2: toplam bit flip", "adet"),
    ("C2", "optik_min", "C2: en düşük optik verim", "%"),
    ("R4", "t_R4_sa", "R4: doz limiti alarmı zamanı", "sa"),
]


def tornado(veri: dict, delta: float = 0.20, ilerleme=None) -> pd.DataFrame:
    """Tüm (senaryo, metrik) çiftleri için ±delta hassasiyet tablosu."""
    senaryolar = sorted({s for s, *_ in ILGILI_METRIKLER})
    satirlar = []
    toplam = len(senaryolar) * (1 + 2 * len(PARAMETRELER))
    sayac = 0
    for sid in senaryolar:
        nom = calistir_metrik(sid, veri)
        sayac += 1
        for p in PARAMETRELER:
            dus = calistir_metrik(sid, veri, ayar={p: 1.0 - delta})
            yuk = calistir_metrik(sid, veri, ayar={p: 1.0 + delta})
            sayac += 2
            if ilerleme:
                ilerleme(sayac / toplam, f"{sid} / {p}")
            for s2, metrik, etiket, birim in ILGILI_METRIKLER:
                if s2 != sid:
                    continue
                yn, yd, yy = nom[metrik], dus[metrik], yuk[metrik]
                etki = yy - yd
                if np.isfinite(yn) and np.isfinite(etki) and kelvin_olcegi(metrik, yn) != 0:
                    elast = (etki / kelvin_olcegi(metrik, yn)) / (2 * delta)
                else:
                    elast = float("nan")
                satirlar.append({"senaryo": sid, "metrik": metrik, "etiket": etiket, "birim": birim,
                                 "parametre": p, "parametre_adi": PARAMETRELER[p],
                                 "y_dusuk": yd, "y_nom": yn, "y_yuksek": yy,
                                 "etki": etki, "elastikiyet": elast})
    df = pd.DataFrame(satirlar)
    df["sira"] = df.groupby("etiket")["etki"].transform(lambda x: x.abs().rank(ascending=False, method="min"))
    return df


def kalkan_taramasi(veri: dict, kalinliklar=(0, 1, 2, 5, 10, 20)) -> pd.DataFrame:
    """SPE (R2) için kalkan kalınlığı (g/cm² Al, ÖĞRETİCİ model) taraması."""
    satirlar = []
    for x in kalinliklar:
        m = calistir_metrik("R2", veri, ayar={"kalkan_gcm2": float(x)})
        satirlar.append({"kalkan_gcm2": x, "doz_max": m["doz_max"], "kum_doz": m["kum_doz"],
                         "doz_30gun_max": m["doz_30gun_max"], "tid_krad": m["tid_krad"],
                         "bit_flip_toplam": m["bit_flip_toplam"], "t_R2_sa": m["t_R2_sa"],
                         "kirmizi_sure_sa": m["kirmizi_sure_sa"]})
    return pd.DataFrame(satirlar)
