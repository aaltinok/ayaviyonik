"""Gerçek NASA/JPL verilerini indirir ve doğrular."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import sys
import tempfile
from pathlib import Path

import requests

from src.data import loader

RAW = Path(__file__).parent / "data" / "raw"
ZAMAN_ASIMI = 60


def _al(kaynak: str, hedef: Path) -> None:
    """URL'den veya yerel dosyadan hedefe kopyalar."""
    if Path(kaynak).exists():
        shutil.copyfile(kaynak, hedef)
        return
    r = requests.get(kaynak, timeout=ZAMAN_ASIMI)
    r.raise_for_status()
    hedef.write_bytes(r.content)


def _kaydet_dogrulayarak(kaynak: str, hedef: Path, dogrula) -> bool:
    with tempfile.TemporaryDirectory() as d:
        gecici = Path(d) / hedef.name
        try:
            _al(kaynak, gecici)
            dogrula(gecici)
        except Exception as e:
            print(f"  HATA {hedef.name}: {type(e).__name__}: {e}")
            return False
        hedef.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(gecici, hedef)
    print(f"  OK {hedef.relative_to(RAW.parent.parent)}")
    return True


def _bayrak_sil(klasor: str) -> None:
    (RAW / klasor / "SENTETIK.flag").unlink(missing_ok=True)


def donki(yil: int, anahtar: str) -> bool:
    print("DONKI SEP olayları indiriliyor...")
    url = (f"https://api.nasa.gov/DONKI/SEP?startDate={yil}-01-01&endDate={yil}-12-31"
           f"&api_key={anahtar}")
    ok = _kaydet_dogrulayarak(url, RAW / "donki" / "spe_events.json", loader.yukle_donki)
    if ok:
        _bayrak_sil("donki")
    return ok


def jpl_cad() -> bool:
    print("JPL CAD (Ay'a yakın geçişler) indiriliyor...")
    bugun = dt.date.today()
    url = ("https://ssd-api.jpl.nasa.gov/cad.api?body=Moon&dist-max=0.05"
           f"&date-min={bugun.isoformat()}&date-max={bugun.year + 2}-12-31&sort=dist")
    ok = _kaydet_dogrulayarak(url, RAW / "jpl_cad" / "moon_close_approaches.json", loader.yukle_cad)
    if ok:
        _bayrak_sil("jpl_cad")
    return ok


def diviner(kaynak: str) -> bool:
    print("Diviner verisi alınıyor...")
    ok = _kaydet_dogrulayarak(kaynak, RAW / "diviner" / "gcp_l4_global.csv", loader.yukle_diviner)
    if ok:
        _bayrak_sil("diviner")
    return ok


def crater(kaynak: str) -> bool:
    print("CRaTER verisi alınıyor...")
    ok = _kaydet_dogrulayarak(kaynak, RAW / "crater" / "dose_rate_baseline.csv",
                              loader.yukle_crater_baz)
    if ok:
        for ad in ("spe_event_2012.json", "let_spectrum.csv"):
            (RAW / "crater" / ad).unlink(missing_ok=True)
        _bayrak_sil("crater")
        print("  Not: SPE profili artık senaryo sabitlerinden (ölçekli) üretilecek; kendi "
              "ölçümünüzü data/raw/crater/spe_event_2012.json içine koyabilirsiniz "
              "(anahtarlar: t_s, doz_hizi_msv_sa).")
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--yil", type=int, default=2012, help="DONKI SEP yılı (varsayılan 2012)")
    ap.add_argument("--nasa-anahtar", default="DEMO_KEY", help="api.nasa.gov anahtarı")
    ap.add_argument("--diviner-url")
    ap.add_argument("--crater-url")
    ap.add_argument("--sadece", choices=["donki", "cad", "diviner", "crater"])
    a = ap.parse_args()

    sonuc = {}
    if a.sadece in (None, "donki"):
        sonuc["DONKI"] = donki(a.yil, a.nasa_anahtar)
    if a.sadece in (None, "cad"):
        sonuc["JPL CAD"] = jpl_cad()
    if a.diviner_url and a.sadece in (None, "diviner"):
        sonuc["Diviner"] = diviner(a.diviner_url)
    if a.crater_url and a.sadece in (None, "crater"):
        sonuc["CRaTER"] = crater(a.crater_url)

    print("\nÖzet:", ", ".join(f"{k}: {'tamam' if v else 'BAŞARISIZ'}" for k, v in sonuc.items()))
    if not a.diviner_url:
        print("Not: Diviner için --diviner-url verilmedi (örnek veri kullanılıyor).")
    if not a.crater_url:
        print("Not: CRaTER için --crater-url verilmedi (örnek veri kullanılıyor).")
    return 0 if all(sonuc.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
