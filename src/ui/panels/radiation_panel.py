"""Radyasyon paneli: doz hızı, bit flip sayacı, SEE uyarısı."""
from __future__ import annotations

from src.config import thresholds as TH
from src.ui import charts, compat, styles


def goster(st, df, i: int, let_df=None) -> None:
    styles.panel_baslik(st, "RADYASYON PANELİ")
    s = df.iloc[i]
    st.metric("Doz Hızı", f"{s['doz_hizi_msv_sa']:.2f} mSv/sa",
              f"birikimli {s['birikimli_doz_msv']:.1f} mSv", delta_color="off")
    toplam = int(df["bit_flip"].iloc[: i + 1].sum())
    st.metric("Bit Flip", f"{s['bit_flip_dk']:.1f} /dk", f"toplam {toplam}", delta_color="off")
    if s["bit_flip_dk"] > TH.BIT_FLIP_SARI:
        st.warning("SEE UYARISI: bellek hata oranı yüksek — EDAC/scrubbing artırın.")
    if s["doz_hizi_msv_sa"] > TH.DOZ_HIZI_KIRMIZI:
        st.error("DOZ HIZI KRİTİK EŞİĞİN ÜSTÜNDE")
    lim = TH.BIRIKIMLI_DOZ_LIMIT_MSV
    oran = float(s["birikimli_doz_msv"]) / lim
    st.progress(min(max(oran, 0.0), 1.0),
                text=f"Birikimli doz: {s['birikimli_doz_msv']:.1f} / {lim:g} mSv (%{oran * 100:.0f})")
    if oran >= TH.BIRIKIMLI_DOZ_KIRMIZI_ORAN:
        st.error("BİRİKİMLİ DOZ LİMİTİNE ULAŞILDI")
    elif oran >= TH.BIRIKIMLI_DOZ_SARI_ORAN:
        st.warning("Birikimli doz limitin %50'sini aştı")
    compat.plotly(st, charts.doz_grafigi(df, s["zaman_saat"]), key="doz_grafik")
    compat.plotly(st, charts.bit_flip_grafigi(df, s["zaman_saat"]), key="bitflip_grafik")
    onemli = float(df["birikimli_doz_msv"].max()) >= lim * TH.BIRIKIMLI_DOZ_SARI_ORAN
    with st.expander("Birikimli doz grafiği (NASA 250 mSv limiti)", expanded=onemli):
        compat.plotly(st, charts.birikimli_doz_grafigi(df, s["zaman_saat"]), key="birikimli_grafik")
    if let_df is not None:
        with st.expander("LET spektrumu"):
            compat.plotly(st, charts.let_grafigi(let_df), key="let_grafik")
