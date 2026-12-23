"""Plotly grafik fonksiyonları (zaman serisi, gösterge, çubuk)."""
from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.avionics import alarm_manager as AM
from src.config import constants as C
from src.config import thresholds as TH
from src.ui import styles

_SABIT = dict(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
              plot_bgcolor="rgba(14,22,33,0.55)", margin=dict(l=10, r=10, t=36, b=10),
              height=300, legend=dict(orientation="h", y=-0.2),
              font=dict(family="ui-monospace, Menlo, Consolas, monospace", size=12))


def _imlec(fig: go.Figure, x_imlec: float | None) -> None:
    if x_imlec is not None:
        fig.add_vline(x=x_imlec, line=dict(color="#FFFFFF", width=1, dash="dot"))


def _renk_parcalari(x, y, seviye):
    """Çizgiyi seviyeye göre yeşil/sarı/kırmızı parçalara böler (kesintisiz görünsün diye 1 nokta taşırır)."""
    izler = []
    for lv, renk in ((0, styles.YESIL), (1, styles.SARI), (2, styles.KIRMIZI)):
        m = seviye == lv
        genis = m.copy()
        genis[1:] |= m[:-1]
        yy = np.where(genis, y, np.nan)
        izler.append(go.Scatter(x=x, y=yy, mode="lines", line=dict(color=renk, width=2),
                                name={0: "Nominal", 1: "Uyarı", 2: "Kritik"}[lv],
                                connectgaps=False, hoverinfo="skip" if lv else "y"))
    return izler


def termal_grafigi(df, x_imlec=None) -> go.Figure:
    t = df["T_ic_C"].to_numpy()
    seviye = np.zeros(len(t), int)
    seviye[(t < TH.T_IC_SARI_ALT) | (t > TH.T_IC_SARI_UST)] = 1
    seviye[(t < TH.T_IC_KIRMIZI_ALT) | (t > TH.T_IC_KIRMIZI_UST)] = 2
    fig = go.Figure(_renk_parcalari(df["zaman_saat"], t, seviye))
    fig.add_trace(go.Scatter(x=df["zaman_saat"], y=df["T_dis_gor_C"], name="T_dış (sensör)",
                             mode="lines", line=dict(color=styles.MAVI, width=1, dash="dot"),
                             yaxis="y2"))
    for y, renk in ((TH.T_IC_SARI_ALT, styles.SARI), (TH.T_IC_KIRMIZI_ALT, styles.KIRMIZI),
                    (TH.T_IC_KIRMIZI_UST, styles.KIRMIZI)):
        fig.add_hline(y=y, line=dict(color=renk, width=1, dash="dash"))
    _imlec(fig, x_imlec)
    fig.update_layout(**_SABIT, title="İç sıcaklık [°C] (sol) / Dış sıcaklık [°C] (sağ)",
                      xaxis_title="Zaman [sa]", yaxis_title="T_iç [°C]",
                      yaxis2=dict(overlaying="y", side="right", title="T_dış [°C]",
                                  showgrid=False))
    return fig


def doz_grafigi(df, x_imlec=None) -> go.Figure:
    fig = go.Figure(go.Scatter(x=df["zaman_saat"], y=df["doz_hizi_msv_sa"], mode="lines",
                               line=dict(color=styles.SARI, width=2), name="Doz hızı"))
    fig.add_hline(y=TH.DOZ_HIZI_KIRMIZI, line=dict(color=styles.KIRMIZI, width=1, dash="dash"),
                  annotation_text=f"{TH.DOZ_HIZI_KIRMIZI:g} mSv/sa")
    fig.add_hline(y=TH.DOZ_HIZI_SARI, line=dict(color=styles.SARI, width=1, dash="dash"))
    _imlec(fig, x_imlec)
    fig.update_layout(**_SABIT, title="Doz hızı [mSv/sa] (log)", xaxis_title="Zaman [sa]",
                      yaxis_title="mSv/sa", yaxis_type="log")
    return fig


def bit_flip_grafigi(df, x_imlec=None) -> go.Figure:
    fig = go.Figure(go.Scatter(x=df["zaman_saat"], y=df["bit_flip_dk"], mode="lines",
                               line=dict(color=styles.MAVI, width=2), name="bit flip/dk"))
    fig.add_hline(y=TH.BIT_FLIP_SARI, line=dict(color=styles.SARI, width=1, dash="dash"))
    _imlec(fig, x_imlec)
    fig.update_layout(**{**_SABIT, "height": 220}, title="Bit flip oranı [1/dk, 5 dk ort.]",
                      xaxis_title="Zaman [sa]")
    return fig


