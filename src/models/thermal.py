"""Termal model: toplu kapasitans (lumped capacitance) -- lise düzeyine uygun."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import constants as C

K0 = 273.15

ORTAM_BASLANGIC_SAAT = {"aydinlik": None, "karanlik": 23.0, "gecis": 17.3, "uzun_gece": 18.0}
AY_SAATI_PER_DUNYA_SAATI = 24.0 / C.AY_GUN_SAAT


def yuzey_sicakligi_serisi(egri: pd.DataFrame, ortam: str, t_s: np.ndarray) -> np.ndarray:
    """Seçilen ortam için Ay yüzey sıcaklığı zaman serisi [K] (Diviner eğrisinden)."""
    if ortam not in ORTAM_BASLANGIC_SAAT:
        raise ValueError(f"Bilinmeyen ortam: {ortam}")
    sure_saat = (t_s[-1] - t_s[0]) / 3600.0
    pencere_lh = sure_saat * AY_SAATI_PER_DUNYA_SAATI
    bas = ORTAM_BASLANGIC_SAAT[ortam]
    if bas is None:
        bas = 12.0 - pencere_lh / 2.0
    lh = (bas + t_s / 3600.0 * AY_SAATI_PER_DUNYA_SAATI) % 24.0
    x = egri["yerel_saat_h"].to_numpy()
    y = egri["T_K"].to_numpy()
    return np.interp(lh, np.concatenate([x, [24.0]]), np.concatenate([y, [y[0]]]))


def etkin_ortam_sicakligi(t_yuzey_k: np.ndarray, f_gorus: float | None = None) -> np.ndarray:
    f = C.GORUS_F if f_gorus is None else f_gorus
    return (f * np.asarray(t_yuzey_k) ** 4 + (1 - f) * C.UZAY_SICAKLIGI ** 4) ** 0.25


def coz(t_yuzey_k: np.ndarray, r_yalitim: np.ndarray, q_ic: np.ndarray,
        t0_c: float = C.BASLANGIC_T_IC_C, dt: float = C.DT,
        kapasite: float = C.ISIL_KAPASITE, isitici=None,
        f_gorus: float | None = None) -> pd.DataFrame:
    """T_iç zaman serisini çözer."""
    t_yuzey_k = np.asarray(t_yuzey_k, float)
    r = np.asarray(r_yalitim, float)
    q = np.asarray(q_ic, float)
    if not (len(t_yuzey_k) == len(r) == len(q)):
        raise ValueError("Girdi serilerinin uzunlukları eşit olmalı.")
    if (r <= 0).any():
        raise ValueError("R_yalıtım pozitif olmalı.")
    t_ort = etkin_ortam_sicakligi(t_yuzey_k, f_gorus)
    n = len(t_yuzey_k)
    t_ic = np.empty(n)
    q_net = np.empty(n)
    q_isitici = np.zeros(n)
    soc = np.full(n, np.nan)
    kilit = np.zeros(n, bool)
    t_ic[0] = t0_c + K0
    for i in range(n):
        if isitici is not None:
            soc[i] = isitici.soc_pct
            kilit[i] = isitici.kilitli
            q_isitici[i] = isitici.adim(t_ic[i] - K0, q[i], dt)
        q_top = q[i] + q_isitici[i]
        q_net[i] = q_top + (t_ort[i] - t_ic[i]) / r[i]
        if i == n - 1:
            break
        t_denge = t_ort[i] + q_top * r[i]
        tau = r[i] * kapasite
        t_ic[i + 1] = t_denge + (t_ic[i] - t_denge) * np.exp(-dt / tau)
    return pd.DataFrame({"T_dis_K": t_yuzey_k, "T_ort_K": t_ort,
                         "T_ic_K": t_ic, "T_ic_C": t_ic - K0, "Q_net_W": q_net,
                         "Q_isitici_W": q_isitici, "soc_pct": soc, "isitici_kilitli": kilit})


SIGMA = C.STEFAN_BOLTZMANN
T_REF_IC = 293.15


def kayip_katsayilari(f_rad: float, t_ref_k: float = T_REF_IC, t_ort_ref_k: float = 67.2):
    """Referans durumda (T_iç = 20 C, karanlık ortam) toplam kaybı doğrusal modelle eşler;."""
    r0 = C.R_YALITIM_NOMINAL
    q_ref = (t_ref_k - t_ort_ref_k) / r0
    g = (1.0 - f_rad) * q_ref / (t_ref_k - t_ort_ref_k)
    k = f_rad * q_ref / (SIGMA * (t_ref_k ** 4 - t_ort_ref_k ** 4)) * SIGMA
    return g, k


def _kayip(t, t_o, g, k):
    return g * (t - t_o) + k * (t ** 4 - t_o ** 4)


def coz_fizik(t_yuzey_k, r_yalitim, q_ic, f_rad=0.5, t0_c=C.BASLANGIC_T_IC_C, dt=C.DT,
              kapasite=C.ISIL_KAPASITE, isitici=None, f_gorus=None):
    """Kayıp = iletim + ışınım: C dT/dt = Q + Q_ısıtıcı - s(t) [G (T-To) + k (T^4-To^4)], s = R0/R(t)."""
    t_yuzey_k = np.asarray(t_yuzey_k, float)
    r = np.asarray(r_yalitim, float)
    q = np.asarray(q_ic, float)
    if not (len(t_yuzey_k) == len(r) == len(q)):
        raise ValueError("Girdi serilerinin uzunlukları eşit olmalı.")
    t_ort = etkin_ortam_sicakligi(t_yuzey_k, f_gorus)
    g, k = kayip_katsayilari(f_rad)
    olcek = C.R_YALITIM_NOMINAL / r
    n = len(t_yuzey_k)
    t_ic = np.empty(n)
    q_net = np.empty(n)
    q_isitici = np.zeros(n)
    soc = np.full(n, np.nan)
    kilit = np.zeros(n, bool)
    t_ic[0] = t0_c + K0
    for i in range(n):
        if isitici is not None:
            soc[i] = isitici.soc_pct
            kilit[i] = isitici.kilitli
            q_isitici[i] = isitici.adim(t_ic[i] - K0, q[i], dt)
        kaynak = q[i] + q_isitici[i]
        o, sc = t_ort[i], olcek[i]
        q_net[i] = kaynak - sc * _kayip(t_ic[i], o, g, k)
        if i == n - 1:
            break
        f = lambda t: (kaynak - sc * _kayip(t, o, g, k)) / kapasite
        k1 = f(t_ic[i])
        k2 = f(t_ic[i] + 0.5 * dt * k1)
        k3 = f(t_ic[i] + 0.5 * dt * k2)
        k4 = f(t_ic[i] + dt * k3)
        t_ic[i + 1] = t_ic[i] + dt / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)
    return pd.DataFrame({"T_dis_K": t_yuzey_k, "T_ort_K": t_ort,
                         "T_ic_K": t_ic, "T_ic_C": t_ic - K0, "Q_net_W": q_net,
                         "Q_isitici_W": q_isitici, "soc_pct": soc, "isitici_kilitli": kilit})
