"""Önceden hesaplanmış analiz sonuçlarını (data/processed/analiz/*.csv) okur."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

try:
    import streamlit as _st
    _onbellek = _st.cache_data(show_spinner=False)
except Exception:
    def _onbellek(fn):
        return fn

DIZIN = Path(__file__).resolve().parents[2] / "data" / "processed" / "analiz"


@_onbellek
def _oku(yol: str, degisim: float) -> pd.DataFrame:
    return pd.read_csv(yol)


def oku(ad: str) -> pd.DataFrame | None:
    """CSV yoksa None döner (arayüz bu durumda `python run_analysis.py` komutunu önerir)."""
    yol = DIZIN / ad
    if not yol.exists():
        return None
    return _oku(str(yol), yol.stat().st_mtime)


def hazir() -> bool:
    return all((DIZIN / f).exists() for f in ("tornado.csv", "mc_parametre.csv", "fdir_ozet.csv", "yakinsama.csv"))


def eksik_mesaj(st) -> None:
    st.info("Bu analiz sonuçları henüz üretilmedi. Terminalde `python run_analysis.py` "
            "(tam, birkaç dakika) veya `python run_analysis.py --hizli` (küçük örneklem) çalıştırıp sayfayı yenileyin.")
