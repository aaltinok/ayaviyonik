"""Sekmeler 7-9 — Deney doğrulama, Parametre kaynakları, Bilimsel durum / yöntem."""
from __future__ import annotations

import pandas as pd

from src.analysis import kutu_deneyi as K
from src.avionics import alarm_manager as AM
from src.config import constants as C
from src.config import provenance, thresholds as TH
from src.ui import analiz_veri, charts, compat, styles


def _kutu(st, kalin, metin, renk=styles.CAM):
    st.markdown(styles.kutu_html(kalin, metin, renk), unsafe_allow_html=True)


def deney(st) -> None:
    styles.bolum(st, "FİZİKSEL DOĞRULAMA — KUTU DENEYİ", "Yalıtımlı kutu + ısıtıcı + sıcaklık sensörü → R·C ölçümü ve çapraz doğrulama")
    _kutu(st, "Amaç:", "Modelin termal çekirdeği (birinci mertebe, C·dT/dt = P + (T_amb − T)/R) gerçek bir deneyle sınanır. "
          "R en yüksek duyarlılığa sahip KALİBRE parametredir; deneyle ölçülmeden sonuçlar savunulamaz.", styles.CAM)
    tur = st.radio("Deney türü", ["Termos: ışınım ve iletim ayrışımı (H1)", "Isıtıcılı blok: R ve C"],
                   horizontal=True, key="deney_tur")
    if tur.startswith("Termos"):
        return _termos(st)
    kaynak = st.radio("Veri", ["Örnek (SENTETİK) veri", "CSV yükle"], horizontal=True, key="deney_kaynak")
    df, sentetik = None, False
    if kaynak.startswith("Örnek"):
        df, sentetik = K.ornek_veri_uret(), True
        _kutu(st, "SENTETİK ÖRNEK — gerçek deney DEĞİLDİR.",
              "Bilinen R=2.0 K/W ve C=600 J/K ile üretilip gürültü eklendi; yalnızca analiz hattının doğru çalıştığını göstermek içindir.",
              styles.SARI)
    else:
        yuk = st.file_uploader("Deney verisi (CSV: zaman_s, T_C, P_W [, T_amb_C])", type=["csv"], key="deney_csv")
        if yuk is not None:
            try:
                df = pd.read_csv(yuk)
            except Exception as e:
                st.error(f"CSV okunamadı: {e}")
        else:
            st.info("Bir CSV yükleyin. Şablon için aşağıdaki düğmeyi kullanın.")
    st.download_button("CSV şablonu / örnek indir", K.ornek_veri_uret().to_csv(index=False).encode("utf-8"),
                       "kutu_deneyi_sablon.csv", "text/csv", key="deney_sablon")
    if df is not None:
        try:
            r = K.uydur(df)
        except ValueError as e:
            st.error(str(e))
        else:
            kart = [styles.kpi_html("Yalıtım direnci R", f"{r['R']:.3f}", "K/W", f"± {r['R_sd']:.3f} (1σ)", styles.CAM),
                    styles.kpi_html("Isıl kapasite C", f"{r['C']:.0f}", "J/K", f"± {r['C_sd']:.0f} (1σ)", styles.MOR),
                    styles.kpi_html("Zaman sabiti τ = R·C", f"{r['tau_s'] / 60:.1f}", "dk", f"± {r['tau_sd'] / 60:.2f}", styles.YESIL),
                    styles.kpi_html("RMSE", f"{r['rmse']:.3f}", "K", f"R² = {r['r2']:.4f}", styles.MAVI),
                    styles.kpi_html("Ölçüm sayısı", f"{r['n']}", "", "uydurma", styles.GRI)]
            st.markdown(styles.kpi_izgara_html(kart), unsafe_allow_html=True)
            compat.plotly(st, charts.deney_grafigi(r), key="deney_fit")
            try:
                cv = K.capraz_dogrulama(df)
            except ValueError as e:
                cv = {}
                st.warning(str(e))
            if cv:
                styles.bolum(st, "ÇAPRAZ DOĞRULAMA", "Bir fazdan öğren → görmediği fazı tahmin et (bağımsız sınama)")
                kol = st.columns(len(cv))
                for k, (ad, c) in zip(kol, cv.items()):
                    with k:
                        compat.plotly(st, charts.deney_cv_grafigi(c, ad.replace("_", " ")), key=f"deney_cv_{ad}")
                        st.metric("Bağımsız RMSE", f"{c['rmse_bagimsiz']:.3f} K", f"maks {c['maks_hata']:.2f} K", delta_color="off")
                kotu = max(c["rmse_bagimsiz"] for c in cv.values())
                _kutu(st, f"Bağımsız tahmin hatası ≤ {kotu:.2f} K.",
                      "Uydurma hatasına (RMSE) yakınsa birinci mertebe model deneyi iyi açıklıyor demektir; çok büyükse "
                      "lumped varsayımı (Biot) veya model yapısı sorgulanmalıdır.", styles.CAM)
            if sentetik:
                st.caption("Not: Bu sayılar sentetik veriden gelir; rapora ölçüm sonucu olarak yazılamaz.")
    with st.expander("Lumped varsayımı kontrolü: Biot sayısı"):
        a, b, c = st.columns(3)
        h = a.number_input("h [W/m²K]", 1.0, 200.0, 10.0, key="biot_h")
        L = b.number_input("L = V/A [m]", 0.001, 1.0, 0.02, format="%.3f", key="biot_L")
        k = c.number_input("k [W/mK]", 0.05, 400.0, 200.0, key="biot_k")
        bi = K.biot(h, L, k)
        (st.success if bi < 0.1 else st.warning)(
            f"Bi = {bi:.4f} → " + ("lumped (tek düğüm) varsayımı makul (Bi < 0.1)." if bi < 0.1 else
                                    "Bi ≥ 0.1: blok içinde sıcaklık farkı önemli; tek düğüm modeli uygun değil."))
    with st.expander("Deney protokolü (özet)"):
        st.markdown(
            "- **Düzenek:** metal blok (ör. alüminyum) → ısıtıcı direnç (≤ 12 V, 5–10 W) → köpük/EPS kutu; blok içinde 1 sıcaklık sensörü, "
            "kutu dışında oda sıcaklığı sensörü.\n- **Kayıt:** 10 sn aralıkla; 1 saat ısıtma (P açık) + 1 saat soğuma (P kapalı); 3 tekrar.\n"
            "- **Kalibrasyon:** sensörü buzlu su (0 °C) ile kontrol edin; ölçüm belirsizliğini raporlayın.\n"
            "- **Güvenlik:** düşük gerilim, aşırı ısınma sigortası, gözetim altında.\n- Ayrıntı: `docs/DENEY_PROTOKOLU.md`.")


