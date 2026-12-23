import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.analysis import hipotezler, kutu_deneyi
from src.analysis import monte_carlo as MC
from src.models import shielding
from src.scenarios import executor

KOK = Path(__file__).resolve().parents[2]
ANALIZ = KOK / "data" / "processed" / "analiz"
CIKTI = KOK / "docs" / "sekiller"

RENK = {"mavi": "#1f77b4", "turuncu": "#ff7f0e", "yesil": "#2ca02c", "kirmizi": "#d62728", "mor": "#9467bd", "gri": "#7f7f7f"}
SEVIYE = {"YEŞİL": "#2ca02c", "SARI": "#e6b800", "KIRMIZI": "#d62728", "MAVİ": "#1f77b4"}


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.3, "axes.spines.top": False,
                         "axes.spines.right": False, "figure.dpi": 100, "savefig.dpi": 200})
    return plt


def _damga(fig, sentetik=True):
    if sentetik:
        fig.text(0.99, 0.01, "SENTETİK VERİ / MODEL ÇIKTISI", ha="right", va="bottom", fontsize=8, color="#b00020", alpha=0.8)


def _kaydet(fig, yol: Path, sentetik=True):
    _damga(fig, sentetik)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(yol)
    import matplotlib.pyplot as plt
    plt.close(fig)
    return yol


def _alarm_serit(ax, df):
    kodlar = []
    for a in df["aktif_alarmlar"].unique():
        for k in a.split(";"):
            if k and k not in kodlar:
                kodlar.append(k)
    from src.avionics import alarm_manager as AM
    kodlar.sort(key=lambda k: AM.KATALOG[k].oncelik)
    t = df["zaman_saat"].to_numpy()
    for i, k in enumerate(kodlar):
        aktif = df["aktif_alarmlar"].str.contains(rf"(?:^|;){k}(?:;|$)", regex=True).to_numpy()
        ax.fill_between(t, len(kodlar) - i - 0.35, len(kodlar) - i + 0.35, where=aktif, step="post",
                        color=SEVIYE.get(AM.KATALOG[k].seviye, "#7f7f7f"))
    ax.set_yticks([len(kodlar) - i for i in range(len(kodlar))], kodlar)
    ax.set_ylim(0.4, max(len(kodlar), 1) + 0.6)
    ax.set_xlabel("Zaman [sa]")
    ax.grid(False)


def zaman_cizelgesi(veri, sid, yol):
    plt = _plt()
    r = executor.calistir(sid, veri)
    d = r.df
    fig, ax = plt.subplots(4, 1, figsize=(9, 8.5), sharex=True, gridspec_kw={"height_ratios": [3, 2, 2, 1.6]})
    ax[0].plot(d["zaman_saat"], d["T_ic_C"], color=RENK["kirmizi"], label="iç sıcaklık")
    ax[0].plot(d["zaman_saat"], d["T_dis_gor_C"], color=RENK["mavi"], lw=0.8, ls=":", label="dış (sensör)")
    for y in (0, -10):
        ax[0].axhline(y, color=RENK["gri"], lw=0.7, ls="--")
    ax[0].set_ylabel("Sıcaklık [°C]")
    ax[0].legend(loc="center right", fontsize=8)
    ax[0].set_title(f"{sid}: {r.senaryo['ad']}")
    ax[1].semilogy(d["zaman_saat"], d["doz_hizi_msv_sa"], color=RENK["turuncu"])
    ax[1].axhline(1.0, color=RENK["gri"], lw=0.7, ls="--")
    ax[1].axhline(10.0, color=RENK["kirmizi"], lw=0.7, ls="--")
    ax[1].set_ylabel("Doz hızı [mSv/sa]")
    if d["soc_pct"].notna().any():
        ax[2].plot(d["zaman_saat"], d["soc_pct"], color=RENK["yesil"])
        ax[2].axhline(30, color=RENK["gri"], lw=0.7, ls="--")
        ax[2].axhline(10, color=RENK["kirmizi"], lw=0.7, ls="--")
        ax[2].set_ylabel("Batarya [%]")
    else:
        ax[2].plot(d["zaman_saat"], d["doz_30gun_msv"], color=RENK["mor"])
        ax[2].axhline(125, color=RENK["gri"], lw=0.7, ls="--")
        ax[2].axhline(250, color=RENK["kirmizi"], lw=0.7, ls="--")
        ax[2].set_ylabel("30 gün doz [mSv]")
    _alarm_serit(ax[3], d)
    return _kaydet(fig, yol)


def tornado(yol):
    plt = _plt()
    t = pd.read_csv(ANALIZ / "tornado.csv")
    secim = ["T6: gece sonu batarya SOC", "R2: 24 sa birikimli doz", "T5: en yüksek iç sıcaklık"]
    fig, ax = plt.subplots(1, 3, figsize=(12, 3.8))
    for a, et in zip(ax, secim):
        g = t[(t["etiket"] == et) & (t["etki"].abs() > 0)].copy()
        g = g.reindex(g["etki"].abs().sort_values().index)
        nom = g["y_nom"].iloc[0]
        a.barh(g["parametre_adi"], g["y_dusuk"] - nom, color=RENK["mavi"], label="-%20")
        a.barh(g["parametre_adi"], g["y_yuksek"] - nom, color=RENK["turuncu"], label="+%20")
        a.axvline(0, color="k", lw=0.8)
        a.set_title(f"{et}\nnominal {nom:.3g} {g['birim'].iloc[0]}", fontsize=9)
        a.set_xlabel("nominalden sapma")
    ax[0].legend()
    return _kaydet(fig, yol)


