"""Sekme 2 — Senaryo karşılaştırma: ısı haritası, tablo, çubuk grafikler."""
from __future__ import annotations

from src.ui import charts, compat, styles


def goster(st, tablo, ayar_varsayilan: bool) -> None:
    uyum = int(tablo["Tutarlılık"].str.startswith("Tutarlı").sum())
    styles.bolum(st, "SENARYO KARŞILAŞTIRMA", "senaryoların özet metrikleri ve plan beklentileriyle tutarlılığı")
    if ayar_varsayilan:
        st.markdown(styles.kutu_html(
            f"{uyum}/{len(tablo)} senaryo plan beklentisiyle tutarlı.",
            "Bu bir TUTARLILIK kontrolüdür (verification): beklenen aralıkları biz tanımladık ve bazı parametreleri "
            "onlara oturacak şekilde kalibre ettik. Bağımsız ölçümlerle DOĞRULAMA (validation) değildir.",
            styles.YESIL if uyum == len(tablo) else styles.SARI), unsafe_allow_html=True)
    else:
        st.markdown(styles.kutu_html(
            "Kenar çubuğundaki model parametreleri değiştirildi.",
            f"{uyum}/{len(tablo)} senaryo hâlâ plan beklentisiyle tutarlı; tutarsız olanlar, parametre değişikliğinin "
            "hangi sonuçları bozduğunu gösterir.", styles.SARI), unsafe_allow_html=True)
    compat.plotly(st, charts.kars_isi_haritasi(tablo), key="kars_isi")
    st.caption("Isı haritası: her sütun kendi içinde 0–1'e normalize edilmiştir (koyu = küçük, parlak = büyük); "
               "hücre metni gerçek değerdir.")
    compat.tablo(st, tablo)
    st.download_button("CSV indir", tablo.to_csv(index=False).encode("utf-8-sig"), "simulation_results.csv", "text/csv")
    kolonlar = st.columns(2)
    cizimler = [("T_iç son (°C)", "Son iç sıcaklık [°C]"), ("Maks doz hızı (mSv/sa)", "Maksimum doz hızı [mSv/sa]"),
                ("Bit flip (adet)", "Toplam bit flip"), ("Min optik verim (%)", "Minimum optik verim [%]")]
    for i, (kol, bas) in enumerate(cizimler):
        with kolonlar[i % 2]:
            compat.plotly(st, charts.karsilastirma_cubuk(tablo, kol, bas), key=f"kars_{i}")
    st.caption("Çubuk rengi = senaryodaki en yüksek alarm seviyesi.")