def _termos(st) -> None:
    st.markdown(styles.kutu_html(
        "H1:", "Sıcak su dolu vakumlu kabın soğuma eğrisi, yalnız iletimli ve iletim + ışınımlı modellerle uydurulur; "
        "AIC farkı ışınımın gerekli olup olmadığını söyler (fark > 10 güçlü kanıt, < 2 ayırt edilemez).", styles.CAM),
        unsafe_allow_html=True)
    kaynak = st.radio("Veri", ["Örnek (SENTETİK) veri", "CSV yükle"], horizontal=True, key="termos_kaynak")
    df = None
    if kaynak.startswith("Örnek"):
        a, b = st.columns(2)
        ea = a.slider("Gerçek eA [m2] (örnek veri)", 0.0, 0.004, 0.0025, 0.0005, format="%.4f", key="termos_ea")
        t0 = b.slider("Başlangıç sıcaklığı [C]", 30.0, 90.0, 85.0, 5.0, key="termos_t0")
        df = K.termos_ornek_veri(eA=ea, T0_C=t0)
        _kutu(st, "SENTETİK ÖRNEK, gerçek deney değildir.", "Bilinen Gc = 0,012 W/K, eA ve C = 2400 J/K ile üretilip gürültü eklendi.", styles.SARI)
    else:
        yuk = st.file_uploader("Termos verisi (CSV: zaman_s, T_C, P_W [= 0], T_amb_C)", type=["csv"], key="termos_csv")
        if yuk is not None:
            try:
                df = pd.read_csv(yuk)
            except Exception as e:
                st.error(f"CSV okunamadı: {e}")
        else:
            st.info("Bir CSV yükleyin. Şablon: aşağıdaki düğme.")
    st.download_button("Termos CSV şablonu indir", K.termos_ornek_veri().to_csv(index=False).encode("utf-8"),
                       "termos_sablon.csv", "text/csv", key="termos_sablon")
    c1, c2 = st.columns(2)
    c_lo = c1.number_input("Toplam ısıl kapasite C alt sınır [J/K]", 100.0, 100000.0, 2200.0, key="termos_clo")
    c_hi = c2.number_input("Toplam ısıl kapasite C üst sınır [J/K]", 100.0, 100000.0, 2600.0, key="termos_chi")
    if df is None:
        return
    try:
        r = K.fizik_uydur(df, c_aralik=(c_lo, c_hi))
    except ValueError as e:
        st.error(str(e))
        return
    karar = ("Işınım gerekli (güçlü kanıt)" if r["delta_aic"] > 10 else
             "Işınım ayırt edilemiyor" if r["delta_aic"] > -2 else "Doğrusal model daha uygun")
    kart = [styles.kpi_html("AIC farkı", f"{r['delta_aic']:.1f}", "", karar, styles.YESIL if r["delta_aic"] > 10 else styles.SARI),
            styles.kpi_html("İletim Gc", f"{r['Gc']:.4f}", "W/K", "iletim + ışınım modeli", styles.CAM),
            styles.kpi_html("Işınım eA", f"{r['eA']:.5f}", "m2", "e = yayma katsayısı, A = alan", styles.MOR),
            styles.kpi_html("Işınım payı", f"{r['isinim_payi_ort'] * 100:.0f}", "%", "ölçüm boyunca ortalama", styles.MAVI),
            styles.kpi_html("RMSE", f"{r['rmse_isinimli']:.3f}", "K", f"yalnız iletim: {r['rmse_dogrusal']:.3f} K", styles.GRI)]
    st.markdown(styles.kpi_izgara_html(kart), unsafe_allow_html=True)
    compat.plotly(st, charts.termos_grafigi(r), key="termos_fit")
    if r["Gc_sd"] != r["Gc_sd"]:
        st.caption("Gc, eA ve C birbirine güçlü bağlı olduğundan ayrı ayrı belirsizlikleri güvenle hesaplanamadı; "
                   "C'yi su kütlesinden dar bir aralıkla kısıtlamak belirsizliği azaltır.")
    h = analiz_veri.oku("guc_analizi.csv")
    if h is not None:
        styles.bolum(st, "DENEY TASARIMI", "Hangi başlangıç sıcaklığında ışınım yakalanır?")
        compat.plotly(st, charts.guc_isi_haritasi(h), key="termos_guc")