def birikimli_doz_grafigi(df, x_imlec=None) -> go.Figure:
    lim = TH.BIRIKIMLI_DOZ_LIMIT_MSV
    fig = go.Figure(go.Scatter(x=df["zaman_saat"], y=df["birikimli_doz_msv"], mode="lines",
                               line=dict(color=styles.MAVI, width=2), name="Birikimli doz"))
    fig.add_hline(y=lim * TH.BIRIKIMLI_DOZ_SARI_ORAN, line=dict(color=styles.SARI, width=1, dash="dash"),
                  annotation_text=f"%{TH.BIRIKIMLI_DOZ_SARI_ORAN * 100:.0f} ({lim * TH.BIRIKIMLI_DOZ_SARI_ORAN:g} mSv)")
    fig.add_hline(y=lim * TH.BIRIKIMLI_DOZ_KIRMIZI_ORAN, line=dict(color=styles.KIRMIZI, width=1, dash="dash"),
                  annotation_text=f"limit {lim:g} mSv")
    _imlec(fig, x_imlec)
    fig.update_layout(**{**_SABIT, "height": 240}, title="Birikimli doz [mSv]",
                      xaxis_title="Zaman [sa]", yaxis_title="mSv")
    return fig


def enerji_grafigi(df, x_imlec=None) -> go.Figure:
    """Batarya SOC (sol) ve ısıtıcı gücü, 1 saatlik kayan ortalama (sağ)."""
    isitici = df["Q_isitici_W"].rolling(60, min_periods=1).mean()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["zaman_saat"], y=df["soc_pct"], name="Batarya SOC [%]",
                             line=dict(color=styles.YESIL, width=2)))
    fig.add_trace(go.Scatter(x=df["zaman_saat"], y=isitici, name="Isıtıcı (1 sa ort.) [W]",
                             line=dict(color=styles.MAVI, width=1, dash="dot"), yaxis="y2"))
    fig.add_hline(y=TH.BATARYA_SARI_PCT, line=dict(color=styles.SARI, width=1, dash="dash"))
    fig.add_hline(y=C.BATARYA_KESME_PCT, line=dict(color=styles.KIRMIZI, width=1, dash="dash"))
    _imlec(fig, x_imlec)
    fig.update_layout(**{**_SABIT, "height": 240}, title="Batarya SOC [%] (sol) / Isıtıcı gücü [W] (sağ)",
                      xaxis_title="Zaman [sa]", yaxis_title="SOC [%]", yaxis_range=[0, 100],
                      yaxis2=dict(overlaying="y", side="right", title="W", showgrid=False))
    return fig


def toz_grafigi(df, x_imlec=None) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["zaman_saat"], y=df["toz_aki"], name="Toz akısı",
                             line=dict(color=styles.SARI)))
    fig.add_trace(go.Scatter(x=df["zaman_saat"], y=df["optik_verim"], name="Optik verim [%]",
                             line=dict(color=styles.MAVI), yaxis="y2"))
    fig.add_hline(y=TH.TOZ_AKISI_SARI, line=dict(color=styles.SARI, width=1, dash="dash"))
    _imlec(fig, x_imlec)
    fig.update_layout(**{**_SABIT, "height": 240}, title="Toz akısı ve optik verim",
                      xaxis_title="Zaman [sa]", yaxis_title="parçacık/cm²/s",
                      yaxis2=dict(overlaying="y", side="right", title="%", showgrid=False))
    return fig


def gosterge(deger: float, baslik: str, aralik: tuple[float, float],
             sari: float, kirmizi: float, birim: str = "") -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=deger, title={"text": baslik},
        number={"suffix": f" {birim}"},
        gauge={"axis": {"range": list(aralik)}, "bar": {"color": "#E6EDF3"},
               "steps": [{"range": [aralik[0], sari], "color": "#00330a"},
                         {"range": [sari, kirmizi], "color": "#332b00"},
                         {"range": [kirmizi, aralik[1]], "color": "#3a0000"}]}))
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                      height=200, margin=dict(l=20, r=20, t=40, b=10))
    return fig


def let_grafigi(let_df) -> go.Figure:
    fig = go.Figure(go.Bar(x=let_df["let_kev_um"], y=let_df["bagil_akis"],
                           marker_color=styles.MAVI))
    fig.update_layout(**{**_SABIT, "height": 220}, title="LET spektrumu (bağıl akış)",
                      xaxis_title="LET [keV/µm]", xaxis_type="log", yaxis_type="log")
    return fig


