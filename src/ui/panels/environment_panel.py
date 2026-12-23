"""Çevresel tehditler paneli: toz, asteroit, sensör sağlığı."""
from __future__ import annotations

import math

from src.ui import charts, compat, styles


def goster(st, df, i: int, asteroit_meta=None) -> None:
    styles.panel_baslik(st, "ÇEVRESEL TEHDİTLER")
    s = df.iloc[i]
    st.metric("Toz Akısı", f"{s['toz_aki']:.2f} /cm²/s",
              f"optik verim %{s['optik_verim']:.1f}", delta_color="off")
    if math.isnan(s["asteroit_km"]):
        st.metric("Asteroit Mesafesi", "— (takip yok)")
    else:
        ad = asteroit_meta["ad"] if asteroit_meta else ""
        st.metric(f"Asteroit Mesafesi {ad}", f"{s['asteroit_km']:,.0f} km",
                  "GÖZLEM MODU ÖNERİLİR" if s["gozlem_onerisi"] else "gözlem gerekmiyor",
                  delta_color="off")
    durum = s["sensor"]
    st.metric("Sensör Durumu", durum, "T_dış sensörü", delta_color="off")
    if durum != "OK":
        st.warning(f"Dış sıcaklık sensörü: {durum} — gösterilen değer son geçerli ölçümdür.")
    compat.plotly(st, charts.toz_grafigi(df, s["zaman_saat"]), key="toz_grafik")
