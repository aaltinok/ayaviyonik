import sys

sys.path.insert(0, "tests")
import _stub  # noqa: E402

_stub.kur()
import warnings  # noqa: E402

warnings.filterwarnings("ignore")
from src.data import cache_manager  # noqa: E402
from src.scenarios import executor  # noqa: E402
from src.ui import animasyon  # noqa: E402

VERI = cache_manager.veri_paketi()


def test_ay_gunu_kare_sayisi():
    f = animasyon.ay_gunu(VERI["termal"], kare=48)
    assert len(f.frames) == 48


def test_proton_yagmuru_degisken_kalinlik():
    for x in (0.0, 1.0, 5.0, 25.0):
        f = animasyon.proton_yagmuru(x, kare=30)
        assert len(f.frames) == 30


def test_gorev_oynatici_tum_senaryolar():
    for sid in ("T6", "R2", "C2", "S1"):
        f = animasyon.gorev_oynatici(executor.calistir(sid, VERI).df, kare=20)
        assert len(f.frames) == 20


if __name__ == "__main__":
    n = 0
    for ad, fn in sorted(globals().items()):
        if ad.startswith("test_") and callable(fn):
            fn()
            n += 1
            print("OK", ad)
    print(f"{n}/{n} test geçti.")