def karsilastirma_cubuk(tablo, kolon: str, baslik: str) -> go.Figure:
    fig = go.Figure(go.Bar(x=tablo["Senaryo"], y=tablo[kolon],
                           marker_color=[styles.SEVIYE_RENK.get(a, styles.GRI)
                                         for a in tablo["En yüksek alarm"]],
                           text=tablo[kolon], textposition="outside"))
    fig.update_layout(**{**_SABIT, "height": 320}, title=baslik)
    return fig


_KOYU_KIRMIZI, _KOYU_SARI, _KOYU_YESIL = "#5a0f14", "#5a4a00", "#0b3d1d"


def _azalt(n: int, max_n: int = 2500) -> tuple[slice, int]:
    k = max(1, int(np.ceil(n / max_n)))
    return slice(None, None, k), k


def _blok_max(maske: np.ndarray, k: int) -> np.ndarray:
    """Bool dizisini k'lik bloklarda 'herhangi biri doğru' ile küçültür (kısa alarmlar kaybolmasın)."""
    if k == 1:
        return maske
    n = len(maske)
    pad = (-n) % k
    m = np.concatenate([maske, np.zeros(pad, bool)]).reshape(-1, k)
    return m.any(axis=1)


def _yatay(fig, y, renk, x0, x1, **konum) -> None:
    fig.add_trace(go.Scatter(x=[x0, x1], y=[y, y], mode="lines", hoverinfo="skip", showlegend=False,
                             line=dict(color=renk, width=1, dash="dash")), **konum)


