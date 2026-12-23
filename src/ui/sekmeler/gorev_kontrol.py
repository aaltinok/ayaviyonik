"""Sekme 1 — Görev kontrol: tek bakışta durum, göstergeler, zaman çizelgesi ve alt sistem panelleri."""
from __future__ import annotations

import math

from src.avionics import alarm_manager as AM
from src.config import constants as C
from src.config import thresholds as TH
from src.scenarios import executor
from src.ui import charts, compat, layout, styles
from src.ui.panels import environment_panel, power_panel, radiation_panel, status_panel, thermal_panel

ALT_SISTEM = {"TERMAL": {"T4", "T5", "T6", "T2"},
              "RADYASYON": {"R2", "R2U", "R3", "R4", "R4U", "E1", "E2"},
              "GÜÇ": {"P1", "P2"}, "ÇEVRE": {"C1", "C2"}, "SENSÖR": {"S1"}}


def gorev_saati(t_s: float) -> str:
    t = int(round(t_s))
    return f"T+{t // 3600:03d}:{(t % 3600) // 60:02d}:{t % 60:02d}"


def _sicaklik_renk(t: float) -> str:
    if t < TH.T_IC_KIRMIZI_ALT or t > TH.T_IC_KIRMIZI_UST:
        return styles.KIRMIZI
    if t < TH.T_IC_SARI_ALT or t > TH.T_IC_SARI_UST:
        return styles.SARI
    return styles.YESIL


def _seviye_renk(aktif: list[str], kodlar: set[str], varsayilan: str) -> str:
    ilgili = [k for k in aktif if k in kodlar]
    if not ilgili:
        return varsayilan
    return styles.SEVIYE_RENK[AM.seviye_etiketi(ilgili)]


def kpi_kartlari(df, i: int, aktif: list[str]) -> str:
    s = df.iloc[i]
    onceki = df["T_ic_C"].iloc[max(i - 60, 0)]
    kartlar = [
        styles.kpi_html("İç sıcaklık", f"{s['T_ic_C']:.1f}", "°C", f"{s['T_ic_C'] - onceki:+.1f} °C / sa",
                        _sicaklik_renk(s["T_ic_C"])),
        styles.kpi_html("Dış sıcaklık" + ("" if s["sensor"] == "OK" else f" · {s['sensor']}"),
                        f"{s['T_dis_gor_C']:.0f}", "°C",
                        "sensör normal" if s["sensor"] == "OK" else f"gerçek {s['T_dis_C']:.0f} °C",
                        styles.MAVI if s["sensor"] == "OK" else styles.SARI),
        styles.kpi_html("Doz hızı", f"{s['doz_hizi_msv_sa']:.2f}", "mSv/sa",
                        f"30 gün: {s['doz_30gun_msv']:.1f} mSv",
                        _seviye_renk(aktif, {"R2", "R2U", "R4", "R4U"}, styles.YESIL)),
        styles.kpi_html("Bit flip", f"{s['bit_flip_dk']:.1f}", "/dk", f"toplam {int(df['bit_flip'].iloc[: i + 1].sum())}",
                        _seviye_renk(aktif, {"R3"}, styles.YESIL)),
        styles.kpi_html("Elektronik TID", f"{s['tid_krad']:.4f}", "krad(Si)",
                        f"tolerans %{s['tid_krad'] / C.TID_TOLERANS_KRAD * 100:.3f}",
                        _seviye_renk(aktif, {"E1", "E2"}, styles.YESIL)),
    ]
    if s["soc_pct"] == s["soc_pct"]:
        ort = float(df["Q_isitici_W"].iloc[max(i - 59, 0): i + 1].mean())
        kartlar.append(styles.kpi_html("Batarya", f"{s['soc_pct']:.1f}", "%", f"ısıtıcı ort. {ort:.0f} W",
                                       _seviye_renk(aktif, {"P1", "P2"}, styles.YESIL)))
    else:
        kartlar.append(styles.kpi_html("Optik verim", f"{s['optik_verim']:.1f}", "%", f"toz {s['toz_aki']:.2f} /cm²/s",
                                       _seviye_renk(aktif, {"C2"}, styles.YESIL)))
    ast = "takip yok" if (isinstance(s["asteroit_km"], float) and math.isnan(s["asteroit_km"])) else f"{s['asteroit_km']:,.0f} km"
    kartlar.append(styles.kpi_html("Asteroit", ast, "", "gözlem modu önerilir" if s["gozlem_onerisi"] else "—",
                                   _seviye_renk(aktif, {"C1"}, styles.GRI)))
    return styles.kpi_izgara_html(kartlar)


