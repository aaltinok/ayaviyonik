"""Ağır analizleri çalıştırır ve data/processed/analiz/ altına CSV olarak yazar (arayüz bunları okur)."""
import sys
import time
import warnings

warnings.filterwarnings("ignore")

from src.analysis import convergence, fdir_analiz, hipotezler, kutu_deneyi, monte_carlo, sensitivity  # noqa: E402
from src.config import constants as C  # noqa: E402
from src.data import preprocessor  # noqa: E402

CIKTI = C.VERI_PROCESSED if hasattr(C, "VERI_PROCESSED") else None


def main():
    from pathlib import Path
    hizli = "--hizli" in sys.argv
    kok = Path(__file__).resolve().parent / "data" / "processed" / "analiz"
    kok.mkdir(parents=True, exist_ok=True)
    veri = preprocessor.hepsini_isle() if hasattr(preprocessor, "hepsini_isle") else None
    if veri is None:
        from src.data import cache_manager
        veri = cache_manager.veri_paketi()
    n_mc, n_tohum, n_fdir, n_kes = (30, 40, 20, 60) if hizli else (150, 200, 150, 300)

    def adim(ad, fn):
        t = time.time()
        sonuc = fn()
        print(f"OK {ad:<28s} {time.time() - t:6.1f} s")
        return sonuc

    adim("hassasiyet (tornado)", lambda: sensitivity.tornado(veri).to_csv(kok / "tornado.csv", index=False))
    adim("kalkan taraması", lambda: sensitivity.kalkan_taramasi(veri).to_csv(kok / "kalkan.csv", index=False))
    adim("yakınsama", lambda: convergence.yakinsama(veri).to_csv(kok / "yakinsama.csv", index=False))

    def tohum():
        import numpy as np
        import pandas as pd
        sonuclar = [monte_carlo.tohum_mc(veri, s, n=n_tohum) for s in ("R1", "R2", "R3")]
        monte_carlo.tohum_mc_ozet(sonuclar).to_csv(kok / "mc_tohum_ozet.csv", index=False)
        pd.DataFrame({d["senaryo"]: pd.Series(d["ornek"]) for d in sonuclar}).to_csv(kok / "mc_tohum_ornek.csv", index=False)
    adim("MC tohum (bit flip)", tohum)

    def param():
        import pandas as pd
        pd.concat([monte_carlo.parametre_mc(veri, s, n=n_mc) for s in monte_carlo.MC_SENARYOLARI],
                  ignore_index=True).to_csv(kok / "mc_parametre.csv", index=False)
    adim("MC parametre belirsizliği", param)

    def fd():
        import pandas as pd
        d = pd.concat([fdir_analiz.fdir_mc(veri, o, n=n_fdir).assign(ortam=o) for o in ("gecis", "aydinlik")],
                      ignore_index=True)
        d.to_csv(kok / "fdir_ham.csv", index=False)
        pd.concat([fdir_analiz.fdir_ozet(g).assign(ortam=o) for o, g in d.groupby("ortam")]).to_csv(kok / "fdir_ozet.csv", index=False)
    adim("FDIR (tespit/yanlış alarm)", fd)
    adim("kesinti tahmini", lambda: fdir_analiz.kesinti_tahmin(veri, n=n_kes).to_csv(kok / "kesinti_tahmin.csv", index=False))

    def kutu():
        d = kutu_deneyi.ornek_veri_uret()
        (Path(__file__).resolve().parent / "data" / "deney").mkdir(parents=True, exist_ok=True)
        d.to_csv(Path(__file__).resolve().parent / "data" / "deney" / "ornek_SENTETIK_kutu_deneyi.csv", index=False)
    adim("örnek (SENTETİK) deney verisi", kutu)
    def guc():
        kutu_deneyi.guc_analizi(n=10).to_csv(kok / "guc_analizi.csv", index=False)
    adim("termos deneyi güç analizi", guc)
    adim("hipotez kanıtları", lambda: hipotezler.kanit_uret(veri))
    from src.analysis import rapor

    def sekil():
        try:
            from src.analysis import sekiller
            sekiller.uret()
        except ImportError:
            print("matplotlib kurulu değil, şekiller atlandı (pip install matplotlib)")
    adim("rapor şekilleri", sekil)
    for y in rapor.uret():
        print("OK belge:", y.relative_to(Path(__file__).resolve().parent))
    print("Bitti ->", kok)


if __name__ == "__main__":
    main()
