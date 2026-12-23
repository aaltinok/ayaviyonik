"""FDIR performans analizi (Monte Carlo): tespit gecikmesi, yanlış alarm, kaçırma ve kesinti tahmini."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.avionics import fdir
from src.config import constants as C
from src.models import thermal

SIGMA_OLCUM_K = 0.3
SIGMA_YUZEY_K = 3.0
TAU_YUZEY_S = 2 * 3600
SIGMA_R_BAGIL = 0.05
SIGMA_Q_W, TAU_Q_S = 2.0, 6 * 3600
ARIZA_ZAMANI_S = 24 * 3600
H_IZGARA = [4, 6, 8, 10, 14, 20, 30]
KAPPA = 1.0

ARIZALAR = {
    "sapma_0.5": ("sapma", 0.5, "Sapma 0,5 K/sa"), "sapma_1": ("sapma", 1.0, "Sapma 1 K/sa"),
    "sapma_2": ("sapma", 2.0, "Sapma 2 K/sa"), "sicrama_2": ("sicrama", 2.0, "Sıçrama +2 K"),
    "sicrama_5": ("sicrama", 5.0, "Sıçrama +5 K"), "takilma": ("takilma", 0.0, "Takılma (donmuş değer)"),
}


def _ar1(rng, n, dt, tau, sigma):
    a = np.exp(-dt / tau)
    x = np.empty(n)
    x[0] = rng.normal(0, sigma)
    w = rng.normal(0, sigma * np.sqrt(1 - a * a), n)
    for k in range(1, n):
        x[k] = a * x[k - 1] + w[k]
    return x


def gercek_senaryo(veri: dict, rng: np.random.Generator, ortam: str, sure_saat: float = 48.0) -> dict:
    dt = C.DT
    t = np.arange(0, sure_saat * 3600 + 1, dt, dtype=float)
    n = len(t)
    t_nom = thermal.yuzey_sicakligi_serisi(veri["termal"], ortam, t)
    t_gercek = np.clip(t_nom + _ar1(rng, n, dt, TAU_YUZEY_S, SIGMA_YUZEY_K), 20.0, None)
    R_gercek = C.R_YALITIM_NOMINAL * (1 + rng.normal(0, SIGMA_R_BAGIL))
    Q_gercek = C.IC_ISI_URETIMI + _ar1(rng, n, dt, TAU_Q_S, SIGMA_Q_W)
    term = thermal.coz(t_gercek, np.full(n, R_gercek), Q_gercek)
    return {"t": t, "T_gercek_K": term["T_ic_K"].to_numpy(),
            "T_ort_nom_K": thermal.etkin_ortam_sicakligi(t_nom),
            "Q_nom_W": np.full(n, C.IC_ISI_URETIMI), "t_yuzey_nom": t_nom, "t_yuzey_gercek": t_gercek}


def ariza_uygula(y: np.ndarray, t: np.ndarray, tip: str, buyukluk: float) -> np.ndarray:
    y = y.copy()
    m = t >= ARIZA_ZAMANI_S
    i0 = int(np.argmax(m))
    if tip == "sapma":
        y[m] += buyukluk * (t[m] - ARIZA_ZAMANI_S) / 3600.0
    elif tip == "sicrama":
        y[m] += buyukluk
    elif tip == "takilma":
        y[m] = y[i0 - 1]
    return y


def _dk(i: int | None, t: np.ndarray) -> float:
    return float("nan") if i is None else (t[i] - ARIZA_ZAMANI_S) / 60.0


def fdir_mc(veri: dict, ortam: str, n: int = 150, tohum: int = 11, ilerleme=None) -> pd.DataFrame:
    """Uzun tablo: kosu, ariza, yontem (cusum_h / esik), gecikme_dk (NaN: tespit yok), yanlis_alarm."""
    rng = np.random.default_rng(tohum)
    satirlar = []
    for i in range(n):
        g = gercek_senaryo(veri, rng, ortam)
        t = g["t"]
        gurultu = rng.normal(0, SIGMA_OLCUM_K, len(t))
        y_saglam = g["T_gercek_K"] + gurultu
        durumlar = {"saglam": y_saglam}
        for ad, (tip, b, _) in ARIZALAR.items():
            durumlar[ad] = ariza_uygula(y_saglam, t, tip, b)
        for ad, y in durumlar.items():
            _, nu = fdir.gozlemci_calistir(y, g["T_ort_nom_K"], g["Q_nom_W"], sigma_olcum=SIGMA_OLCUM_K)
            gs = fdir.cusum(nu, KAPPA)
            on = t < ARIZA_ZAMANI_S
            for h in H_IZGARA:
                idx = fdir.ilk_asma(gs, h)
                yanlis = idx is not None and t[idx] < ARIZA_ZAMANI_S
                if ad == "saglam":
                    satirlar.append({"kosu": i, "ariza": ad, "yontem": f"cusum_{h}", "h": h,
                                     "gecikme_dk": float("nan"), "yanlis_alarm": idx is not None})
                else:
                    ger = fdir.ilk_asma(np.where(t >= ARIZA_ZAMANI_S, gs, 0.0), h)
                    satirlar.append({"kosu": i, "ariza": ad, "yontem": f"cusum_{h}", "h": h,
                                     "gecikme_dk": _dk(ger, t), "yanlis_alarm": yanlis})
            ie = fdir.esik_dedektoru(y)
            if ad == "saglam":
                satirlar.append({"kosu": i, "ariza": ad, "yontem": "esik", "h": np.nan,
                                 "gecikme_dk": float("nan"), "yanlis_alarm": ie is not None})
            else:
                ie_gec = fdir.esik_dedektoru(np.where(t >= ARIZA_ZAMANI_S, y, 293.15))
                satirlar.append({"kosu": i, "ariza": ad, "yontem": "esik", "h": np.nan,
                                 "gecikme_dk": _dk(ie_gec, t), "yanlis_alarm": ie is not None and t[ie] < ARIZA_ZAMANI_S})
        if ilerleme and (i + 1) % 10 == 0:
            ilerleme((i + 1) / n, f"{ortam}: {i + 1}/{n}")
    return pd.DataFrame(satirlar)


def fdir_ozet(df: pd.DataFrame, sure_saat: float = 48.0) -> pd.DataFrame:
    """Yöntem × arıza özeti: tespit olasılığı, medyan/p90 gecikme, yanlış alarm olasılığı (sağlam, 48 sa)."""
    yanlis = (df[df["ariza"] == "saglam"].groupby("yontem")["yanlis_alarm"].mean() * 100).rename("yanlis_alarm_pct")
    satirlar = []
    for (yontem, ariza), g in df[df["ariza"] != "saglam"].groupby(["yontem", "ariza"]):
        gec = g["gecikme_dk"]
        satirlar.append({"yontem": yontem, "ariza": ariza, "ariza_adi": ARIZALAR[ariza][2],
                         "tespit_olasiligi_pct": float(gec.notna().mean() * 100),
                         "gecikme_medyan_dk": float(gec.median()), "gecikme_p90_dk": float(gec.quantile(0.9)),
                         "yanlis_alarm_pct": float(yanlis.get(yontem, np.nan))})
    return pd.DataFrame(satirlar)


def kesinti_tahmin(veri: dict, n: int = 300, tohum: int = 5,
                   sureler_dk=(5, 15, 30, 60, 120, 240), tau_bias_s: float = 2 * 3600) -> pd.DataFrame:
    """Dış (yüzey) sıcaklık sensörü kesintisinde iki tahmin yöntemi: son değeri tut vs model (eğri + sönen sapma)."""
    rng = np.random.default_rng(tohum)
    hata = {(s, y): [] for s in sureler_dk for y in ("son_deger", "model")}
    dt = C.DT
    for _ in range(n):
        g = gercek_senaryo(veri, rng, "gecis", 48.0)
        t, gercek, nom = g["t"], g["t_yuzey_gercek"], g["t_yuzey_nom"]
        olcum = gercek + rng.normal(0, 0.5, len(t))
        for s in sureler_dk:
            adim = int(s * 60 / dt)
            k0 = int(rng.integers(int(2 * 3600 / dt), int((48 - max(sureler_dk) / 60 - 0.1) * 3600 / dt)))
            y_son = olcum[k0 - 1]
            sapma0 = y_son - nom[k0 - 1]
            idx = np.arange(k0, k0 + adim)
            tau = (idx - (k0 - 1)) * dt
            tahmin_model = nom[idx] + sapma0 * np.exp(-tau / tau_bias_s)
            hata[(s, "son_deger")].append(y_son - gercek[idx])
            hata[(s, "model")].append(tahmin_model - gercek[idx])
    satirlar = []
    for (s, y), listeler in hata.items():
        e = np.concatenate(listeler)
        satirlar.append({"sure_dk": s, "yontem": y, "rmse_K": float(np.sqrt(np.mean(e ** 2))),
                         "p95_mutlak_K": float(np.percentile(np.abs(e), 95)), "maks_mutlak_K": float(np.max(np.abs(e)))})
    return pd.DataFrame(satirlar).sort_values(["sure_dk", "yontem"]).reset_index(drop=True)
