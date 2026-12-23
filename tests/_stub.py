"""Streamlit/Plotly kurulu olmayan ortamda arayüz kodunu çalıştırmak için ortak sahte (mock) kurulum.

Gerçek bir arayüz testi DEĞİLDİR: yalnızca import hatası, yanlış değişken adı, tip hatası gibi Python
hatalarını yakalar. Plotly grafiklerinin gerçekten doğru çizildiğini DOĞRULAMAZ.
Gerçek test için:  streamlit run app.py
"""
import sys
from unittest.mock import MagicMock


def _kap():
    m = MagicMock()
    m.number_input.side_effect = lambda label, lo=0, hi=1, val=0, *a, **k: val
    m.slider.side_effect = lambda label, lo=0, hi=1, val=0, *a, **k: val
    return m


def kur(olay_secimi: dict | None = None):
    st = MagicMock()
    st.__version__ = "1.40.0"                       # eski API yolu
    st.columns.side_effect = lambda spec, **k: [_kap() for _ in range(spec if isinstance(spec, int) else len(spec))]
    st.tabs.side_effect = lambda names, **k: [MagicMock() for _ in names]
    st.slider.side_effect = lambda label, lo=0, hi=1, val=0, *a, **k: val
    st.select_slider.side_effect = lambda label, options=None, value=None, **k: value if value is not None else options[0]
    st.number_input.side_effect = lambda label, lo=0, hi=1, val=0, *a, **k: val
    st.selectbox.side_effect = lambda label, opts, index=0, **k: list(opts)[index]
    st.radio.side_effect = lambda label, opts, **k: list(opts)[0]
    st.multiselect.side_effect = lambda label, opts, default=None, **k: default or []
    st.file_uploader.return_value = None
    st.button.return_value = False
    st.sidebar.selectbox.side_effect = st.selectbox.side_effect
    st.sidebar.number_input.side_effect = st.number_input.side_effect
    st.sidebar.button.return_value = False
    st.sidebar.slider.side_effect = st.slider.side_effect
    st.session_state = {}
    st.cache_data = MagicMock(side_effect=lambda *a, **k: (lambda f: f))
    if olay_secimi is not None:
        st.sidebar.selectbox.side_effect = lambda label, opts, index=0, **k: (
            olay_secimi["olay"] if label == "Olay" else list(opts)[index])
        st.sidebar.button.side_effect = lambda label, **k: (olay_secimi.get("karsilastir", False)
                                                            and "Karşılaştır" in label)
    sys.modules["streamlit"] = st
    for ad in ("plotly", "plotly.graph_objects", "plotly.subplots"):
        sys.modules[ad] = MagicMock()
    sys.path.insert(0, ".")
    return st
