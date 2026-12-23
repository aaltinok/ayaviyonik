"""Ana sayfa düzeni: sayfa ayarı, kenar çubuğu ("ne olursa?" parametreleri dahil), sütunlar."""
from __future__ import annotations

from src.config import constants as C
from src.scenarios import definitions
from src.ui import compat

AYAR_KAYDIRICILARI = [
    ("R", "Yalıtım direnci R ×", 0.5, 1.5, 0.05, 1.0),
    ("C", "Isıl kapasite C ×", 0.5, 1.5, 0.05, 1.0),
    ("Q", "İç ısı üretimi Q_iç ×", 0.5, 1.5, 0.05, 1.0),
    ("baz_doz", "Baz GCR doz hızı ×", 0.5, 2.0, 0.05, 1.0),
    ("spe", "SPE büyüklüğü ×", 0.0, 3.0, 0.1, 1.0),
    ("kalkan_gcm2", "Kalkan [g/cm² Al] (SPE, öğretici)", 0.0, 20.0, 0.5, 0.0),
    ("see_k", "SEE katsayısı K_SEE ×", 0.2, 3.0, 0.1, 1.0),
]


def sayfa_ayarla(st) -> None:
    """İLK Streamlit çağrısı olmalıdır."""
    st.set_page_config(page_title="Ay Aviyonik Görev Kontrol", layout="wide")


def _sifirla(st) -> None:
    for anahtar, *_, varsayilan in AYAR_KAYDIRICILARI:
        st.session_state[f"ayar_{anahtar}"] = varsayilan


def kenar_cubugu(st, veri_sentetik: dict) -> dict:
    """Sidebar: ortam/olay seçimi, çalıştır/karşılaştır düğmeleri, parametre kaydırıcıları, veri rozeti."""
    st.sidebar.title("Ay Aviyonik Ekranı")
    st.sidebar.caption("Termal · radyasyon · enerji · FDIR simülasyonu")
    ortam = st.sidebar.selectbox("Ortam", list(definitions.ORTAMLAR), index=0)
    olay = st.sidebar.selectbox("Olay", definitions.OLAYLAR, index=0)
    if olay in definitions.SABIT_ORTAMLI_OLAYLAR:
        st.sidebar.caption("Bu olay kendi ortamını kullanır (14 günlük pencere); Ortam seçimi uygulanmaz.")
    tohum = int(st.sidebar.number_input("Rastgele tohum", 0, 99999, 42, step=1,
                                        help="Bit flip gerçekleşmesini belirler; değiştirince farklı bir örnek yol çıkar."))
    calistir = compat.dugme(st, "Simülasyonu Çalıştır", kap=st.sidebar, type="primary")
    karsilastir = compat.dugme(st, "Tüm Senaryoları Karşılaştır", kap=st.sidebar)

    ayar = {}
    with st.sidebar.expander("Model parametreleri (ne olursa?)", expanded=False):
        st.caption("Çarpanlar nominal değere uygulanır (1.0 = değişiklik yok). Sonuçlar anında güncellenir.")
        for anahtar, etiket, lo, hi, adim, vars_ in AYAR_KAYDIRICILARI:
            ayar[anahtar] = float(st.slider(etiket, lo, hi, vars_, adim, key=f"ayar_{anahtar}"))
        isil = st.radio("Isıl model", ["Doğrusal (iletim)", "İletim + ışınım"], key="ayar_isil_model")
        ayar["isil_model"] = 1.0 if isil.startswith("İletim") else 0.0
        if ayar["isil_model"]:
            ayar["f_rad"] = float(st.slider("Işınım payı f_rad", 0.0, 1.0, C.F_RAD_VARSAYILAN, 0.05, key="ayar_f_rad"))
        kalkan = st.radio("Kalkan modeli", ["Üstel (öğretici)", "Bethe-Bloch (CSDA)"], key="ayar_kalkan_model")
        ayar["kalkan_model"] = 1.0 if kalkan.startswith("Bethe") else 0.0
        if ayar["kalkan_model"]:
            ayar["gamma"] = float(st.slider("SPE tayf indisi gamma", 2.0, 4.5, C.SPE_GAMMA, 0.1, key="ayar_gamma"))
        st.button("Parametreleri sıfırla", on_click=_sifirla, args=(st,), key="ayar_sifirla")
    degisti = any(abs(ayar[k] - C.AYAR_VARSAYILAN[k]) > 1e-9 for k in ayar if k in C.AYAR_VARSAYILAN)
    st.sidebar.divider()
    if any(veri_sentetik.values()):
        st.sidebar.warning("VERİ KAYNAĞI: SENTETİK ÖRNEK\n\nGerçek NASA verisi için `python download_data.py` çalıştırın.")
    else:
        st.sidebar.success("VERİ KAYNAĞI: GERÇEK NASA/JPL VERİSİ")
    return {"ortam": ortam, "olay": olay, "calistir": calistir, "karsilastir": karsilastir,
            "ayar": tuple(sorted(ayar.items())) if degisti else (), "ayar_degisti": degisti, "tohum": tohum}


def ana_sutunlar(st):
    """Plandaki st.columns([2, 1, 1]) düzeni."""
    return st.columns([2, 1, 1])
