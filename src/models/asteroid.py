"""Asteroit yakın geçiş etkisi (C1): mesafe zaman serisi ve gözlem önerisi."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import constants as C


def en_yakin_gecis(cad: pd.DataFrame) -> dict:
    """JPL CAD tablosundan (dist_km'ye göre sıralı) en yakın geçişi seçer."""
    satir = cad.sort_values("dist_km").iloc[0]
    return {"ad": str(satir.get("des", "?")), "tarih": str(satir.get("cd", "")),
            "d_min_km": float(satir["dist_km"]), "v_km_s": float(satir["v_rel"])}


def mesafe_serisi(t_s: np.ndarray, gecis: dict, tca_s: float | None = None) -> np.ndarray:
    """Doğrusal (düz çizgi) yaklaşımla Ay'a olan mesafe [km]:."""
    if tca_s is None:
        tca_s = (t_s[0] + t_s[-1]) / 2.0
    return np.hypot(gecis["d_min_km"], gecis["v_km_s"] * (np.asarray(t_s) - tca_s))


def gozlem_onerisi(mesafe_km: np.ndarray) -> np.ndarray:
    """Mesafe eşiğin altındaysa True (bilimsel gözlem modu önerilir)."""
    return np.asarray(mesafe_km) < C.ASTEROIT_GOZLEM_ESIGI_KM
