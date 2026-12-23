"""Toplu çalıştırma (CLI): Streamlit açmadan tüm senaryoları koşturur."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.data import preprocessor
from src.scenarios import comparator, definitions, executor

CIKTI = Path(__file__).parent / "data" / "processed"


def main() -> int:
    ap = argparse.ArgumentParser(description="Ay aviyonik simülasyonu (CLI)")
    ap.add_argument("--senaryo", help="Yalnızca bu senaryo (ör. T4)")
    ap.add_argument("--sessiz", action="store_true", help="Tabloyu ekrana basma")
    args = ap.parse_args()

    veri = preprocessor.hepsini_isle(yaz=True)
    if any(veri["sentetik"].values()):
        print("UYARI: Bazı veri kaynakları SENTETİK ÖRNEK. Gerçek veri için: python download_data.py\n")

    idler = [args.senaryo] if args.senaryo else list(definitions.SENARYOLAR)
    sonuclar = {sid: executor.calistir(sid, veri) for sid in idler}
    tablo = comparator.karsilastirma_tablosu(sonuclar)

    CIKTI.mkdir(parents=True, exist_ok=True)
    tablo.to_csv(CIKTI / "simulation_results.csv", index=False, encoding="utf-8-sig")
    uzun = pd.concat([r.df.assign(senaryo=sid) for sid, r in sonuclar.items()], ignore_index=True)
    uzun.to_csv(CIKTI / "simulation_timeseries.csv", index=False)
    for sid, r in sonuclar.items():
        r.olaylar.to_csv(CIKTI / f"event_log_{sid}.csv", index=False, encoding="utf-8-sig")

    if not args.sessiz:
        with pd.option_context("display.width", 250, "display.max_columns", None,
                               "display.max_colwidth", 60):
            print(tablo.to_string(index=False))
    basarisiz = tablo[~tablo["Tutarlılık"].str.startswith("Tutarlı")]
    print(f"\n{len(tablo) - len(basarisiz)}/{len(tablo)} senaryo beklenen sonuçla uyumlu. "
          f"Çıktılar: {CIKTI}")
    return 0 if basarisiz.empty else 1


if __name__ == "__main__":
    raise SystemExit(main())
