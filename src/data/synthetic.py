"""Sentetik ÖRNEK veri üreticisi."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import constants as C

KOK = Path(__file__).resolve().parents[2]
RAW = KOK / "data" / "raw"


def yuzey_sicakligi(yerel_saat, enlem_deg: float = 0.0):
    """Ekvator civarı için basit Ay yüzey sıcaklığı eğrisi [K]."""
    h = np.asarray(yerel_saat, dtype=float) % 24.0
    z = np.deg2rad((h - 12.0) * 15.0)
    cos_z = np.cos(z)
    cos_lat = np.cos(np.deg2rad(enlem_deg))
    gunduz = np.where(cos_z > 0,
                      C.T_OGLE_EKVATOR * np.clip(cos_lat * cos_z, 0, None) ** 0.25,
                      0.0)
    hn = (h - 18.0) % 24.0
    t_batim = 150.0
    gece = C.T_GECE_EKVATOR + (t_batim - C.T_GECE_EKVATOR) * np.exp(-hn / 2.0)
    gece = np.where(hn <= 12.0, gece, C.T_GECE_EKVATOR)
    return np.maximum(gunduz, gece)


def diviner_df() -> pd.DataFrame:
    saat = np.arange(0, 24.0001, 0.1)
    satirlar = []
    for lat in (-30, -15, 0, 15, 30):
        t = yuzey_sicakligi(saat, lat)
        satirlar.append(pd.DataFrame({"lat_deg": lat, "local_time_h": saat,
                                      "tbol_K": np.round(t, 2)}))
    return pd.concat(satirlar, ignore_index=True)


def crater_baseline_df(gun: int = 7, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n = gun * 24
    zaman = pd.date_range("2012-01-01", periods=n, freq="h")
    gunluk = C.GCR_DOZ_HIZI_MSV_SA * 24.0
    dalga = 1 + 0.03 * np.sin(2 * np.pi * np.arange(n) / 24.0)
    gurultu = rng.normal(0, 0.02, n)
    return pd.DataFrame({"utc": zaman,
                         "dose_rate_msv_gun": np.round(gunluk * (dalga + gurultu), 4)})


def spe_profil(t_s: np.ndarray, baslangic=None, zirve=None) -> np.ndarray:
    """SPE doz hızı profili (baz GCR HARİÇ) [mSv/sa]: hızlı yükseliş, üstel sönüm."""
    b = C.SPE_BASLANGIC_S if baslangic is None else baslangic
    z = C.SPE_ZIRVE_MSV_SA if zirve is None else zirve
    t = np.asarray(t_s, dtype=float) - b
    y = np.zeros_like(t)
    yuk = (t >= 0) & (t < C.SPE_YUKSELIS_S)
    y[yuk] = z * (t[yuk] / C.SPE_YUKSELIS_S)
    son = t >= C.SPE_YUKSELIS_S
    y[son] = z * np.exp(-(t[son] - C.SPE_YUKSELIS_S) / C.SPE_SONUM_TAU_S)
    return y


def spe_json() -> dict:
    t = np.arange(0, 48 * 3600, 60)
    return {
        "olay_id": "SENTETIK-SPE-0001",
        "aciklama": "Ders amaçlı sentetik SPE doz hızı profili (baz GCR hariç).",
        "birim": "mSv/sa",
        "t_s": t.tolist(),
        "doz_hizi_msv_sa": np.round(spe_profil(t), 4).tolist(),
    }


def let_df() -> pd.DataFrame:
    """Sentetik LET spektrumu (güç yasası, ~L^-2.5) -- gösterim amaçlı."""
    let = np.logspace(-1, 2, 25)
    akı = let ** -2.5
    akı = akı / akı.sum()
    return pd.DataFrame({"let_kev_um": np.round(let, 4),
                         "bagil_akis": np.round(akı, 6)})


def donki_json() -> list:
    return [{
        "sepID": "SENTETIK-SEP-0001",
        "eventTime": "2012-01-23T05:00Z",
        "instruments": [{"displayName": "SENTETIK: GOES-P: SEPEM"}],
        "note": "Gerçek DONKI kaydı değildir; sadece biçim örneğidir.",
    }]


def cad_json() -> dict:
    alanlar = ["des", "orbit_id", "jd", "cd", "dist", "dist_min", "dist_max",
               "v_rel", "v_inf", "t_sigma_f", "h"]
    veri = [
        ["SENTETIK-AST-1", "1", "2461000.5", "2026-Dec-01 00:00", "0.00120", "0.00119", "0.00121", "8.2", "8.1", "00:01", "24.5"],
        ["SENTETIK-AST-2", "1", "2461100.5", "2027-Mar-11 12:00", "0.00340", "0.00330", "0.00350", "12.4", "12.3", "00:05", "22.1"],
        ["SENTETIK-AST-3", "1", "2461200.5", "2027-Jun-19 06:00", "0.00610", "0.00600", "0.00620", "5.9", "5.8", "00:10", "26.0"],
        ["SENTETIK-AST-4", "1", "2461300.5", "2027-Sep-27 18:00", "0.01500", "0.01400", "0.01600", "15.0", "14.9", "01:00", "21.3"],
    ]
    return {"signature": {"source": "SENTETIK ÖRNEK (JPL CAD biçimi)", "version": "1.5"},
            "count": str(len(veri)), "fields": alanlar, "data": veri}


def yaz(raw: Path = RAW, uzerine_yaz: bool = False) -> list[str]:
    """Eksik ham veri dosyalarını sentetik örneklerle oluşturur."""
    yazilan = []

    def _w(yol: Path, yazici):
        if yol.exists() and not uzerine_yaz:
            return
        yol.parent.mkdir(parents=True, exist_ok=True)
        yazici(yol)
        yazilan.append(str(yol.relative_to(raw.parent.parent)))

    _w(raw / "diviner" / "gcp_l4_global.csv", lambda p: diviner_df().to_csv(p, index=False))
    _w(raw / "diviner" / "readme_pds.txt", lambda p: p.write_text(
        "SENTETİK ÖRNEK. Gerçek veri: NASA PDS Geosciences Node (LRO Diviner) veya\n"
        "Zenodo'daki işlenmiş veri seti. Beklenen sütunlar: lat_deg, local_time_h, tbol_K\n",
        encoding="utf-8"))
    _w(raw / "crater" / "dose_rate_baseline.csv", lambda p: crater_baseline_df().to_csv(p, index=False))
    _w(raw / "crater" / "spe_event_2012.json", lambda p: p.write_text(json.dumps(spe_json()), encoding="utf-8"))
    _w(raw / "crater" / "let_spectrum.csv", lambda p: let_df().to_csv(p, index=False))
    _w(raw / "donki" / "spe_events.json", lambda p: p.write_text(json.dumps(donki_json(), indent=1), encoding="utf-8"))
    _w(raw / "jpl_cad" / "moon_close_approaches.json", lambda p: p.write_text(json.dumps(cad_json(), indent=1), encoding="utf-8"))

    for alt in ("diviner", "crater", "donki", "jpl_cad"):
        flag = raw / alt / "SENTETIK.flag"
        if (raw / alt).exists() and (uzerine_yaz or not flag.exists()) and yazilan:
            flag.write_text("Bu klasördeki veri SENTETİK ÖRNEKTİR. Gerçek veriyi koyunca bu dosyayı silin.\n", encoding="utf-8")
    return yazilan


if __name__ == "__main__":
    for d in yaz(uzerine_yaz=True):
        print("yazıldı:", d)