def parametreler(st) -> None:
    styles.bolum(st, "PARAMETRE KAYNAK TABLOSU", "Her sayının sınıfı ve dayanağı: ölçüm · literatür · kalibrasyon · varsayım · sentetik")
    t = provenance.tablo()
    sayi = provenance.sinif_sayilari()
    compat.plotly(st, charts.sinif_cubuk(sayi), key="sinif_cubuk")
    ol, var = int(sayi["ÖLÇÜM"] + sayi["LİTERATÜR"]), int(sayi["VARSAYIM"] + sayi["KALİBRASYON"] + sayi["SENTETİK"])
    _kutu(st, f"{ol} parametre ölçüm/literatüre, {var} parametre varsayım/kalibrasyon/sentetik veriye dayanır.",
          "Bu oran, sonuçların ne kadarının doğrudan ölçüme bağlandığını dürüstçe gösterir; amaç bunu zamanla azaltmaktır.",
          styles.SARI)
    tor = analiz_veri.oku("tornado.csv")
    if tor is not None:
        ort = tor.groupby("parametre")["elastikiyet"].apply(lambda x: x.abs().mean()).sort_values(ascending=False)
        sira = {provenance.HASSASIYET_ESLEME[p]: i + 1 for i, p in enumerate(ort.index)}
        t["duyarlilik_sirasi"] = t["anahtar"].map(sira)
    secim = st.multiselect("Sınıf filtresi", provenance.SINIFLAR, default=provenance.SINIFLAR, key="prov_filtre")
    g = t[t["sinif"].isin(secim)].copy()
    g["deger"] = g["deger"].map(lambda v: f"{v:g}")
    kolon = ["ad", "sembol", "deger", "birim", "sinif", "belirsizlik", "durum", "kaynak"]
    adlar = {"ad": "Parametre", "sembol": "Sembol", "deger": "Değer", "birim": "Birim", "sinif": "Sınıf",
             "belirsizlik": "Belirsizlik", "durum": "Kaynak durumu", "kaynak": "Kaynak / not"}
    if "duyarlilik_sirasi" in g:
        kolon.insert(5, "duyarlilik_sirasi")
        adlar["duyarlilik_sirasi"] = "Duyarlılık sırası"
    compat.tablo(st, g[kolon].rename(columns=adlar))
    if tor is not None:
        oncelik = t[(t["duyarlilik_sirasi"].fillna(99) <= 4) & t["sinif"].isin(["KALİBRASYON", "VARSAYIM"])]
        if len(oncelik):
            _kutu(st, "Öncelikli doğrulama listesi:", ", ".join(oncelik["ad"]) + " — hem sonuçları güçlü etkiliyor hem "
                  "ölçüme dayanmıyor.", styles.KIRMIZI)
    st.caption("Durum = DOĞRULANDI: kaynak bu çalışmada kontrol edildi; DOĞRULANMADI: kullanmadan önce kaynağı kontrol edin.")