def ana_zaman_cizelgesi(df, x_imlec: float | None = None, yukseklik: int = 780) -> go.Figure:
    """4 satırlı, ortak zaman eksenli görev zaman çizelgesi: sıcaklık, radyasyon, bit flip+enerji, alarmlar."""
    n = len(df)
    sl, k = _azalt(n)
    d = df.iloc[sl]
    x = d["zaman_saat"].to_numpy()
    x0, x1 = float(x[0]), float(x[-1])
    fig = make_subplots(rows=4, cols=1, shared_xaxes=True, vertical_spacing=0.05,
                        row_heights=[0.30, 0.24, 0.22, 0.24],
                        specs=[[{"secondary_y": True}], [{"secondary_y": True}],
                               [{"secondary_y": True}], [{"secondary_y": False}]],
                        subplot_titles=("Sıcaklık", "Radyasyon", "Bit flip ve enerji / optik", "Alarm zaman çizelgesi"))
    t = d["T_ic_C"].to_numpy()
    seviye = np.zeros(len(t), int)
    seviye[(t < TH.T_IC_SARI_ALT) | (t > TH.T_IC_SARI_UST)] = 1
    seviye[(t < TH.T_IC_KIRMIZI_ALT) | (t > TH.T_IC_KIRMIZI_UST)] = 2
    for iz in _renk_parcalari(x, t, seviye):
        fig.add_trace(iz, row=1, col=1, secondary_y=False)
    fig.add_trace(go.Scatter(x=x, y=d["T_dis_gor_C"], name="T_dış (sensör)", mode="lines",
                             line=dict(color=styles.MAVI, width=1, dash="dot")), row=1, col=1, secondary_y=True)
    for y, renk in ((TH.T_IC_SARI_ALT, styles.SARI), (TH.T_IC_KIRMIZI_ALT, styles.KIRMIZI),
                    (TH.T_IC_KIRMIZI_UST, styles.KIRMIZI)):
        _yatay(fig, y, renk, x0, x1, row=1, col=1, secondary_y=False)
    fig.add_trace(go.Scatter(x=x, y=d["doz_hizi_msv_sa"], name="Doz hızı [mSv/sa]", mode="lines",
                             line=dict(color=styles.SARI, width=2)), row=2, col=1, secondary_y=False)
    _yatay(fig, TH.DOZ_HIZI_SARI, styles.SARI, x0, x1, row=2, col=1, secondary_y=False)
    _yatay(fig, TH.DOZ_HIZI_KIRMIZI, styles.KIRMIZI, x0, x1, row=2, col=1, secondary_y=False)
    fig.add_trace(go.Scatter(x=x, y=d["doz_30gun_msv"], name="30 gün doz [mSv]", mode="lines",
                             line=dict(color="#9D7BFF", width=2, dash="dot")), row=2, col=1, secondary_y=True)
    lim = TH.BIRIKIMLI_DOZ_LIMIT_MSV
    _yatay(fig, lim, "#9D7BFF", x0, x1, row=2, col=1, secondary_y=True)
    fig.add_trace(go.Scatter(x=x, y=d["bit_flip_dk"], name="Bit flip [1/dk]", mode="lines",
                             line=dict(color=styles.KIRMIZI, width=1.5), fill="tozeroy",
                             fillcolor="rgba(255,0,0,0.12)"), row=3, col=1, secondary_y=False)
    _yatay(fig, TH.BIT_FLIP_SARI, styles.SARI, x0, x1, row=3, col=1, secondary_y=False)
    if d["soc_pct"].notna().any():
        fig.add_trace(go.Scatter(x=x, y=d["soc_pct"], name="Batarya SOC [%]", mode="lines",
                                 line=dict(color=styles.YESIL, width=2)), row=3, col=1, secondary_y=True)
        _yatay(fig, TH.BATARYA_SARI_PCT, styles.SARI, x0, x1, row=3, col=1, secondary_y=True)
    else:
        fig.add_trace(go.Scatter(x=x, y=d["optik_verim"], name="Optik verim [%]", mode="lines",
                                 line=dict(color=styles.MAVI, width=2)), row=3, col=1, secondary_y=True)
    kodlar = [kd for kd in AM.KATALOG if df["aktif_alarmlar"].str.contains(rf"(?:^|;){kd}(?:;|$)", regex=True).any()]
    if kodlar:
        for i, kd in enumerate(kodlar):
            m = _blok_max(df["aktif_alarmlar"].str.contains(rf"(?:^|;){kd}(?:;|$)", regex=True).to_numpy(), k)
            xx = df["zaman_saat"].to_numpy()[::k][: len(m)]
            yy = np.where(m, len(kodlar) - i, np.nan)
            renk = styles.SEVIYE_RENK.get(AM.KATALOG[kd].seviye, styles.GRI)
            fig.add_trace(go.Scatter(x=xx, y=yy, mode="lines", connectgaps=False, showlegend=False,
                                     line=dict(color=renk, width=10), name=kd,
                                     hovertemplate=f"{kd}: {AM.KATALOG[kd].baslik}<extra></extra>"), row=4, col=1)
        fig.update_yaxes(tickmode="array", tickvals=[len(kodlar) - i for i in range(len(kodlar))],
                         ticktext=kodlar, range=[0.3, len(kodlar) + 0.7], row=4, col=1)
    else:
        fig.add_trace(go.Scatter(x=[(x0 + x1) / 2], y=[0], mode="text", text=["Alarm yok — sistem nominal"],
                                 textfont=dict(color=styles.YESIL, size=14), showlegend=False), row=4, col=1)
        fig.update_yaxes(visible=False, range=[-1, 1], row=4, col=1)
    fig.update_yaxes(title_text="T_iç [°C]", row=1, col=1, secondary_y=False)
    fig.update_yaxes(title_text="T_dış [°C]", row=1, col=1, secondary_y=True, showgrid=False)
    fig.update_yaxes(title_text="mSv/sa", type="log", row=2, col=1, secondary_y=False)
    fig.update_yaxes(title_text="mSv", row=2, col=1, secondary_y=True, showgrid=False)
    fig.update_yaxes(title_text="1/dk", row=3, col=1, secondary_y=False)
    fig.update_yaxes(title_text="%", row=3, col=1, secondary_y=True, showgrid=False)
    fig.update_xaxes(title_text="Zaman [sa]", row=4, col=1)
    if x_imlec is not None:
        fig.add_vline(x=x_imlec, line=dict(color="#FFFFFF", width=1, dash="dot"), row="all", col="all")
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(14,22,33,0.55)",
                      height=yukseklik, margin=dict(l=10, r=10, t=50, b=10), hovermode="x unified",
                      legend=dict(orientation="h", y=1.06),
                      font=dict(family="ui-monospace, Menlo, Consolas, monospace", size=12))
    return fig


def gosterge_cok(deger: float, baslik: str, aralik: tuple[float, float],
                 adimlar: list[tuple[float, float, str]], birim: str = "", ondalik: int = 1) -> go.Figure:
    """Renk bantlı gösterge. adimlar: [(başlangıç, bitiş, 'k'|'s'|'y')] (kırmızı/sarı/yeşil)."""
    renk = {"k": _KOYU_KIRMIZI, "s": _KOYU_SARI, "y": _KOYU_YESIL}
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=float(deger), title={"text": baslik, "font": {"size": 14}},
        number={"suffix": f" {birim}".rstrip(), "valueformat": f".{ondalik}f"},
        gauge={"axis": {"range": list(aralik)}, "bar": {"color": "#E6EDF3", "thickness": 0.28},
               "bgcolor": "rgba(0,0,0,0)", "borderwidth": 0,
               "steps": [{"range": [a, b], "color": renk[c]} for a, b, c in adimlar]}))
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", height=190,
                      margin=dict(l=20, r=20, t=50, b=5),
                      font=dict(family="ui-monospace, Menlo, Consolas, monospace"))
    return fig


