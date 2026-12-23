"""Analiz sonuçlarından (data/processed/analiz/*.csv) Markdown belgeleri üretir:"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.analysis import monte_carlo as MC
from src.config import provenance

KOK = Path(__file__).resolve().parents[2]
ANALIZ = KOK / "data" / "processed" / "analiz"


def _md(df: pd.DataFrame, ondalik: int = 3) -> str:
    sat = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    for r in df.itertuples(index=False):
        hucre = []
        for v in r:
            hucre.append("—" if (isinstance(v, float) and pd.isna(v)) else
                         (f"{v:.{ondalik}g}" if isinstance(v, float) else str(v)))
        sat.append("| " + " | ".join(hucre) + " |")
    return "\n".join(sat)


def _oku(ad: str):
    y = ANALIZ / ad
    return pd.read_csv(y) if y.exists() else None


def analiz_sonuclari() -> str:
    s = ["# Analiz sonuçları (otomatik üretildi)", "",
         "> `python run_analysis.py` çıktılarından üretilir; elle düzenlemeyin. **Girdi verisi sentetikse sonuçlar "
         "gerçek ölçüm değil, model varsayımlarının sonucudur.** Girdi belirsizlik dağılımlarının çoğu VARSAYIMDIR.", ""]
    t = _oku("tornado.csv")
    if t is not None:
        s += ["## 1. Hassasiyet (her parametre ±%20)", ""]
        sat = []
        for et, g in t[t["etki"].abs() > 0].groupby("etiket", sort=False):
            g = g.sort_values("sira").head(3)
            sat.append({"Sonuç": et, "Nominal": g["y_nom"].iloc[0], "Birim": g["birim"].iloc[0],
                        "1. parametre": f"{g['parametre_adi'].iloc[0]} ({g['etki'].iloc[0]:+.3g}) [{provenance.sinif_of(g['parametre'].iloc[0])}]",
                        "2.": f"{g['parametre_adi'].iloc[1]} ({g['etki'].iloc[1]:+.3g})" if len(g) > 1 else "—",
                        "3.": f"{g['parametre_adi'].iloc[2]} ({g['etki'].iloc[2]:+.3g})" if len(g) > 2 else "—"})
        s += [_md(pd.DataFrame(sat)), "",
              "Parantez içi sayı, parametre −%20 → +%20 giderken sonuçtaki değişimdir (sonucun biriminde). "
              "Köşeli parantez parametrenin kaynak sınıfıdır.", ""]
    k = _oku("kalkan.csv")
    if k is not None:
        s += ["## 2. Kalkan taraması (SPE, öğretici model)", "", _md(k), ""]
    o = _oku("mc_tohum_ozet.csv")
    if o is not None:
        s += ["## 3. Monte Carlo A — rastgele tohum (bit flip)", "", _md(o), "",
              "`z_ort`: örnek ortalamasının Poisson beklentisinden sapması (standart hata biriminde). |z| < 3 beklenir.", ""]
    p = _oku("mc_parametre.csv")
    if p is not None:
        n = int(p.groupby("senaryo").size().min())
        s += [f"## 4. Monte Carlo B — parametre belirsizliği (senaryo başına ≥ {n} koşu)", "",
              "### Alarm görülme olasılıkları", "", _md(MC.alarm_olasiliklari(p).round(1)), "",
              "### Çıktı dağılımları (p5 / medyan / p95)", "",
              _md(MC.metrik_ozeti(p, ["T_ic_min", "T_ic_max", "kum_doz", "bit_flip_toplam", "optik_min", "soc_son",
                                      "t_P2_sa", "t_T4_sa", "t_R4_sa"]).round(2)), "",
              "Olasılıklar, `src/analysis/monte_carlo.py → DAGILIMLAR` içindeki girdi dağılımlarına KOŞULLUDUR "
              "(yalnızca baz doz belirsizliği ölçüme dayanır).", ""]
    y = _oku("yakinsama.csv")
    if y is not None:
        s += ["## 5. Zaman adımı yakınsaması (referans Δt = 15 s)", "", _md(y, 4), ""]
    f = _oku("fdir_ozet.csv")
    if f is not None:
        s += ["## 6. FDIR performansı (sensör arızası tespiti)", ""]
        for ortam, g in f.groupby("ortam"):
            g = g[g["yontem"].isin(["cusum_14", "esik"])][["yontem", "ariza_adi", "tespit_olasiligi_pct",
                                                           "gecikme_medyan_dk", "gecikme_p90_dk", "yanlis_alarm_pct"]]
            s += [f"### Rejim: {ortam}", "", _md(g.round(1)), ""]
    kes = _oku("kesinti_tahmin.csv")
    if kes is not None:
        s += ["## 7. Kesinti (dropout) tahmin hatası", "", _md(kes.round(2)), ""]
    return "\n".join(s)


def uret() -> list[Path]:
    docs = KOK / "docs"
    docs.mkdir(exist_ok=True)
    yollar = []
    from src.analysis import hipotezler
    k = hipotezler.kanit_oku() or {}
    (docs / "HIPOTEZLER.md").write_text(hipotezler.markdown(k), encoding="utf-8")
    yollar.append(docs / "HIPOTEZLER.md")
    from src.analysis import literatur
    from src.data import preprocessor
    (docs / "LITERATUR_KARSILASTIRMASI.md").write_text(
        literatur.markdown(literatur.tablo(preprocessor.hepsini_isle(yaz=False))), encoding="utf-8")
    yollar.append(docs / "LITERATUR_KARSILASTIRMASI.md")
    (docs / "ANALIZ_SONUCLARI.md").write_text(analiz_sonuclari(), encoding="utf-8")
    yollar.append(docs / "ANALIZ_SONUCLARI.md")
    s = ["# Parametre kaynak tablosu (otomatik üretildi)", "",
         "Sınıflar: **ÖLÇÜM** (yayımlanmış ölçüm) · **LİTERATÜR** · **KALİBRASYON** (hedefe oturtuldu, bağımsız doğrulanmadı) · "
         "**VARSAYIM** · **SENTETİK** (gerçek veri yokken yedek).", "",
         provenance.markdown(), "",
         "Durum = DOĞRULANDI: kaynak bu çalışmada kontrol edildi; DOĞRULANMADI: kullanmadan önce kaynağı kontrol edin.", ""]
    (docs / "PARAMETRE_TABLOSU.md").write_text("\n".join(s), encoding="utf-8")
    yollar.append(docs / "PARAMETRE_TABLOSU.md")
    return yollar
