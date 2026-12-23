"""Termal panel: iç/dış sıcaklık metrikleri + zaman serisi (yeşil/sarı/kırmızı)."""
from __future__ import annotations

from src.config import thresholds as TH
from src.ui import charts, compat, styles


def goster(st, df, i: int) -> None:
    styles.panel_baslik(st, "TERMAL PANEL")
    satir = df.iloc[i]
    t_ic = satir["T_ic_C"]
    onceki = df["T_ic_C"].iloc[max(i - 60, 0)]
    st.metric("İç Sıcaklık", f"{t_ic:.1f} °C", f"{t_ic - onceki:+.1f} °C / sa",
              delta_color="off")
    etiket = "Dış Sıcaklık"
    if satir["sensor"] != "OK":
        etiket += f" ({satir['sensor']})"
    st.metric(etiket, f"{satir['T_dis_gor_C']:.0f} °C",
              f"gerçek: {satir['T_dis_C']:.0f} °C" if satir["sensor"] != "OK" else None,
              delta_color="off")
    if t_ic < TH.T_IC_KIRMIZI_ALT or t_ic > TH.T_IC_KIRMIZI_UST:
        st.error("T_iç KRİTİK aralıkta")
    elif t_ic < TH.T_IC_SARI_ALT or t_ic > TH.T_IC_SARI_UST:
        st.warning("T_iç UYARI aralığında")
    else:
        st.success("T_iç nominal")
    compat.plotly(st, charts.termal_grafigi(df, satir["zaman_saat"]), key="termal_grafik")