def gosterge_seti(satir) -> list[go.Figure]:
    """Anlık satırdan 4 gösterge: T_iç, doz hızı, batarya (veya optik verim), 30 günlük doz / limit."""
    t_ic = float(satir["T_ic_C"])
    doz = float(satir["doz_hizi_msv_sa"])
    maks_doz = max(15.0, doz * 1.1)
    g1 = gosterge_cok(t_ic, "İç sıcaklık", (-60, 90),
                      [(-60, TH.T_IC_KIRMIZI_ALT, "k"), (TH.T_IC_KIRMIZI_ALT, TH.T_IC_SARI_ALT, "s"),
                       (TH.T_IC_SARI_ALT, TH.T_IC_SARI_UST, "y"), (TH.T_IC_SARI_UST, TH.T_IC_KIRMIZI_UST, "s"),
                       (TH.T_IC_KIRMIZI_UST, 90, "k")], "°C")
    g2 = gosterge_cok(doz, "Doz hızı", (0, maks_doz),
                      [(0, TH.DOZ_HIZI_SARI, "y"), (TH.DOZ_HIZI_SARI, TH.DOZ_HIZI_KIRMIZI, "s"),
                       (TH.DOZ_HIZI_KIRMIZI, maks_doz, "k")], "mSv/sa", 2)
    soc = satir["soc_pct"]
    if soc == soc:
        g3 = gosterge_cok(float(soc), "Batarya (SOC)", (0, 100),
                          [(0, C.BATARYA_KESME_PCT, "k"), (C.BATARYA_KESME_PCT, TH.BATARYA_SARI_PCT, "s"),
                           (TH.BATARYA_SARI_PCT, 100, "y")], "%")
    else:
        g3 = gosterge_cok(float(satir["optik_verim"]), "Optik verim", (0, 100),
                          [(0, 80, "k"), (80, TH.OPTIK_VERIM_SARI, "s"), (TH.OPTIK_VERIM_SARI, 100, "y")], "%")
    lim = TH.BIRIKIMLI_DOZ_LIMIT_MSV
    g4 = gosterge_cok(float(satir["doz_30gun_msv"]) / lim * 100.0, "30 gün doz / limit", (0, 120),
                      [(0, TH.BIRIKIMLI_DOZ_SARI_ORAN * 100, "y"),
                       (TH.BIRIKIMLI_DOZ_SARI_ORAN * 100, TH.BIRIKIMLI_DOZ_KIRMIZI_ORAN * 100, "s"),
                       (TH.BIRIKIMLI_DOZ_KIRMIZI_ORAN * 100, 120, "k")], "%", 0)
    return [g1, g2, g3, g4]


def kars_isi_haritasi(tablo) -> go.Figure:
    """Senaryo × metrik ısı haritası (her sütun kendi içinde 0-1'e normalize; metin = gerçek değer)."""
    import pandas as pd
    kolonlar = [c for c in ["T_iç min (°C)", "T_iç maks (°C)", "Maks doz hızı (mSv/sa)", "Birikimli doz (mSv)",
                            "Bit flip (adet)", "Min optik verim (%)", "Min batarya (%)", "Isıtıcı enerjisi (kWh)"]
                if c in tablo.columns]
    z, metin = [], []
    sayi = {c: pd.to_numeric(tablo[c], errors="coerce") for c in kolonlar}
    for i in range(len(tablo)):
        zs, ms = [], []
        for c in kolonlar:
            v = sayi[c].iloc[i]
            lo, hi = sayi[c].min(), sayi[c].max()
            zs.append(np.nan if pd.isna(v) else (0.5 if hi == lo else float((v - lo) / (hi - lo))))
            ms.append("—" if pd.isna(v) else f"{v:.3g}")
        z.append(zs)
        metin.append(ms)
    etiket = [f"{r['Senaryo']} · {r['Ad']}" for _, r in tablo.iterrows()]
    fig = go.Figure(go.Heatmap(z=z, x=kolonlar, y=etiket, text=metin, texttemplate="%{text}",
                               colorscale=[[0, "#0b1d33"], [0.5, "#0b6b8a"], [1, "#00E5FF"]], zmin=0, zmax=1,
                               showscale=False, xgap=2, ygap=2, hoverinfo="skip"))
    fig.update_layout(**{**_SABIT, "height": 40 * len(tablo) + 120, "margin": dict(l=10, r=10, t=10, b=10)})
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(side="top")
    return fig


