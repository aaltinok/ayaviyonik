"""Durum paneli: alarm banner (renk kodlu) ve önerilen eylem."""
from __future__ import annotations

from src.avionics import alarm_manager as AM
from src.ui import styles


def banner(st, aktif: list[str]) -> None:
    ust, digerleri = AM.en_yuksek(aktif)
    if ust is None:
        st.markdown(styles.banner_html("SİSTEM NOMİNAL", "YEŞİL"), unsafe_allow_html=True)
        return
    st.markdown(styles.banner_html(ust.baslik, ust.seviye, ust.kod, ust.yanip_sonme),
                unsafe_allow_html=True)
    if digerleri:
        with st.expander(f"Diğer Uyarılar ({len(digerleri)})", expanded=True):
            for a in digerleri:
                st.markdown(styles.rozet_html(a.kod, styles.SEVIYE_RENK[a.seviye]) + " " + a.baslik,
                            unsafe_allow_html=True)


def onerilen_eylem(st, aktif: list[str]) -> None:
    styles.panel_baslik(st, "ÖNERİLEN EYLEM")
    st.markdown(f"**{AM.onerilen_eylem(aktif)}**")