def monte_carlo(yol):
    plt = _plt()
    oz = pd.read_csv(ANALIZ / "mc_tohum_ozet.csv").set_index("senaryo")
    ornek = pd.read_csv(ANALIZ / "mc_tohum_ornek.csv")
    p = pd.read_csv(ANALIZ / "mc_parametre.csv")
    fig, ax = plt.subplots(1, 3, figsize=(12, 3.6))
    ax[0].hist(ornek["R2"].dropna(), bins=25, color=RENK["mavi"], alpha=0.8)
    ax[0].axvline(oz.loc["R2", "teorik_ort"], color=RENK["kirmizi"], label="Poisson beklentisi")
    ax[0].set_title("R2 bit flip, 200 tohum")
    ax[0].set_xlabel("toplam bit flip")
    ax[0].legend(fontsize=8)
    ax[1].hist(p[p["senaryo"] == "R2"]["kum_doz"], bins=25, color=RENK["turuncu"], alpha=0.8)
    ax[1].axvline(250, color=RENK["kirmizi"], label="250 mSv limit")
    ax[1].axvline(125, color=RENK["gri"], ls="--", label="%50")
    ax[1].set_title("R2 24 sa doz, parametre belirsizliği")
    ax[1].set_xlabel("birikimli doz [mSv]")
    ax[1].legend(fontsize=8)
    ax[2].hist(p[p["senaryo"] == "T6"]["soc_son"], bins=25, color=RENK["yesil"], alpha=0.8)
    ax[2].axvline(10, color=RENK["kirmizi"], label="ısıtıcı kilidi")
    ax[2].axvline(30, color=RENK["gri"], ls="--", label="düşük batarya")
    ax[2].set_title("T6 gece sonu şarj")
    ax[2].set_xlabel("SOC [%]")
    ax[2].legend(fontsize=8)
    return _kaydet(fig, yol)


def kalkan(yol):
    plt = _plt()
    xs = np.linspace(0, 25, 60)
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    for g, c in ((2.0, RENK["turuncu"]), (3.0, RENK["mavi"]), (4.0, RENK["mor"])):
        ax.semilogy(xs, [shielding.doz_carpani(x, g) for x in xs], color=c, label=f"CSDA, gamma = {g:g}")
    ax.semilogy(xs, np.exp(-xs / 5.0), color=RENK["gri"], ls="--", label="üstel (öğretici)")
    ax.semilogy([0, 5, 10, 20], [1, 0.165, 0.069, 0.027], "ks", mfc="none",
                label="literatür: BFO, regolit (farklı büyüklük)")
    ax.set_xlabel("kalkan kalınlığı [g/cm2]")
    ax.set_ylabel("D(x) / D(0)")
    ax.legend(fontsize=8)
    ax.set_title("Kalkan arkası göreli doz")
    return _kaydet(fig, yol)


def termos(yol):
    plt = _plt()
    r = kutu_deneyi.fizik_uydur(kutu_deneyi.termos_ornek_veri(), c_aralik=(2200, 2600))
    d = r["veri"]
    sa = d["zaman_s"] / 3600
    fig, ax = plt.subplots(2, 1, figsize=(7.5, 5.5), sharex=True, gridspec_kw={"height_ratios": [3, 1.3]})
    ax[0].plot(sa, d["T_C"], ".", ms=2, color=RENK["gri"], label="ölçüm (sentetik)")
    ax[0].plot(sa, r["tahmin_dogrusal"], "--", color=RENK["turuncu"], label="yalnız iletim")
    ax[0].plot(sa, r["tahmin_isinimli"], color=RENK["mavi"], label="iletim + ışınım")
    ax[0].set_ylabel("T [°C]")
    ax[0].legend()
    ax[0].set_title(f"Termos soğuma eğrisi: AIC farkı = {r['delta_aic']:.0f}")
    ax[1].plot(sa, r["tahmin_dogrusal"] - d["T_C"], color=RENK["turuncu"], lw=0.8, label="iletim")
    ax[1].plot(sa, r["tahmin_isinimli"] - d["T_C"], color=RENK["mavi"], lw=0.8, label="iletim + ışınım")
    ax[1].set_xlabel("Zaman [sa]")
    ax[1].set_ylabel("artık [K]")
    ax[1].legend(fontsize=8)
    return _kaydet(fig, yol)


