import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.models import shielding
from src.ui import styles

OYNAT = dict(label="Oynat", method="animate",
             args=[None, dict(frame=dict(duration=60, redraw=True), fromcurrent=True, transition=dict(duration=0))])
DURAKLAT = dict(label="Duraklat", method="animate",
                args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate", transition=dict(duration=0))])


def _kontroller(adlar, etiketler, on_ek="") -> tuple[list, list]:
    menu = [dict(type="buttons", showactive=False, x=0.02, y=-0.08, xanchor="left", yanchor="top",
                 direction="left", buttons=[OYNAT, DURAKLAT])]
    surgu = [dict(active=0, x=0.2, y=-0.04, len=0.78, xanchor="left", yanchor="top",
                  currentvalue=dict(prefix=on_ek, font=dict(size=12)),
                  steps=[dict(method="animate", label=e,
                              args=[[a], dict(mode="immediate", frame=dict(duration=0, redraw=True),
                                              transition=dict(duration=0))]) for a, e in zip(adlar, etiketler)])]
    return menu, surgu


def _tema(fig, yukseklik):
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(14,22,33,0.55)",
                      height=yukseklik, margin=dict(l=10, r=10, t=50, b=90), showlegend=False,
                      font=dict(family="ui-monospace, Menlo, Consolas, monospace", size=12))


def ay_gunu(egri, kare: int = 120) -> go.Figure:
    """Ay'ı kuzey kutbundan görün: Ay döner, araç gündüz ve geceyi yaşar; sağda yüzey sıcaklığı eğrisi."""
    lh = egri["yerel_saat_h"].to_numpy()
    sic = egri["T_K"].to_numpy()
    ac = np.linspace(0, 2 * np.pi, 181)
    yari = np.linspace(np.pi / 2, 3 * np.pi / 2, 91)
    fig = make_subplots(rows=1, cols=2, column_widths=[0.46, 0.54], horizontal_spacing=0.08,
                        subplot_titles=("Ay (kuzey kutbundan) ve araç", "Yüzey sıcaklığı ve yerel saat"))
    fig.add_trace(go.Scatter(x=np.cos(ac), y=np.sin(ac), fill="toself", mode="lines",
                             line=dict(color="#555", width=1), fillcolor="rgba(25,30,40,1)", hoverinfo="skip"), row=1, col=1)
    fig.add_trace(go.Scatter(x=np.cos(yari), y=np.sin(yari), fill="toself", mode="lines",
                             line=dict(color="#FFD700", width=1), fillcolor="rgba(255,215,0,0.45)", hoverinfo="skip"), row=1, col=1)
    fig.add_trace(go.Scatter(x=[-1.25, -1.05], y=[0, 0], mode="lines+text", text=["Güneş", ""],
                             textposition="top left", line=dict(color="#FFD700", width=3), hoverinfo="skip"), row=1, col=1)
    fig.add_trace(go.Scatter(x=lh, y=sic, mode="lines", line=dict(color="#00E5FF", width=2), hoverinfo="skip"), row=1, col=2)
    for x0, x1 in ((18, 24), (0, 6)):
        fig.add_vrect(x0=x0, x1=x1, fillcolor="rgba(80,80,160,0.18)", line_width=0, row=1, col=2)
    fig.add_trace(go.Scatter(x=[1.0], y=[0.0], mode="markers", hoverinfo="skip",
                             marker=dict(size=18, symbol="diamond", color=[300], colorscale="Inferno", cmin=90, cmax=400,
                                         line=dict(color="white", width=1))), row=1, col=1)
    fig.add_trace(go.Scatter(x=[0.0], y=[-1.22], mode="text", text=[""], textfont=dict(size=13)), row=1, col=1)
    fig.add_trace(go.Scatter(x=[12], y=[300], mode="markers", marker=dict(size=12, color="white")), row=1, col=2)
    adlar, kareler = [], []
    for k in range(kare):
        teta = np.pi + 2 * np.pi * k / kare
        saat = (12.0 + (teta - np.pi) * 24 / (2 * np.pi)) % 24.0
        t = float(np.interp(saat, np.concatenate([lh, [24.0]]), np.concatenate([sic, [sic[0]]])))
        gece = saat >= 18 or saat < 6
        etiket = f"yerel saat {saat:04.1f}   T = {t:.0f} K ({t - 273.15:.0f} C)   {'GECE' if gece else 'gündüz'}"
        adlar.append(str(k))
        kareler.append(go.Frame(name=str(k), traces=[4, 5, 6], data=[
            go.Scatter(x=[np.cos(teta)], y=[np.sin(teta)], marker=dict(color=[t])),
            go.Scatter(x=[0.0], y=[-1.22], text=[etiket]),
            go.Scatter(x=[saat], y=[t])]))
    fig.frames = kareler
    fig.update_xaxes(visible=False, range=[-1.4, 1.4], scaleanchor="y", scaleratio=1, row=1, col=1)
    fig.update_yaxes(visible=False, range=[-1.4, 1.4], row=1, col=1)
    fig.update_xaxes(title_text="Yerel saat [ay saati]", range=[0, 24], row=1, col=2)
    fig.update_yaxes(title_text="Yüzey sıcaklığı [K]", row=1, col=2)
    menu, surgu = _kontroller(adlar, [f"{(12 + (k / kare) * 24) % 24:04.1f}" for k in range(kare)], "yerel saat: ")
    fig.update_layout(updatemenus=menu, sliders=surgu)
    _tema(fig, 520)
    return fig


