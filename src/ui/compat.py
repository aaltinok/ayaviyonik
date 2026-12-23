"""Streamlit sürüm uyumluluğu: `use_container_width` (eski) ↔ `width="stretch"` (yeni, ≥ 1.50)."""
from __future__ import annotations


def _surum(st) -> tuple[int, int]:
    try:
        a = str(st.__version__).split(".")
        return int(a[0]), int(a[1])
    except Exception:
        return (0, 0)


def yeni_api(st) -> bool:
    return _surum(st) >= (1, 50)


def plotly(st, fig, key: str | None = None) -> None:
    if yeni_api(st):
        st.plotly_chart(fig, key=key, width="stretch")
    else:
        st.plotly_chart(fig, key=key, use_container_width=True)


def tablo(st, df, height: int | None = None, **kw) -> None:
    ek = {"height": height} if height else {}
    if yeni_api(st):
        st.dataframe(df, width="stretch", hide_index=True, **ek, **kw)
    else:
        st.dataframe(df, use_container_width=True, hide_index=True, **ek, **kw)


def dugme(st, etiket: str, kap=None, **kw) -> bool:
    hedef = kap if kap is not None else st
    if yeni_api(st):
        return hedef.button(etiket, width="stretch", **kw)
    return hedef.button(etiket, use_container_width=True, **kw)
