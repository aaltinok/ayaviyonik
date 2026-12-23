"""Sekmeler 3-6 — Hassasiyet, Monte Carlo, Yakınsama, FDIR (önceden hesaplanmış analiz sonuçlarını gösterir)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.analysis import monte_carlo as MC
from src.config import provenance, thresholds as TH
from src.ui import analiz_veri, charts, compat, styles


def _kutu(st, kalin, metin, renk=styles.CAM):
    st.markdown(styles.kutu_html(kalin, metin, renk), unsafe_allow_html=True)


def hassasiyet(st) -> None:
    styles.bolum(st, "HASSASİYET ANALİZİ", "Her parametre nominalin ±%20'si; diğerleri sabit (tek-parametreli, OAT)")
    t = analiz_veri.oku("tornado.csv")
    if t is None:
        return analiz_veri.eksik_mesaj(st)
    etiketler = list(dict.fromkeys(t["etiket"]))
    secim = st.selectbox("Sonuç büyüklüğü", etiketler, key="hass_secim")
    g = t[(t["etiket"] == secim) & (t["etki"].abs() > 0)].copy()
    if g.empty:
        st.info("Bu büyüklük seçilen parametrelere duyarsız.")
    else:
        compat.plotly(st, charts.tornado_grafigi(g, secim), key="tornado")
        g["Kaynak sınıfı"] = g["parametre"].map(provenance.sinif_of)
        g = g.sort_values("sira")
        ust = g.iloc[0]
        _kutu(st, f"En etkili parametre: {ust['parametre_adi']}",
              f"(±%20 → Δ = {ust['etki']:+.3g} {ust['birim']}; kaynak sınıfı: {ust['Kaynak sınıfı']}).",
              styles.SINIF_RENK.get(ust["Kaynak sınıfı"], styles.CAM))
        compat.tablo(st, g[["sira", "parametre_adi", "Kaynak sınıfı", "y_dusuk", "y_nom", "y_yuksek", "etki",
                            "elastikiyet"]].rename(columns={
            "sira": "Sıra", "parametre_adi": "Parametre", "y_dusuk": "−%20", "y_nom": "Nominal",
            "y_yuksek": "+%20", "etki": "Etki (Δ)", "elastikiyet": "Elastikiyet"}))
    ozet = (t[t["etki"].abs() > 0].sort_values("sira").groupby("etiket", sort=False).first().reset_index())
    ozet["Kaynak sınıfı"] = ozet["parametre"].map(provenance.sinif_of)
    styles.bolum(st, "ÖZET: HER SONUCU EN ÇOK BELİRLEYEN PARAMETRE")
    compat.tablo(st, ozet[["etiket", "parametre_adi", "Kaynak sınıfı", "etki", "birim"]].rename(columns={
        "etiket": "Sonuç", "parametre_adi": "En etkili parametre", "etki": "Etki (Δ)", "birim": "Birim"}))
    riskli = ozet[ozet["Kaynak sınıfı"].isin(["KALİBRASYON", "VARSAYIM"])]
    if len(riskli):
        _kutu(st, f"{len(riskli)}/{len(ozet)} sonucun baskın parametresi kalibrasyon veya varsayımdır.",
              "Bu parametreler önce bağımsız ölçümle (ör. kutu deneyi) sınanmalıdır; aksi hâlde sonuçlar yalnızca "
              "varsayımlarımızın bir yansımasıdır.", styles.SARI)
    k = analiz_veri.oku("kalkan.csv")
    if k is not None:
        styles.bolum(st, "KALKAN TARAMASI (SPE)", "ÖĞRETİCİ: SPE dozu exp(−x/X0) ile azalır; gerçek eğri spektrumdan hesaplanmalıdır")
        compat.plotly(st, charts.kalkan_grafigi(k), key="kalkan")
        compat.tablo(st, k.round(3))


def monte_carlo(st) -> None:
    styles.bolum(st, "MONTE CARLO", "A) rastgele tohum (Poisson gerçekleşmesi) · B) parametre belirsizliği")
    ozet = analiz_veri.oku("mc_tohum_ozet.csv")
    ornek = analiz_veri.oku("mc_tohum_ornek.csv")
    param = analiz_veri.oku("mc_parametre.csv")
    if ozet is None or param is None:
        return analiz_veri.eksik_mesaj(st)
    st.markdown("#### A) Aynı parametreler, farklı tohum")
    sid = st.radio("Senaryo", list(ozet["senaryo"]), horizontal=True, key="mc_tohum_sid")
    o = ozet[ozet["senaryo"] == sid].iloc[0]
    compat.plotly(st, charts.histogram_grafigi(
        ornek[sid].dropna(), f"{sid}: toplam bit flip ({int(o['n'])} tohum)", "bit flip sayısı",
        [(o["teorik_ort"], styles.SARI, "teorik ort."), (o["p2_5"], "#8B98A9", "%2,5"), (o["p97_5"], "#8B98A9", "%97,5")]),
        key="mc_tohum_hist")
    c = st.columns(4)
    c[0].metric("Örnek ortalaması", f"{o['ort']:.1f}")
    c[1].metric("Teorik (Σλ·Δt)", f"{o['teorik_ort']:.1f}")
    c[2].metric("Örnek std / teorik √μ", f"{o['std']:.1f} / {o['teorik_std']:.1f}")
    c[3].metric("z (ortalama farkı)", f"{o['z_ort']:+.2f}")
    _kutu(st, "Tek bir gerçekleşme tek başına rapor edilmemelidir.",
          f"%95 aralık: {o['p2_5']:.0f}–{o['p97_5']:.0f}. |z| < 3 olması rastgele sayı üretecinin Poisson beklentisiyle "
          "tutarlı olduğunu gösterir (üreteç doğrulaması).", styles.CAM)

    st.markdown("#### B) Belirsiz parametreler (girdi dağılımlarından çekilen koşular)")
    sid2 = st.selectbox("Senaryo", list(dict.fromkeys(param["senaryo"])), key="mc_param_sid")
    g = param[param["senaryo"] == sid2]
    metrikler = [m for m in ["T_ic_min", "T_ic_max", "T_ic_son", "kum_doz", "doz_30gun_max", "bit_flip_toplam",
                             "optik_min", "soc_son", "t_T4_sa", "t_P1_sa", "t_P2_sa", "t_R4_sa"]
                 if m in g and g[m].notna().sum() > 3 and g[m].nunique() > 1]
    if metrikler:
        m = st.selectbox("Sonuç büyüklüğü", metrikler, key="mc_param_metrik")
        x = g[m].dropna()
        p5, p50, p95 = x.quantile(0.05), x.median(), x.quantile(0.95)
        compat.plotly(st, charts.histogram_grafigi(
            x, f"{sid2}: {m} ({len(x)}/{len(g)} koşu)", m,
            [(p5, "#8B98A9", "p5"), (p50, styles.SARI, "medyan"), (p95, "#8B98A9", "p95")]), key="mc_param_hist")
        st.caption(f"%90 aralık: {p5:.3g} … {p95:.3g}   (medyan {p50:.3g}; n = {len(x)} koşu"
                   + (f" — {len(g) - len(x)} koşuda olay hiç gerçekleşmedi" if len(x) < len(g) else "") + ")")
    ol = MC.alarm_olasiliklari(g)
    if len(ol):
        compat.plotly(st, charts.olasilik_cubuk(ol, f"{sid2}: alarmın en az bir kez görülme olasılığı [%]"), key="mc_olas")
        compat.tablo(st, ol.rename(columns={"senaryo": "Senaryo", "alarm": "Alarm", "olasilik_pct": "Olasılık %",
                                            "t_p5_sa": "İlk görülme p5 [sa]", "t_medyan_sa": "Medyan [sa]",
                                            "t_p95_sa": "p95 [sa]"}).round(1))
    with st.expander("Girdi belirsizlik dağılımları (neden bu değerler?)"):
        sat = []
        for p, (tip, sg) in MC.DAGILIMLAR.items():
            sat.append({"Parametre çarpanı": p, "Dağılım": tip, "σ": round(sg, 3),
                        "Kaynak sınıfı": provenance.sinif_of(p)})
        compat.tablo(st, pd.DataFrame(sat))
        st.caption("Yalnızca baz doz belirsizliği ölçüme dayanır (LND ±10,6 µSv/sa). Diğerleri VARSAYIMDIR; "
                   "sonuç olasılıkları bu varsayımlara koşulludur.")


def yakinsama(st) -> None:
    styles.bolum(st, "ZAMAN ADIMI YAKINSAMASI", "Referans Δt = 15 s; ortak ızgarada karşılaştırma")
    y = analiz_veri.oku("yakinsama.csv")
    if y is None:
        return analiz_veri.eksik_mesaj(st)
    k1, k2 = st.columns(2)
    with k1:
        compat.plotly(st, charts.yakinsama_grafigi(y, "T_hata_maks_K", "İç sıcaklık: en büyük hata", "[K]"), key="yak_T")
    with k2:
        compat.plotly(st, charts.yakinsama_grafigi(y, "doz_hata_bagil_pct", "Birikimli doz: bağıl hata", "[%]"), key="yak_D")
    secili = y[y["dt_s"] == 60]
    _kutu(st, f"Kullanılan Δt = 60 s için en büyük sıcaklık hatası {secili['T_hata_maks_K'].max():.3g} K, "
              f"birikimli doz bağıl hatası %{secili['doz_hata_bagil_pct'].max():.3g}.",
          "Termal adım parçalı-sabit girdi için analitik olduğundan hata yalnızca girdi örneklemesinden gelir. Birikimli "
          "doz sol Riemann toplamıdır (1. mertebe): Δt yarıya inince hata yaklaşık yarıya iner.", styles.YESIL)
    compat.tablo(st, y.round(5).rename(columns={"senaryo": "Senaryo", "dt_s": "Δt [s]", "T_hata_maks_K": "T hata [K]",
                                                 "doz_hata_bagil_pct": "Doz hata [%]", "mertebe_T": "Gözlenen mertebe (T)",
                                                 "mertebe_doz": "Gözlenen mertebe (doz)"}))


def fdir(st) -> None:
    styles.bolum(st, "FDIR — SENSÖR ARIZASI TESPİTİ", "Model tabanlı gözlemci + CUSUM, yalnızca eşik kontrolüyle karşılaştırma")
    o = analiz_veri.oku("fdir_ozet.csv")
    kes = analiz_veri.oku("kesinti_tahmin.csv")
    if o is None:
        return analiz_veri.eksik_mesaj(st)
    ortam = st.radio("Rejim", ["gecis", "aydinlik"], horizontal=True, key="fdir_ortam",
                     format_func=lambda x: {"gecis": "Gün batımı geçişi (sıcaklık değişiyor)",
                                            "aydinlik": "Aydınlık (yaklaşık durağan)"}[x])
    og = o[o["ortam"] == ortam]
    hler = sorted({int(v.split("_")[1]) for v in og["yontem"] if v.startswith("cusum_")})
    h = st.select_slider("CUSUM eşiği h (büyük = daha az yanlış alarm, daha uzun gecikme)", options=hler,
                         value=14 if 14 in hler else hler[len(hler) // 2], key="fdir_h")
    a, b = st.columns(2)
    with a:
        compat.plotly(st, charts.fdir_gecikme_grafigi(og, h), key="fdir_tespit")
    with b:
        ariza = st.selectbox("Arıza türü (çalışma noktası eğrisi)", list(dict.fromkeys(og["ariza"])),
                             format_func=lambda x: og[og["ariza"] == x]["ariza_adi"].iloc[0], key="fdir_ariza")
        compat.plotly(st, charts.fdir_roc_grafigi(og, ariza), key="fdir_roc")
    secim = og[og["yontem"] == f"cusum_{h}"]
    fa = secim["yanlis_alarm_pct"].iloc[0]
    _kutu(st, f"h = {h}: yanlış alarm olasılığı %{fa:.1f} (sağlam sensör, 48 sa); medyan tespit gecikmesi "
              f"{secim['gecikme_medyan_dk'].min():.0f}–{secim['gecikme_medyan_dk'].max():.0f} dk.",
          "Yalnızca eşik kontrolü (mevcut alarm mantığı) bu arızaların büyük kısmını hiç yakalamaz: sensör değeri alarm "
          "sınırlarının içinde kalır.", styles.CAM)
    if ortam == "aydinlik":
        _kutu(st, "Gözlemlenebilirlik sınırı:",
              "Gerçek sıcaklık yaklaşık sabitken 'takılma' arızasında ölçüm ile model arasındaki fark yavaş açılır; "
              "tespit gecikmesi belirgin uzar. Model tabanlı yöntemler de değişen girdiye (uyarıma) ihtiyaç duyar.", styles.SARI)
    compat.tablo(st, og[og["yontem"].isin([f"cusum_{h}", "esik"])][[
        "yontem", "ariza_adi", "tespit_olasiligi_pct", "gecikme_medyan_dk", "gecikme_p90_dk", "yanlis_alarm_pct"]].round(1).rename(
        columns={"yontem": "Yöntem", "ariza_adi": "Arıza", "tespit_olasiligi_pct": "Tespit %",
                 "gecikme_medyan_dk": "Medyan gecikme [dk]", "gecikme_p90_dk": "p90 [dk]", "yanlis_alarm_pct": "Yanlış alarm %"}))
    st.caption("Sensör gürültüsü (0,3 K), yüzey sapması (3 K), R hatası (%5) ve Q dalgalanması VARSAYIMDIR; gerçek sensör "
               "verisiyle yeniden kalibre edilmelidir.")
    if kes is not None:
        styles.bolum(st, "KESİNTİDE 'TAHMİNİ' DEĞER", "Son değeri tutmak ↔ model tabanlı tahmin (gün batımı geçişinde)")
        compat.plotly(st, charts.kesinti_grafigi(kes), key="fdir_kesinti")
        m240 = kes[(kes["sure_dk"] == 240)].set_index("yontem")["rmse_K"]
        if {"model", "son_deger"} <= set(m240.index):
            _kutu(st, f"240 dk kesintide RMSE: model {m240['model']:.1f} K, son-değer {m240['son_deger']:.1f} K.",
                  "Kısa kesintilerde fark küçüktür; sıcaklık hızla değişirken (gün batımı) son değeri tutmak giderek yanıltıcı olur.",
                  styles.CAM)