def tornado_grafigi(g, baslik: str = "") -> go.Figure:
    """g: tek (senaryo, metrik) için tornado tablosu (kolonlar: parametre_adi, y_dusuk, y_nom, y_yuksek, etki, birim)."""
    g = g.assign(_mut=g["etki"].abs()).sort_values("_mut", ascending=True)
    nom = float(g["y_nom"].iloc[0])
    birim = str(g["birim"].iloc[0])
    fig = go.Figure()
    fig.add_trace(go.Bar(y=g["parametre_adi"], x=g["y_dusuk"] - nom, orientation="h", name="−%20",
                         marker_color="#4DA3FF", hovertemplate="%{y}: Δ=%{x:.3g}<extra>−%20</extra>"))
    fig.add_trace(go.Bar(y=g["parametre_adi"], x=g["y_yuksek"] - nom, orientation="h", name="+%20",
                         marker_color="#FF9F43", hovertemplate="%{y}: Δ=%{x:.3g}<extra>+%20</extra>"))
    fig.update_layout(**{**_SABIT, "height": 60 + 36 * len(g)}, barmode="overlay",
                      title=f"{baslik} — nominal {nom:.3g} {birim}", xaxis_title=f"nominalden sapma [{birim}]")
    fig.add_vline(x=0, line=dict(color="#FFFFFF", width=1))
    return fig


def kalkan_grafigi(df) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["kalkan_gcm2"], y=df["kum_doz"], name="24 sa doz [mSv]", mode="lines+markers",
                             line=dict(color=styles.SARI, width=3)))
    fig.add_trace(go.Scatter(x=df["kalkan_gcm2"], y=df["kirmizi_sure_sa"], name="Kırmızı alarm süresi [sa]",
                             mode="lines+markers", line=dict(color=styles.KIRMIZI, width=2, dash="dot"), yaxis="y2"))
    fig.add_hline(y=TH.BIRIKIMLI_DOZ_LIMIT_MSV, line=dict(color="#9D7BFF", width=1, dash="dash"),
                  annotation_text="250 mSv")
    fig.update_layout(**{**_SABIT, "height": 340}, title="SPE: kalkan kalınlığının etkisi (ÖĞRETİCİ model)",
                      xaxis_title="Alüminyum eşdeğeri kalkan [g/cm²]", yaxis_title="mSv",
                      yaxis2=dict(overlaying="y", side="right", title="sa", showgrid=False))
    return fig


def histogram_grafigi(x, baslik: str, xetiket: str, cizgiler=None, nbin: int = 30) -> go.Figure:
    fig = go.Figure(go.Histogram(x=np.asarray(x, float), nbinsx=nbin, marker_color="#00E5FF", opacity=0.8))
    for deger, renk, etiket in (cizgiler or []):
        fig.add_vline(x=deger, line=dict(color=renk, width=2, dash="dash"), annotation_text=etiket)
    fig.update_layout(**{**_SABIT, "height": 300}, title=baslik, xaxis_title=xetiket, yaxis_title="koşu sayısı",
                      bargap=0.04)
    return fig


def olasilik_cubuk(df, baslik: str = "Alarm olasılığı [%]") -> go.Figure:
    renk = [styles.SEVIYE_RENK.get(AM.KATALOG[a].seviye, styles.GRI) for a in df["alarm"]]
    fig = go.Figure(go.Bar(x=df["alarm"], y=df["olasilik_pct"], marker_color=renk,
                           text=[f"%{v:.0f}" for v in df["olasilik_pct"]], textposition="outside"))
    fig.update_layout(**{**_SABIT, "height": 280}, title=baslik, yaxis_range=[0, 112], yaxis_title="%")
    return fig


def yakinsama_grafigi(df, kolon: str, baslik: str, yetiket: str) -> go.Figure:
    fig = go.Figure()
    for sid, g in df.groupby("senaryo"):
        fig.add_trace(go.Scatter(x=g["dt_s"], y=g[kolon].clip(lower=1e-9), name=sid, mode="lines+markers"))
    g0 = df[df["senaryo"] == df["senaryo"].iloc[0]].sort_values("dt_s")
    x0, y0 = float(g0["dt_s"].iloc[0]), float(max(g0[kolon].iloc[0], 1e-9))
    xs = np.array(sorted(df["dt_s"].unique()), float)
    fig.add_trace(go.Scatter(x=xs, y=y0 * (xs / x0), name="1. mertebe eğimi", mode="lines",
                             line=dict(color="#FFFFFF", width=1, dash="dash")))
    fig.update_layout(**{**_SABIT, "height": 340}, title=baslik, xaxis_title="Δt [s]", yaxis_title=yetiket,
                      xaxis_type="log", yaxis_type="log")
    return fig