def goster(st, sonuc: executor.SimSonuc, veri: dict, anahtar: str) -> None:
    df = sonuc.df
    sure = float(df["zaman_saat"].iloc[-1])
    varsayilan = float(df["zaman_saat"].iat[executor.en_yuksek_alarm_indeksi(sonuc)]) \
        if hasattr(executor, "en_yuksek_alarm_indeksi") else sure
    imlec = st.slider("Görev saati [sa] — imleci kaydırarak anı seçin", 0.0, sure, min(max(varsayilan, 0.0), sure),
                      step=C.DT / 3600.0, key=f"imlec_{anahtar}")
    i = int(min(max(round(imlec * 3600 / C.DT), 0), len(df) - 1))
    aktif = [k for k in df["aktif_alarmlar"].iat[i].split(";") if k]

    kaynaklar = veri["sentetik"]
    rozetler = [("SENTETİK VERİ" if any(kaynaklar.values()) else "GERÇEK VERİ",
                 styles.SARI if any(kaynaklar.values()) else styles.YESIL),
                (f"ortam: {sonuc.senaryo['ortam']}", styles.MAVI), (f"Δt = {sonuc.meta['dt_s']:.0f} s", styles.GRI),
                ("lumped model", styles.GRI)]
    st.markdown(styles.hero_html("AY AVİYONİK GÖREV KONTROL", f"{sonuc.senaryo_id} — {sonuc.senaryo['ad']}",
                                 gorev_saati(df["zaman_s"].iat[i]), rozetler), unsafe_allow_html=True)

    durumlar = [(ad, AM.seviye_etiketi([k for k in aktif if k in kodlar])) for ad, kodlar in ALT_SISTEM.items()]
    st.markdown(styles.led_serit_html(durumlar), unsafe_allow_html=True)
    status_panel.banner(st, aktif)
    st.markdown(kpi_kartlari(df, i, aktif), unsafe_allow_html=True)

    for kol, fig, k in zip(st.columns(4), charts.gosterge_seti(df.iloc[i]), ("g1", "g2", "g3", "g4")):
        with kol:
            compat.plotly(st, fig, key=f"{k}_{anahtar}")

    styles.bolum(st, "GÖREV ZAMAN ÇİZELGESİ", "Sıcaklık · radyasyon · bit flip/enerji · alarm geçmişi (noktalı çizgi = seçili an)")
    compat.plotly(st, charts.ana_zaman_cizelgesi(df, float(df["zaman_saat"].iat[i])), key=f"ana_{anahtar}")

    with st.expander("Alt sistem panelleri (plan düzeni: termal · radyasyon · çevresel tehditler)", expanded=False):
        kol_termal, kol_rad, kol_cevre = layout.ana_sutunlar(st)
        with kol_termal:
            thermal_panel.goster(st, df, i)
            power_panel.goster(st, df, i)
        with kol_rad:
            radiation_panel.goster(st, df, i, veri["let"])
        with kol_cevre:
            environment_panel.goster(st, df, i, sonuc.meta.get("asteroit"))

    styles.bolum(st, "OLAY GÜNLÜĞÜ (KARA KUTU)", "Seçili ana kadar kaydedilen olaylar; en yeni üstte")
    olaylar = sonuc.olaylar
    olaylar = olaylar[olaylar["t_s"] <= df["zaman_s"].iat[i]]
    turler = sorted(olaylar["tur"].unique())
    secili = st.multiselect("Olay türü filtresi", turler, default=[t for t in turler if t != "BİT FLİP"],
                            key=f"tur_{anahtar}")
    compat.tablo(st, olaylar[olaylar["tur"].isin(secili)].iloc[::-1][["zaman", "tur", "seviye", "aciklama"]], height=260)
    status_panel.onerilen_eylem(st, aktif)