def hakkinda(st, veri: dict) -> None:
    styles.bolum(st, "BİLİMSEL DURUM VE YÖNTEM", "Neyi kanıtladık, neyi henüz kanıtlamadık")
    gercek = not any(veri["sentetik"].values())
    durum = pd.DataFrame([
        ("Kod doğrulama (verification)", "Tamam", "Birim/regresyon testleri; analitik çözümle karşılaştırma"),
        ("Sayısal yakınsama", "Tamam", "Δt taraması: sıcaklık < 0,01 K, doz 1. mertebe"),
        ("Parametre kaynakları", "Tamam", f"{len(provenance.tablo())} parametre sınıflandırıldı"),
        ("Hassasiyet analizi", "Tamam", "±%20 tek-parametreli; kalkan taraması"),
        ("Belirsizlik yayılımı (Monte Carlo)", "Tamam", "Tohum + parametre belirsizliği; alarm olasılıkları"),
        ("FDIR performansı", "Tamam", "Tespit gecikmesi, yanlış alarm, kaçırma; kesinti tahmini"),
        ("Gerçek veriyle çalıştırma", "Tamam" if gercek else "Bekliyor",
         "Diviner/CRaTER/DONKI/JPL" + ("" if gercek else " — şu an SENTETİK yedek veri")),
        ("Fiziksel deneyle doğrulama (R·C)", "Bekliyor", "Kutu deneyi verisi yüklenmeli (Deney sekmesi)"),
        ("Işınım ve iletim ayrışımı deneyi (H1)", "Bekliyor", "Termos verisi yüklenmeli; deney tasarımı güç analiziyle hazır"),
        ("Kalkan fiziği: proton menzillerinin PSTAR ile teyidi", "Bekliyor", "Hesap hazır; tablo değerlerini sizin kontrol etmeniz gerekir"),
        ("Literatürle karşılaştırma", "Kısmi", "Sıcaklık ve doz uç değerleri yayınlanmış değerlerle karşılaştırıldı (tabloya bakın)"),
        ("Bağımsız ölçümle doğrulama (validation)", "Yok", "Termal/radyasyon modelleri uçuş verisiyle karşılaştırılmadı"),
    ], columns=["Bileşen", "Durum", "Ayrıntı"])
    compat.tablo(st, durum)
    st.markdown("#### Literatürle karşılaştırma")
    from src.analysis import literatur
    compat.tablo(st, literatur.tablo(veri))
    st.caption("Tutarlı: yayınlanmış aralıkta. Sapma: aralık dışı. Girdiden türetildi: bağımsız doğrulama değil. "
               "Karşılaştırılamaz: farklı büyüklük. Teyit bekliyor: kaynak değerini sizin kontrol etmeniz gerekir.")
    st.markdown("#### Model denklemleri")
    st.latex(r"C\,\dot T_{i\varsigma} = Q_{i\varsigma} + Q_{ısıtıcı} + \frac{T_{ort}-T_{i\varsigma}}{R},\qquad "
             r"T_{ort}^4 = F\,T_{yüzey}^4 + (1-F)\,T_{uzay}^4")
    st.latex(r"T_{k+1} = T_d + (T_k - T_d)\,e^{-\Delta t/RC},\qquad T_d = T_{ort} + (Q_{i\varsigma}+Q_{ısıtıcı})\,R")
    st.latex(r"\lambda_{bitflip}\;[1/\mathrm{dk}] = \lambda_0 + K_{SEE}\,\dot H,\qquad N \sim \mathrm{Poisson}(\lambda\,\Delta t/60)")
    st.latex(r"\mathrm{TID}\;[\mathrm{krad}] = 0{,}1\!\int\!\left(\frac{\dot H_{GCR}}{\langle Q\rangle_{GCR}} + "
             r"\frac{\dot H_{SPE}}{Q_{SPE}}\right)\!\frac{dt}{1000}")
    st.latex(r"\nu_k = \frac{y_k - \hat T_k^-}{\sqrt{S_k}},\qquad g_k = \max\!\left(0,\,g_{k-1} \pm \nu_k - \kappa\right)")
    st.markdown("#### Bilinen sınırlamalar")
    st.markdown(
        "1. **Tek düğümlü termal model:** tüm kütle tek sıcaklıkta; regolit iletimi, doğrudan güneş soğurması ve enlem etkisi yok. "
        "R ve F türetilmedi, kalibre edildi.\n"
        "2. **Radyasyon fenomenolojik:** bit flip oranı fiziksel bir tesir kesiti hesabına dayanmaz (CREME96/OMERE ile "
        "değiştirilmeli). SPE profili ve büyüklüğü bir senaryo varsayımıdır; kalkan modeli öğreticidir.\n"
        "3. **Doz birimleri:** CRaTER silikonda soğurulan dozu/LET'i ölçer; mSv (doz eşdeğeri) dönüşümü ortalama kalite "
        "faktörüne (4,3 ± 0,7) dayanır. Mürettebat limiti (250 mSv) elektronik hasarı için geçerli değildir; elektronik için TID kullanılır.\n"
        "4. **Toz ve asteroit:** toz kayıp katsayısı kalibredir, alarm eşiği dayanaksızdır; asteroit senaryosu araca fiziksel etki üretmez "
        "(yalnızca operasyonel bilgi).\n"
        "5. **Bağımsız doğrulama yok:** şu an modellerin hiçbiri uçuş/ölçüm verisiyle karşılaştırılmadı.")
    st.markdown("#### Alarm eşikleri")
    compat.tablo(st, pd.DataFrame([
        ("İç sıcaklık (düşük)", f"< {TH.T_IC_SARI_ALT} °C", f"< {TH.T_IC_KIRMIZI_ALT} °C"),
        ("İç sıcaklık (yüksek)", f"> {TH.T_IC_SARI_UST} °C", f"> {TH.T_IC_KIRMIZI_UST} °C"),
        ("Doz hızı", f"> {TH.DOZ_HIZI_SARI} mSv/sa", f"> {TH.DOZ_HIZI_KIRMIZI} mSv/sa"),
        ("Mürettebat doz (kayan 30 gün)", f"≥ %{TH.BIRIKIMLI_DOZ_SARI_ORAN * 100:.0f} limit",
         f"≥ %{TH.BIRIKIMLI_DOZ_KIRMIZI_ORAN * 100:.0f} limit ({TH.BIRIKIMLI_DOZ_LIMIT_MSV:g} mSv)"),
        ("Elektronik TID", f"≥ %{TH.TID_SARI_ORAN * 100:.0f} tolerans", f"≥ %{TH.TID_KIRMIZI_ORAN * 100:.0f} tolerans ({C.TID_TOLERANS_KRAD:g} krad)"),
        ("Batarya (SOC)", f"< %{TH.BATARYA_SARI_PCT:g}", f"ısıtıcı kilidi (≤ %{C.BATARYA_KESME_PCT:g})"),
        ("Bit flip oranı", f"> {TH.BIT_FLIP_SARI} /dk", "—"), ("Toz akısı", f"> {TH.TOZ_AKISI_SARI} /cm²/s", "—"),
    ], columns=["Büyüklük", "Sarı", "Kırmızı"]))
    st.markdown("#### Alarm hiyerarşisi")
    compat.tablo(st, pd.DataFrame([{"Öncelik": a.oncelik, "Kod": a.kod, "Seviye": a.seviye, "Başlık": a.baslik,
                                    "Yanıp sönme": "evet" if a.yanip_sonme else ""} for a in AM.KATALOG.values()]))
    st.markdown("#### Veri kaynakları")
    kaynak = pd.DataFrame([("LRO Diviner (termal)", "diviner"), ("LRO CRaTER (radyasyon)", "crater"),
                           ("NASA DONKI (güneş patlaması)", "donki"), ("JPL CAD (asteroit)", "jpl_cad")],
                          columns=["Kaynak", "anahtar"])
    kaynak["Durum"] = kaynak["anahtar"].map(lambda k: "SENTETİK ÖRNEK" if veri["sentetik"][k] else "GERÇEK VERİ")
    compat.tablo(st, kaynak.drop(columns="anahtar"))
