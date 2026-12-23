"""Tüm kenar çubuğu olayları + karşılaştırma için arayüz akış testi (mock). Bkz. tests/_stub.py."""
import runpy
import sys

sys.path.insert(0, "tests")
import _stub  # noqa: E402

secilen = {"olay": None, "karsilastir": False}
st = _stub.kur(secilen)
sys.path.insert(0, ".")
from src.scenarios import definitions  # noqa: E402

for olay in definitions.OLAYLAR:
    secilen["olay"] = olay
    st.session_state = {}
    runpy.run_path("app.py", run_name="__main__")
    print(f"OK olay: {olay!r}")

secilen["karsilastir"] = True
st.session_state = {}
runpy.run_path("app.py", run_name="__main__")
from src.data import cache_manager  # noqa: E402

tablo = cache_manager.karsilastirma((), 42)
assert len(tablo) == len(definitions.SENARYOLAR) == 16
assert tablo["Tutarlılık"].str.startswith("Tutarlı").all(), tablo[["Senaryo", "Tutarlılık"]]
print(f"OK karşılaştırma: {len(tablo)} senaryo, hepsi tutarlı")
print("UI akış testi (tüm olaylar) geçti.")