def fdir_gecikme_grafigi(ozet, h: int) -> go.Figure:
    a = ozet[ozet["yontem"] == f"cusum_{h}"].set_index("ariza")
    b = ozet[ozet["yontem"] == "esik"].set_index("ariza")
    adlar = a["ariza_adi"].tolist()
    fig = go.Figure()
    fig.add_trace(go.Bar(x=adlar, y=a["tespit_olasiligi_pct"], name=f"Model tabanlı CUSUM (h={h})",
                         marker_color="#00E5FF"))
    fig.add_trace(go.Bar(x=adlar, y=b.reindex(a.index)["tespit_olasiligi_pct"], name="Yalnızca eşik kontrolü",
                         marker_color="#FF9F43"))
    fig.update_layout(**{**_SABIT, "height": 320}, barmode="group", title="Tespit olasılığı [%] (48 sa içinde)",
                      yaxis_range=[0, 108])
    return fig


def fdir_roc_grafigi(ozet, ariza: str) -> go.Figure:
    g = ozet[(ozet["ariza"] == ariza) & ozet["yontem"].str.startswith("cusum_")].copy()
    g["h"] = g["yontem"].str.replace("cusum_", "").astype(float)
    g = g.sort_values("h")
    fig = go.Figure(go.Scatter(x=g["yanlis_alarm_pct"], y=g["gecikme_medyan_dk"], mode="lines+markers+text",
                               text=[f"h={int(v)}" for v in g["h"]], textposition="top center",
                               line=dict(color="#00E5FF", width=2)))
    fig.update_layout(**{**_SABIT, "height": 320}, title="Çalışma noktası: yanlış alarm ↔ tespit gecikmesi",
                      xaxis_title="Yanlış alarm olasılığı [%] (sağlam, 48 sa)", yaxis_title="Medyan gecikme [dk]")
    return fig


def kesinti_grafigi(df) -> go.Figure:
    fig = go.Figure()
    for y, ad, renk in (("son_deger", "Son değeri tut (mevcut)", "#FF9F43"), ("model", "Model tabanlı tahmin", "#00E5FF")):
        g = df[df["yontem"] == y]
        fig.add_trace(go.Scatter(x=g["sure_dk"], y=g["rmse_K"], name=f"{ad} — RMSE", mode="lines+markers",
                                 line=dict(color=renk, width=3)))
        fig.add_trace(go.Scatter(x=g["sure_dk"], y=g["p95_mutlak_K"], name=f"{ad} — p95", mode="lines",
                                 line=dict(color=renk, width=1, dash="dot")))
    fig.update_layout(**{**_SABIT, "height": 340}, title="Sensör kesintisinde tahmin hatası (gün batımı geçişi)",
                      xaxis_title="Kesinti süresi [dk]", yaxis_title="Hata [K]", xaxis_type="log")
    return fig


def deney_grafigi(r: dict) -> go.Figure:
    d = r["veri"]
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.06, row_heights=[0.72, 0.28],
                        subplot_titles=("Ölçüm ve model uydurması", "Artıklar"))
    fig.add_trace(go.Scatter(x=d["zaman_s"] / 60.0, y=d["T_C"], name="Ölçüm", mode="markers",
                             marker=dict(size=4, color="#8B98A9")), row=1, col=1)
    fig.add_trace(go.Scatter(x=d["zaman_s"] / 60.0, y=r["tahmin"], name="Model", mode="lines",
                             line=dict(color="#00E5FF", width=3)), row=1, col=1)
    fig.add_trace(go.Scatter(x=d["zaman_s"] / 60.0, y=r["kalinti"], name="Artık", mode="markers",
                             marker=dict(size=4, color="#FF9F43"), showlegend=False), row=2, col=1)
    fig.update_yaxes(title_text="T [°C]", row=1, col=1)
    fig.update_yaxes(title_text="model − ölçüm [K]", row=2, col=1)
    fig.update_xaxes(title_text="Zaman [dk]", row=2, col=1)
    fig.update_layout(**{**_SABIT, "height": 480, "margin": dict(l=10, r=10, t=40, b=10)})
    return fig


def deney_cv_grafigi(c: dict, baslik: str) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=c["test_zaman_s"] / 60.0, y=c["test_olcum"], name="Ölçüm (test fazı)", mode="markers",
                             marker=dict(size=4, color="#8B98A9")))
    fig.add_trace(go.Scatter(x=c["test_zaman_s"] / 60.0, y=c["test_tahmin"], name="Bağımsız tahmin", mode="lines",
                             line=dict(color="#2EE59D", width=3)))
    fig.update_layout(**{**_SABIT, "height": 300}, title=baslik, xaxis_title="Zaman [dk]", yaxis_title="T [°C]")
    return fig


