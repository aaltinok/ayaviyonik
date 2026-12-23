"""Sensör kesintisi (S1): veri gelmemesi ve "TAHMİNİ" değer üretimi."""
from __future__ import annotations

import numpy as np

from src.config import constants as C

OK, KESINTI, TAHMINI = "OK", "KESİNTİ", "TAHMİNİ"


def uygula(deger: np.ndarray, t_s: np.ndarray, baslangic_s: float | None,
           sure_s: float | None) -> tuple[np.ndarray, list[str]]:
    """Dış sıcaklık sensörü okumasına kesinti uygular."""
    cikti = np.asarray(deger, float).copy()
    durum = [OK] * len(cikti)
    if baslangic_s is None or not sure_s:
        return cikti, durum
    son_gecerli = None
    for i, t in enumerate(t_s):
        if baslangic_s <= t < baslangic_s + sure_s:
            if son_gecerli is None:
                son_gecerli = cikti[i - 1] if i > 0 else cikti[i]
            cikti[i] = son_gecerli
            durum[i] = KESINTI if (t - baslangic_s) < C.SENSOR_TESPIT_GECIKMESI_S else TAHMINI
    return cikti, durum
