"""Ham veriyi simülasyona hazır hâle getirir ve data/processed/ altına yazar."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.interpolate import PchipInterpolator

from src.config import constants as C
from src.data import loader, synthetic

KOK = Path(__file__).resolve().parents[2]
PROCESSED = KOK / "data" / "processed"

IZGARA_H = 0.05


def termal_ekvator_egrisi(df: pd.DataFrame) -> pd.DataFrame:
    """Ekvatora (0° enlem) en yakın enlemin yerel saat–sıcaklık eğrisini çıkarır."""
    enlem = df.loc[(df["enlem"].abs()).idxmin(), "enlem"]
    d = df[df["enlem"] == enlem]
    d = d.assign(yerel_saat=d["yerel_saat"] % 24.0)
    d = d.groupby("yerel_saat", as_index=False)["T_K"].mean().sort_values("yerel_saat")
    if len(d) < 10:
        raise ValueError("Ekvator eğrisi için yeterli yerel-saat noktası yok.")
    x = d["yerel_saat"].to_numpy()
    y = d["T_K"].to_numpy()
    x_ext = np.concatenate([x - 24.0, x, x + 24.0])
    y_ext = np.concatenate([y, y, y])
    f = PchipInterpolator(x_ext, y_ext)
    izgara = np.arange(0.0, 24.0, IZGARA_H)
    return pd.DataFrame({"yerel_saat_h": np.round(izgara, 4), "T_K": np.round(f(izgara), 3)})


def radyasyon_baz(df: pd.DataFrame) -> pd.DataFrame:
    """CRaTER doz hızını zaman damgasına göre hizalar; 60 s ızgaraya interpole eder."""
    t = (df["utc"] - df["utc"].iloc[0]).dt.total_seconds().to_numpy()
    d = df["doz_hizi_msv_sa"].to_numpy()
    tmp = pd.DataFrame({"t": t, "d": d}).groupby("t", as_index=False)["d"].mean()
    t, d = tmp["t"].to_numpy(), tmp["d"].to_numpy()
    izgara = np.arange(0, t[-1] + 1, C.DT, dtype=float)
    return pd.DataFrame({"t_s": izgara,
                         "doz_hizi_msv_sa": np.round(np.interp(izgara, t, d), 5)})


def spe_zaman_cizelgesi(donki: list[dict], crater_spe: dict | None) -> pd.DataFrame:
    """SPE doz hızı zaman çizelgesi (baz hariç). DONKI'den olay kimliği alınır."""
    olay = donki[0]
    olay_id = str(olay.get("sepID") or olay.get("activityID") or "SPE")
    if crater_spe is not None:
        t, d = crater_spe["t_s"], crater_spe["doz"]
        izgara = np.arange(0, t[-1] + 1, C.DT, dtype=float)
        doz = np.interp(izgara, t, d)
    else:
        izgara = np.arange(0, 48 * 3600, C.DT, dtype=float)
        doz = synthetic.spe_profil(izgara)
    return pd.DataFrame({"t_s": izgara, "spe_doz_msv_sa": np.round(doz, 5),
                         "olay_id": olay_id,
                         "olay_zamani": olay.get("eventTime", "")})


def asteroit_gecisleri(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d["dist_km"] = d["dist"] * C.AU_KM
    d["v_rel"] = d["v_rel"].fillna(10.0)
    return d.sort_values("dist_km").reset_index(drop=True)


def hepsini_isle(processed: Path = PROCESSED, yaz: bool = True) -> dict:
    """Ham → işlenmiş. Sözlük döndürür; yaz=True ise CSV'leri kaydeder."""
    termal = termal_ekvator_egrisi(loader.yukle_diviner())
    rad = radyasyon_baz(loader.yukle_crater_baz())
    spe = spe_zaman_cizelgesi(loader.yukle_donki(), loader.yukle_crater_spe())
    ast = asteroit_gecisleri(loader.yukle_cad())
    let = loader.yukle_let()
    if yaz:
        processed.mkdir(parents=True, exist_ok=True)
        termal.to_csv(processed / "thermal_eq_curve.csv", index=False)
        rad.to_csv(processed / "radiation_baseline.csv", index=False)
        spe.to_csv(processed / "spe_timeline.csv", index=False)
        ast.to_csv(processed / "asteroid_approaches.csv", index=False)
    return {
        "termal": termal, "radyasyon": rad, "spe": spe, "asteroit": ast, "let": let,
        "sentetik": {
            "diviner": loader.kaynak_sentetik_mi("diviner"),
            "crater": loader.kaynak_sentetik_mi("crater"),
            "donki": loader.kaynak_sentetik_mi("donki"),
            "jpl_cad": loader.kaynak_sentetik_mi("jpl_cad"),
        },
    }
