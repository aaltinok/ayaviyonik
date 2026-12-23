"""Arayüz akış testi (varsayılan seçim). Bkz. tests/_stub.py — gerçek arayüz testi DEĞİLDİR."""
import runpy
import sys

sys.path.insert(0, "tests")
import _stub  # noqa: E402

st = _stub.kur()
runpy.run_path("app.py", run_name="__main__")
print("UI akış testi geçti. st.metric çağrı sayısı:", st.metric.call_count)