def proton_yagmuru(kalinlik: float, gamma: float = 3.0, n: int = 140, kare: int = 70, tohum: int = 4) -> go.Figure:
    """Alüminyum kalkana çarpan SPE protonları: menzili kalınlıktan kısa olanlar kalkanda durur."""
    rng = np.random.default_rng(tohum)
    emin, emax = 10.0, 1000.0
    u = rng.random(n)
    e = (emin ** (1 - gamma) + u * (emax ** (1 - gamma) - emin ** (1 - gamma))) ** (1 / (1 - gamma))
    y = rng.uniform(0.06, 0.94, n)
    r = shielding.menzil(e, "al")
    x0, x1 = -2.0, kalinlik + 2.0
    gecikme = rng.uniform(0, kare * 0.45, n)
    hiz = (x1 - x0) / (kare * 0.55)
    durma = np.where(r < kalinlik, r, np.inf)

    def konum(k):
        h = x0 + hiz * np.clip(k - gecikme, 0, None)
        gorunur = k > gecikme
        xp = np.minimum(h, durma)
        return np.where(gorunur, xp, np.nan), h

    def renk(xp):
        ic = np.clip(xp, 0, kalinlik)
        return np.log10(np.maximum(np.where(xp <= 0, e, shielding.cikis_enerjisi(e, ic, "al")), 1.0))

    fig = make_subplots(rows=1, cols=2, column_widths=[0.62, 0.38], horizontal_spacing=0.08,
                        subplot_titles=("Protonlar kalkandan geçerken", "Kalkan arkası doz çarpanı"))
    xp0, _ = konum(0)
    fig.add_trace(go.Scatter(x=xp0, y=y, mode="markers", hoverinfo="skip",
                             marker=dict(size=6, color=renk(np.zeros(n)), colorscale="Turbo", cmin=1, cmax=3)), row=1, col=1)
    fig.add_trace(go.Scatter(x=[x1 - 0.2], y=[1.04], mode="text", text=[""], textposition="middle left",
                             textfont=dict(size=13)), row=1, col=1)
    if kalinlik > 0:
        fig.add_shape(type="rect", x0=0, x1=kalinlik, y0=0, y1=1, fillcolor="rgba(0,229,255,0.18)",
                      line=dict(color="#00E5FF", width=1), row=1, col=1)
    xs = np.linspace(0, max(kalinlik, 10.0) * 1.5, 40)
    for g, c in ((2.0, "#FF9F43"), (3.0, "#00E5FF"), (4.0, "#9D7BFF")):
        fig.add_trace(go.Scatter(x=xs, y=[shielding.doz_carpani(v, g) for v in xs], mode="lines",
                                 line=dict(color=c, width=2), name=f"gamma={g:g}"), row=1, col=2)
    fig.add_trace(go.Scatter(x=[kalinlik], y=[shielding.doz_carpani(kalinlik, gamma)], mode="markers",
                             marker=dict(size=12, color="white")), row=1, col=2)
    adlar, kareler = [], []
    for k in range(kare):
        xp, _ = konum(k)
        gecen = int(np.sum(np.isfinite(xp) & (xp >= kalinlik) & ~np.isfinite(durma)))
        durdu = int(np.sum(np.isfinite(xp) & np.isfinite(durma) & (xp >= durma)))
        adlar.append(str(k))
        kareler.append(go.Frame(name=str(k), traces=[0, 1], data=[
            go.Scatter(x=xp, y=y, marker=dict(color=renk(np.nan_to_num(xp, nan=0.0)))),
            go.Scatter(x=[x1 - 0.2], y=[1.04], text=[f"kalkanda durdu: {durdu}   geçti: {gecen}"])]))
    fig.frames = kareler
    fig.update_xaxes(title_text="Derinlik [g/cm2 alüminyum]", range=[x0, x1], row=1, col=1)
    fig.update_yaxes(visible=False, range=[0, 1.1], row=1, col=1)
    fig.update_xaxes(title_text="Kalkan kalınlığı [g/cm2]", row=1, col=2)
    fig.update_yaxes(title_text="D(x) / D(0)", type="log", row=1, col=2)
    menu, surgu = _kontroller(adlar, [f"{k}" for k in range(kare)], "kare: ")
    fig.update_layout(updatemenus=menu, sliders=surgu)
    _tema(fig, 480)
    return fig


