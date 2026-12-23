"""Analiz modülleri için ortak yardımcılar: senaryo çıktısından skaler metrikler."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import constants as C
from src.scenarios import executor

K0 = 273.15
ALARM_KODLARI = ["R2", "R4", "R4U", "E1", "E2", "T4", "T5", "P1", "P2", "R3", "C2"]


def ilk_zaman_sa(df: pd.DataFrame, kod: str) -> float:
    """Alarm kodunun ilk görüldüğü simülasyon saati (hiç yoksa NaN)."""
    m = df["aktif_alarmlar"].str.contains(rf"(?:^|;){kod}(?:;|$)", regex=True)
    return float(df.loc[m, "zaman_saat"].iloc[0]) if m.any() else float("nan")


def metrikler(sonuc) -> dict:
    """Bir simülasyon sonucundan analizlerde kullanılan skaler metrikler."""
    df = sonuc.df
    dt_sa = sonuc.meta["dt_s"] / 3600.0
    m = {
        "T_ic_min": float(df["T_ic_C"].min()), "T_ic_max": float(df["T_ic_C"].max()),
        "T_ic_son": float(df["T_ic_C"].iloc[-1]),
        "doz_max": float(df["doz_hizi_msv_sa"].max()),
        "kum_doz": float(df["birikimli_doz_msv"].iloc[-1]),
        "doz_30gun_max": float(df["doz_30gun_msv"].max()),
        "tid_krad": float(df["tid_krad"].iloc[-1]),
        "bit_flip_toplam": float(df["bit_flip"].sum()),
        "optik_min": float(df["optik_verim"].min()),
        "soc_son": float(df["soc_pct"].iloc[-1]) if df["soc_pct"].notna().any() else float("nan"),
        "isitici_kwh": sonuc.meta["isitici_enerji_wh"] / 1000.0,
        "kirmizi_sure_sa": float((df["alarm_seviye"] == "KIRMIZI").sum() * dt_sa),
    }
    for k in ALARM_KODLARI:
        m[f"t_{k}_sa"] = ilk_zaman_sa(df, k)
    return m


def calistir_metrik(sid: str, veri: dict, **kw) -> dict:
    return metrikler(executor.calistir(sid, veri, **kw))


def kelvin_olcegi(metrik: str, y: float) -> float:
    """Elastikiyet için doğal ölçek: °C metrikleri K'e çevrilir."""
    return y + K0 if metrik.startswith("T_ic") else y
