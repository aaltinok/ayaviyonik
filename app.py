"""Ay Aviyonik Görev Kontrol — Termal ve Radyasyon Hata Toleransı Simülasyonu (Streamlit giriş noktası)."""
from __future__ import annotations

import streamlit as st

from src.data import cache_manager
from src.scenarios import definitions
from src.ui import analiz_veri, layout, styles
from src.ui.sekmeler import analiz, animasyonlar, dogrulama, gorev_kontrol, hipotez, karsilastirma, sekiller

layout.sayfa_ayarla(st)
styles.css_enjekte_et(st)

try:
    veri = cache_manager.veri_paketi()
except (FileNotFoundError, ValueError) as hata:
    st.error(f"Veri hatası (aviyonik veri geçerliliği kontrolü): {hata}")
    st.info("Çözüm: `python download_data.py` (gerçek veri) veya "
            "`python -m src.data.synthetic` (örnek veri) çalıştırıp sayfayı yenileyin.")
    st.stop()

secim = layout.kenar_cubugu(st, veri["sentetik"])

with st.spinner("Simülasyon çalışıyor..."):
    sonuc = cache_manager.simule(secim["ortam"], secim["olay"], secim["ayar"], secim["tohum"])
if secim["calistir"]:
    st.toast("Simülasyon güncellendi", icon=None)

tablo = None
if secim["karsilastir"] or st.session_state.get("karsilastirma_acik"):
    st.session_state["karsilastirma_acik"] = True
    with st.spinner(f"{len(definitions.SENARYOLAR)} senaryo çalıştırılıyor..."):
        tablo = cache_manager.karsilastirma(secim["ayar"], secim["tohum"])

sekmeler = st.tabs(["Görev Kontrol", "Hipotezler", "Animasyonlar", "Karşılaştırma", "Hassasiyet", "Monte Carlo",
                    "Yakınsama", "FDIR", "Deney Doğrulama", "Parametreler", "Bilimsel Durum", "Rapor Şekilleri"])
anahtar = f"{sonuc.senaryo_id}_{abs(hash(secim['ayar'])) % 10**6}_{secim['tohum']}"

with sekmeler[0]:
    gorev_kontrol.goster(st, sonuc, veri, anahtar)
with sekmeler[1]:
    hipotez.goster(st)
with sekmeler[2]:
    animasyonlar.goster(st, sonuc, veri)
with sekmeler[3]:
    if tablo is None:
        st.info("Kenar çubuğundan Tüm Senaryoları Karşılaştır düğmesine basın (ilk hesaplamadan sonra önbellekten gelir).")
    else:
        karsilastirma.goster(st, tablo, not secim["ayar_degisti"])
with sekmeler[4]:
    analiz.hassasiyet(st)
with sekmeler[5]:
    analiz.monte_carlo(st)
with sekmeler[6]:
    analiz.yakinsama(st)
with sekmeler[7]:
    analiz.fdir(st)
with sekmeler[8]:
    dogrulama.deney(st)
with sekmeler[9]:
    dogrulama.parametreler(st)
with sekmeler[10]:
    dogrulama.hakkinda(st, veri)
with sekmeler[11]:
    sekiller.goster(st)

st.markdown('<div class="avi-panel-baslik" style="margin-top:24px">Eğitim/yarışma amaçlı basitleştirilmiş simülasyon — '
            'uçuş yazılımı değildir. Sentetik veri kullanıldığında sonuçlar gerçek ölçüm olarak sunulmamalıdır.</div>',
            unsafe_allow_html=True)
