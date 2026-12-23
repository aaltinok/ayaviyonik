"""Streamlit @st.cache_data sarmalayıcısı."""
from __future__ import annotations

from functools import lru_cache

try:
    import streamlit as st
    _cache = st.cache_data(show_spinner=False)
except Exception:
    st = None

    def _cache(fn):
        return lru_cache(maxsize=None)(fn)


from src.data import preprocessor  # noqa: E402


@_cache
def veri_paketi() -> dict:
    """Ham veriyi bir kez okuyup işler; sonraki çağrılar önbellekten gelir."""
    return preprocessor.hepsini_isle(yaz=True)


def onbellegi_temizle() -> None:
    if st is not None:
        st.cache_data.clear()
    else:
        veri_paketi.cache_clear()


@_cache
def simule(ortam: str, olay: str, ayar: tuple = (), tohum: int = 42):
    """Kenar çubuğu seçimini çalıştırır (önbellekli). ayar: ((anahtar, değer), ...) çarpanları."""
    from src.scenarios import definitions, executor
    sid, tanim = definitions.coz_secim(ortam, olay)
    return executor.calistir(sid, veri_paketi(), tanim, tohum=tohum, ayar=dict(ayar) or None)


@_cache
def karsilastirma(ayar: tuple = (), tohum: int = 42):
    """Tüm senaryolar -> karşılaştırma tablosu (önbellekli)."""
    from src.scenarios import comparator, definitions, executor
    veri = veri_paketi()
    sonuclar = {sid: executor.calistir(sid, veri, tohum=tohum, ayar=dict(ayar) or None)
                for sid in definitions.SENARYOLAR}
    return comparator.karsilastirma_tablosu(sonuclar)
