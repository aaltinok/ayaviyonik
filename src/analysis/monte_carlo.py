"""Monte Carlo analizleri."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.analysis.ortak import ALARM_KODLARI, metrikler
from src.config import constants as C
from src.models import radiation
from src.scenarios import executor

DAGILIMLAR = {
    "R":        ("lognormal", 0.10),
    "C":        ("normal", 0.05),
    "Q":        ("normal", 0.05),
    "F":        ("normal", 0.10),
    "baz_doz":  ("normal", 10.6 / 57.1),
    "spe":      ("lognormal", 0.50),
    "see_k":    ("lognormal", 0.50),
    "toz_beta": ("lognormal", 0.30),
}
MC_SENARYOLARI = ["T2", "T4", "T5", "R2", "C2", "T6", "T7"]


def cek(rng: np.random.Generator) -> dict:
    ayar = {}
    for p, (tip, sg) in DAGILIMLAR.items():
        x = rng.lognormal(0.0, sg) if tip == "lognormal" else rng.normal(1.0, sg)
        ayar[p] = float(np.clip(x, 0.2, 5.0))
    return ayar


def beklenen_bit_flip(sonuc) -> float:
    """Poisson beklenen toplam: Σ λ_k · dt/60 (aynı doz ve patlama ile)."""
    df, s = sonuc.df, sonuc.senaryo
    patlama = ({"baslangic_s": C.SEE_PATLAMA_BASLANGIC_S, "sure_s": C.SEE_PATLAMA_SURE_S,
                "lambda_dk": C.SEE_PATLAMA_LAMBDA} if s["bit_flip_patlamasi"] else None)
    lam = radiation.bit_flip_lambda(df["doz_hizi_msv_sa"].to_numpy(), df["zaman_s"].to_numpy(), patlama,
                                    C.SEE_K * sonuc.meta["ayar"]["see_k"])
    return float(lam.sum() * sonuc.meta["dt_s"] / 60.0)


def tohum_mc(veri: dict, sid: str, n: int = 200, tohum0: int = 1000) -> dict:
    ornek = []
    beklenen = None
    for i in range(n):
        r = executor.calistir(sid, veri, tohum=tohum0 + i)
        ornek.append(float(r.df["bit_flip"].sum()))
        beklenen = beklenen_bit_flip(r) if beklenen is None else beklenen
    x = np.asarray(ornek)
    se = x.std(ddof=1) / np.sqrt(n)
    return {"senaryo": sid, "n": n, "ornek": x, "ort": float(x.mean()), "std": float(x.std(ddof=1)),
            "p2_5": float(np.percentile(x, 2.5)), "p97_5": float(np.percentile(x, 97.5)),
            "teorik_ort": beklenen, "teorik_std": float(np.sqrt(beklenen)),
            "z_ort": float((x.mean() - beklenen) / se) if se > 0 else 0.0}


def tohum_mc_ozet(sonuclar: list[dict]) -> pd.DataFrame:
    return pd.DataFrame([{k: v for k, v in d.items() if k != "ornek"} for d in sonuclar])


def parametre_mc(veri: dict, sid: str, n: int = 150, tohum: int = 7, ilerleme=None) -> pd.DataFrame:
    rng = np.random.default_rng(tohum)
    satirlar = []
    for i in range(n):
        ayar = cek(rng)
        m = metrikler(executor.calistir(sid, veri, tohum=tohum * 10_000 + i, ayar=ayar))
        satirlar.append({"senaryo": sid, "kosu": i, **{f"x_{k}": v for k, v in ayar.items()}, **m})
        if ilerleme and (i + 1) % 10 == 0:
            ilerleme((i + 1) / n, f"{sid}: {i + 1}/{n}")
    return pd.DataFrame(satirlar)


def alarm_olasiliklari(df: pd.DataFrame) -> pd.DataFrame:
    """Her senaryo için alarm kodu görülme olasılığı (%) ve ilk görülme zamanı çeyrekleri."""
    satirlar = []
    for sid, g in df.groupby("senaryo"):
        for k in ALARM_KODLARI:
            t = g[f"t_{k}_sa"]
            olasilik = float(t.notna().mean() * 100)
            if olasilik == 0:
                continue
            satirlar.append({"senaryo": sid, "alarm": k, "olasilik_pct": olasilik,
                             "t_p5_sa": float(t.quantile(0.05)), "t_medyan_sa": float(t.median()),
                             "t_p95_sa": float(t.quantile(0.95))})
    return pd.DataFrame(satirlar)


def metrik_ozeti(df: pd.DataFrame, metrikler_: list[str]) -> pd.DataFrame:
    satirlar = []
    for sid, g in df.groupby("senaryo"):
        for m in metrikler_:
            x = g[m].dropna()
            if len(x):
                satirlar.append({"senaryo": sid, "metrik": m, "n": len(x), "ort": x.mean(), "std": x.std(),
                                 "p5": x.quantile(0.05), "medyan": x.median(), "p95": x.quantile(0.95)})
    return pd.DataFrame(satirlar)