def fdir(yol):
    plt = _plt()
    f = pd.read_csv(ANALIZ / "fdir_ozet.csv")
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    for a, ortam, bas in zip(ax, ("gecis", "aydinlik"), ("Gün batımı geçişi", "Aydınlık (durağan)")):
        g = f[f["ortam"] == ortam]
        c = g[g["yontem"] == "cusum_14"].set_index("ariza_adi")
        e = g[g["yontem"] == "esik"].set_index("ariza_adi").reindex(c.index)
        x = np.arange(len(c))
        a.bar(x - 0.2, c["gecikme_medyan_dk"], 0.4, color=RENK["mavi"], label="model tabanlı CUSUM")
        a.bar(x + 0.2, e["gecikme_medyan_dk"].fillna(0), 0.4, color=RENK["turuncu"], label="yalnız eşik")
        for i, (v, tp) in enumerate(zip(e["gecikme_medyan_dk"], e["tespit_olasiligi_pct"])):
            if pd.isna(v) or tp == 0:
                a.text(i + 0.2, 3, "yok", ha="center", fontsize=7, color=RENK["turuncu"], rotation=90)
        a.set_xticks(x, c.index, rotation=30, ha="right", fontsize=8)
        a.set_ylabel("medyan tespit gecikmesi [dk]")
        a.set_title(bas)
    ax[0].legend(fontsize=8)
    return _kaydet(fig, yol)


def ay_gunu(veri, yol):
    plt = _plt()
    e = veri["termal"]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.plot(e["yerel_saat_h"], e["T_K"], color=RENK["mavi"], label="model eğrisi (sentetik)")
    ax.axvspan(18, 24, color="#c8c8f0", alpha=0.4)
    ax.axvspan(0, 6, color="#c8c8f0", alpha=0.4, label="gece")
    ax.errorbar([12], [391], yerr=[[6], [6]], fmt="o", color=RENK["kirmizi"], capsize=4, label="yayınlanmış: öğle 385-397 K")
    ax.plot([5.5, 0.0], [95, 101], "s", color=RENK["kirmizi"], label="yayınlanmış: şafak 95 K, gece yarısı 101 K")
    ax.set_xlabel("Ay yerel saati [sa]")
    ax.set_ylabel("Ekvator yüzey sıcaklığı [K]")
    ax.set_xlim(0, 24)
    ax.legend(fontsize=8, loc="upper right")
    ax.set_title("Yüzey sıcaklığı: model ve yayınlanmış değerler")
    return _kaydet(fig, yol)


def isinim_payi(veri, yol):
    plt = _plt()
    k = hipotezler.kanit_oku()["h6"]
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.6))
    f = [r["f_rad"] for r in k]
    ax[0].bar([f"{v:g}" for v in f], [r["t6_soc_son"] for r in k], color=RENK["mavi"])
    ax[0].set_xlabel("ışınım payı f_rad")
    ax[0].set_ylabel("T6 gece sonu şarj [%]")
    ax[1].bar([f"{v:g}" for v in f], [r["t7_t_p2"] for r in k], color=RENK["turuncu"])
    ax[1].set_xlabel("ışınım payı f_rad")
    ax[1].set_ylabel("T7 ısıtıcı kilidi zamanı [sa]")
    return _kaydet(fig, yol)


def guc(yol):
    plt = _plt()
    g = pd.read_csv(ANALIZ / "guc_analizi.csv")
    z = g.pivot(index="eA_gercek", columns="T0_C", values="algilama_orani") * 100
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    im = ax.imshow(z.values, cmap="RdYlGn", vmin=0, vmax=100, origin="lower", aspect="auto")
    ax.set_xticks(range(len(z.columns)), [f"{c:.0f}" for c in z.columns])
    ax.set_yticks(range(len(z.index)), [f"{r:g}" for r in z.index])
    for i in range(z.shape[0]):
        for j in range(z.shape[1]):
            ax.text(j, i, f"%{z.values[i, j]:.0f}", ha="center", va="center", fontsize=8)
    ax.set_xlabel("başlangıç sıcaklığı [°C]")
    ax.set_ylabel("gerçek eA [m2]")
    ax.set_title("Işınımın yakalanma oranı (dAIC > 10)")
    ax.grid(False)
    return _kaydet(fig, yol)


def uret(cikti: Path = CIKTI) -> list[Path]:
    cikti.mkdir(parents=True, exist_ok=True)
    from src.data import preprocessor
    veri = preprocessor.hepsini_isle(yaz=False)
    isler = [
        ("s01_T6_uzun_gece.png", lambda y: zaman_cizelgesi(veri, "T6", y)),
        ("s02_T7_yetersiz_batarya.png", lambda y: zaman_cizelgesi(veri, "T7", y)),
        ("s03_R5_buyuk_patlama.png", lambda y: zaman_cizelgesi(veri, "R5", y)),
        ("s04_hassasiyet.png", tornado),
        ("s05_monte_carlo.png", monte_carlo),
        ("s06_kalkan.png", kalkan),
        ("s07_termos_ornek.png", termos),
        ("s08_fdir.png", fdir),
        ("s09_ay_gunu_sicaklik.png", lambda y: ay_gunu(veri, y)),
        ("s10_isinim_payi.png", lambda y: isinim_payi(veri, y)),
        ("s11_deney_gucu.png", guc),
    ]
    return [fn(cikti / ad) for ad, fn in isler]
