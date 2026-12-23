"""Radyasyon modeli: doz hızı, birikimli doz ve bit flip (SEE) üretimi."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import constants as C


def doz_bilesenleri(t_s: np.ndarray, baz: pd.DataFrame, spe: pd.DataFrame | None,
                    spe_aktif: bool) -> tuple[np.ndarray, np.ndarray]:
    """(baz GCR, SPE ek) doz hızı bileşenleri [mSv/sa]. Baz veri kısaysa döngüsel tekrarlanır."""
    tb = baz["t_s"].to_numpy()
    db = baz["doz_hizi_msv_sa"].to_numpy()
    gcr = np.interp(np.mod(t_s, tb[-1]), tb, db)
    if spe_aktif and spe is not None:
        ek = np.interp(t_s, spe["t_s"].to_numpy(), spe["spe_doz_msv_sa"].to_numpy(), right=0.0)
    else:
        ek = np.zeros_like(gcr)
    return gcr, ek


def doz_hizi(t_s: np.ndarray, baz: pd.DataFrame, spe: pd.DataFrame | None,
             spe_aktif: bool) -> np.ndarray:
    """Toplam doz hızı [mSv/sa] = baz GCR (CRaTER) + (varsa) SPE katkısı."""
    gcr, ek = doz_bilesenleri(t_s, baz, spe, spe_aktif)
    return gcr + ek


def kalkan_faktoru(kalkan_gcm2: float) -> float:
    """SPE dozunun x g/cm² alüminyum arkasındaki azalma çarpanı: exp(-x/X0) (ÖĞRETİCİ model)."""
    return float(np.exp(-max(kalkan_gcm2, 0.0) / C.KALKAN_X0_GCM2))


def tid_krad(gcr_msv_sa, spe_ek_msv_sa, dt: float = C.DT) -> np.ndarray:
    """Elektronik için birikimli TID [krad(Si)]."""
    mgy_sa = (np.asarray(gcr_msv_sa) / C.KALITE_GCR + np.asarray(spe_ek_msv_sa) / C.KALITE_SPE)
    return np.cumsum(mgy_sa * dt / 3600.0) / 1000.0 * C.GY_KRAD


def bit_flip_lambda(doz: np.ndarray, t_s: np.ndarray, patlama: dict | None = None,
                    k_see: float | None = None) -> np.ndarray:
    """Bit flip oranı lambda [1/dk] = LAMBDA0 + K_SEE · doz_hızı (+ varsa enjekte SEE patlaması)."""
    lam = C.SEE_LAMBDA0 + (C.SEE_K if k_see is None else k_see) * np.asarray(doz)
    if patlama:
        b, s = patlama["baslangic_s"], patlama["sure_s"]
        maske = (t_s >= b) & (t_s < b + s)
        lam = np.where(maske, np.maximum(lam, patlama["lambda_dk"]), lam)
    return lam


def bit_flip(doz: np.ndarray, t_s: np.ndarray, dt: float = C.DT,
             patlama: dict | None = None, tohum: int = C.SEE_RASTGELE_TOHUM,
             k_see: float | None = None) -> np.ndarray:
    """Her adımdaki bit flip sayısını Poisson dağılımıyla üretir."""
    rng = np.random.default_rng(tohum)
    lam = bit_flip_lambda(doz, t_s, patlama, k_see)
    return rng.poisson(lam * dt / 60.0)


def birikimli_doz(doz: np.ndarray, dt: float = C.DT) -> np.ndarray:
    """Birikimli doz [mSv] (sol Riemann toplamı)."""
    return np.cumsum(np.asarray(doz) * dt / 3600.0)


def kayan_doz(kum: np.ndarray, dt: float = C.DT, gun: float = C.KAYAN_DOZ_PENCERESI_GUN) -> np.ndarray:
    """Son ``gun`` günde biriken doz [mSv] (kayan pencere). Simülasyon pencereden kısaysa = birikimli doz."""
    n = int(round(gun * 24 * 3600 / dt))
    kum = np.asarray(kum, float)
    out = kum.copy()
    if len(kum) > n:
        out[n:] = kum[n:] - kum[:-n]
    return out


def kalkan_faktoru_sec(ayar: dict) -> float:
    """ayar['kalkan_model'] 0: ustel (öğretici), 1: Bethe-Bloch/CSDA (alt sınır)."""
    from src.models import shielding
    x = ayar["kalkan_gcm2"]
    if ayar.get("kalkan_model", 0.0) >= 0.5:
        return shielding.doz_carpani(x, gamma=ayar.get("gamma", 3.0))
    return kalkan_faktoru(x)
