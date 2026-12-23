"""Güç paneli: batarya SOC, ısıtıcı gücü ve kilit durumu (yalnızca ısıtıcılı senaryolarda görünür)."""
from __future__ import annotations

from src.config import thresholds as TH
from src.ui import charts, compat, styles


def goster(st, df, i: int) -> None:
    if not df["soc_pct"].notna().any():
        return
    styles.panel_baslik(st, "GÜÇ / ISITICI")
    s = df.iloc[i]
    ort = float(df["Q_isitici_W"].iloc[max(i - 59, 0): i + 1].mean())
    st.metric("Batarya (SOC)", f"{s['soc_pct']:.1f} %", f"ısıtıcı ort. {ort:.0f} W (1 sa)", delta_color="off")
    if bool(s["isitici_kilitli"]):
        st.error("ISITICI KİLİTLİ — batarya kritik, iç sıcaklık serbest düşüyor")
    elif s["soc_pct"] < TH.BATARYA_SARI_PCT:
        st.warning("Batarya düşük — gece sonu enerji bütçesi sınırda")
    else:
        st.success("Enerji bütçesi nominal")
    compat.plotly(st, charts.enerji_grafigi(df, s["zaman_saat"]), key="enerji_grafik")
