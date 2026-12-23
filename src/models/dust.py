"""Sentetik toz akısı ve optik sensör verimliliği modeli (C2)."""
from __future__ import annotations

import numpy as np

from src.config import constants as C


def toz_akisi(t_s: np.ndarray, olay_aktif: bool) -> np.ndarray:
    """Toz akısı [parçacık/cm^2/s]. olay_aktif ise trapezoit toz patlaması eklenir."""
    akı = np.full(len(t_s), C.TOZ_BAZ_AKI, dtype=float)
    if not olay_aktif:
        return akı
    b, y, s = C.TOZ_BASLANGIC_S, C.TOZ_YUKSELIS_S, C.TOZ_SURE_S
    ek = C.TOZ_ZIRVE_AKI - C.TOZ_BAZ_AKI
    t = np.asarray(t_s, float) - b
    profil = np.zeros_like(t)
    yuk = (t >= 0) & (t < y)
    profil[yuk] = t[yuk] / y
    plato = (t >= y) & (t < s - y)
    profil[plato] = 1.0
    azal = (t >= s - y) & (t < s)
    profil[azal] = (s - t[azal]) / y
    return akı + ek * profil


def optik_verim(akı: np.ndarray, dt: float = C.DT, beta: float | None = None) -> np.ndarray:
    """Optik sensör verimi [%]; birikimli toz yüküne bağlı."""
    yuk = np.cumsum(np.asarray(akı) * dt)
    return 100.0 * np.exp(-(C.TOZ_BETA if beta is None else beta) * yuk)