def sinif_cubuk(sayilar) -> go.Figure:
    fig = go.Figure(go.Bar(x=list(sayilar.index), y=list(sayilar.values),
                           marker_color=[styles.SINIF_RENK.get(k, styles.GRI) for k in sayilar.index],
                           text=list(sayilar.values), textposition="outside"))
    fig.update_layout(**{**_SABIT, "height": 260}, title="Parametrelerin kaynak sınıfı", yaxis_title="adet")
    return fig


def guc_isi_haritasi(g) -> go.Figure:
    z = g.pivot(index="eA_gercek", columns="T0_C", values="algilama_orani") * 100
    fig = go.Figure(go.Heatmap(z=z.values, x=[f"{c:.0f} C" for c in z.columns], y=[f"{r:g}" for r in z.index],
                               text=[[f"%{v:.0f}" for v in row] for row in z.values], texttemplate="%{text}",
                               colorscale=[[0, "#3a0d12"], [0.5, "#5a4a00"], [1, "#0b6b3a"]], zmin=0, zmax=100,
                               showscale=False, xgap=2, ygap=2))
    fig.update_layout(**{**_SABIT, "height": 300}, title="Işınım bileşeninin yakalanma oranı (dAIC > 10)",
                      xaxis_title="Başlangıç sıcaklığı", yaxis_title="Gerçek eA [m2]")
    return fig


def kalkan_fizik_grafigi(h3: dict) -> go.Figure:
    fig = go.Figure()
    renk = {"2.0": "#FF9F43", "3.0": "#00E5FF", "4.0": "#9D7BFF"}
    for g, v in h3["gamma"].items():
        fig.add_trace(go.Scatter(x=h3["x"], y=v, mode="lines+markers", name=f"CSDA gamma={float(g):g}",
                                 line=dict(color=renk.get(g, "#FFFFFF"), width=2)))
    fig.add_trace(go.Scatter(x=h3["x"], y=h3["ustel_ornek"], mode="lines", name="üstel (öğretici)",
                             line=dict(color="#8B98A9", width=2, dash="dash")))
    fig.update_layout(**{**_SABIT, "height": 340}, title="Kalkan arkası doz çarpanı D(x)/D(0)",
                      xaxis_title="Alüminyum kalınlığı [g/cm2]", yaxis_title="D(x) / D(0)", yaxis_type="log")
    return fig


def isinim_payi_grafigi(h6: list) -> go.Figure:
    fig = go.Figure(go.Bar(x=[f"f_rad = {r['f_rad']:g}" for r in h6], y=[r["t6_soc_son"] for r in h6],
                           marker_color=["#FF9F43", "#00E5FF", "#2EE59D"][: len(h6)],
                           text=[f"%{r['t6_soc_son']:.1f}" for r in h6], textposition="outside"))
    fig.update_layout(**{**_SABIT, "height": 300}, title="T6: gece sonu batarya şarjı",
                      yaxis_title="SOC [%]", yaxis_range=[0, 40])
    return fig


def termos_grafigi(r: dict) -> go.Figure:
    d = r["veri"]
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.06, row_heights=[0.7, 0.3],
                        subplot_titles=("Soğuma eğrisi ve iki model", "Artıklar"))
    sa = d["zaman_s"] / 3600.0
    fig.add_trace(go.Scatter(x=sa, y=d["T_C"], mode="markers", name="Ölçüm", marker=dict(size=3, color="#8B98A9")), row=1, col=1)
    fig.add_trace(go.Scatter(x=sa, y=r["tahmin_dogrusal"], mode="lines", name="Yalnız iletim",
                             line=dict(color="#FF9F43", width=2, dash="dash")), row=1, col=1)
    fig.add_trace(go.Scatter(x=sa, y=r["tahmin_isinimli"], mode="lines", name="İletim + ışınım",
                             line=dict(color="#00E5FF", width=3)), row=1, col=1)
    fig.add_trace(go.Scatter(x=sa, y=r["tahmin_dogrusal"] - d["T_C"], mode="lines", name="Artık (iletim)",
                             line=dict(color="#FF9F43", width=1)), row=2, col=1)
    fig.add_trace(go.Scatter(x=sa, y=r["tahmin_isinimli"] - d["T_C"], mode="lines", name="Artık (iletim + ışınım)",
                             line=dict(color="#00E5FF", width=1)), row=2, col=1)
    fig.update_yaxes(title_text="T [C]", row=1, col=1)
    fig.update_yaxes(title_text="model - ölçüm [K]", row=2, col=1)
    fig.update_xaxes(title_text="Zaman [sa]", row=2, col=1)
    fig.update_layout(**{**_SABIT, "height": 520, "margin": dict(l=10, r=10, t=40, b=10)})
    return fig