def gorev_oynatici(df, kare: int = 90, nokta: int = 500) -> go.Figure:
    """Seçili senaryonun zaman çizelgesi adım adım çizilir; üstte anlık alarm."""
    n = len(df)
    adim = max(1, n // nokta)
    d = df.iloc[::adim].reset_index(drop=True)
    x = d["zaman_saat"].to_numpy()
    soc_var = d["soc_pct"].notna().any()
    seri = [("T_ic_C", "T_iç [C]", styles.YESIL, 1), ("T_dis_gor_C", "T_dış [C]", styles.MAVI, 1),
            ("doz_hizi_msv_sa", "Doz hızı [mSv/sa]", styles.SARI, 2),
            ("soc_pct" if soc_var else "optik_verim", "Batarya [%]" if soc_var else "Optik verim [%]", "#FF9F43", 3)]
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.06, row_heights=[0.4, 0.3, 0.3])
    for kol, ad, renk, satir in seri:
        fig.add_trace(go.Scatter(x=x[:2], y=d[kol].to_numpy()[:2], mode="lines", name=ad,
                                 line=dict(color=renk, width=2)), row=satir, col=1)
    fig.update_yaxes(title_text="C", row=1, col=1)
    fig.update_yaxes(title_text="mSv/sa", type="log", row=2, col=1)
    fig.update_yaxes(title_text="%", row=3, col=1)
    fig.update_xaxes(range=[float(x[0]), float(x[-1])], title_text="Zaman [sa]", row=3, col=1)
    fig.update_yaxes(range=[float(d["T_ic_C"].min() - 10), float(d["T_dis_gor_C"].max() + 10)], row=1, col=1)
    adlar, kareler = [], []
    for k in range(kare):
        j = max(2, int((k + 1) / kare * len(d)))
        son = d.iloc[j - 1]
        renk = styles.SEVIYE_RENK.get(str(son["alarm_seviye"]), "#FFFFFF")
        kareler.append(go.Frame(name=str(k), traces=[0, 1, 2, 3], data=[
            go.Scatter(x=x[:j], y=d[kol].to_numpy()[:j]) for kol, *_ in seri],
            layout=go.Layout(annotations=[dict(xref="paper", yref="paper", x=0.5, y=1.07, showarrow=False,
                                               text=f"T+{son['zaman_saat']:.1f} sa   alarm: {son['alarm']}",
                                               font=dict(size=15, color=renk))])))
        adlar.append(str(k))
    fig.frames = kareler
    menu, surgu = _kontroller(adlar, [f"{x[min(len(x) - 1, int((k + 1) / kare * len(x)))]:.0f} sa" for k in range(kare)], "görev: ")
    fig.update_layout(updatemenus=menu, sliders=surgu)
    _tema(fig, 640)
    fig.update_layout(showlegend=True, legend=dict(orientation="h", y=1.14))
    return fig
