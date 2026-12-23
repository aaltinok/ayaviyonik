"""Olay günlüğü ("kara kutu"): alarm, sensör kesintisi, bit flip, arıza enjeksiyonu."""
from __future__ import annotations

import pandas as pd


def zaman_damgasi(t_s: float) -> str:
    t = int(round(t_s))
    return f"T+{t // 3600:02d}:{(t % 3600) // 60:02d}:{t % 60:02d}"


class OlayGunlugu:
    def __init__(self):
        self._kayit: list[dict] = []

    def ekle(self, t_s: float, tur: str, aciklama: str, seviye: str = "BİLGİ") -> None:
        self._kayit.append({"t_s": float(t_s), "zaman": zaman_damgasi(t_s),
                            "tur": tur, "seviye": seviye, "aciklama": aciklama})

    def dataframe(self) -> pd.DataFrame:
        kolonlar = ["t_s", "zaman", "tur", "seviye", "aciklama"]
        if not self._kayit:
            return pd.DataFrame(columns=kolonlar)
        return (pd.DataFrame(self._kayit, columns=kolonlar)
                .sort_values("t_s", kind="stable").reset_index(drop=True))
