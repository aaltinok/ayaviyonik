"""Ham veriyi okur ve doğrular (aviyonik veri geçerliliği kontrolü)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

KOK = Path(__file__).resolve().parents[2]
RAW = KOK / "data" / "raw"

DIVINER_DOSYA = RAW / "diviner" / "gcp_l4_global.csv"
CRATER_BAZ_DOSYA = RAW / "crater" / "dose_rate_baseline.csv"
CRATER_SPE_DOSYA = RAW / "crater" / "spe_event_2012.json"
CRATER_LET_DOSYA = RAW / "crater" / "let_spectrum.csv"
DONKI_DOSYA = RAW / "donki" / "spe_events.json"
CAD_DOSYA = RAW / "jpl_cad" / "moon_close_approaches.json"


def _var_mi(yol: Path) -> Path:
    if not yol.exists():
        raise FileNotFoundError(
            f"Gerekli ham veri dosyası bulunamadı: {yol}\n"
            "Çözüm: `python download_data.py` (gerçek veri) veya "
            "`python -m src.data.synthetic` (örnek veri) çalıştırın.")
    if yol.stat().st_size == 0:
        raise ValueError(f"Veri dosyası boş: {yol}")
    return yol


def sutun_bul(df: pd.DataFrame, adaylar: list[str], zorunlu: bool = True) -> str | None:
    kucuk = {c.lower().strip(): c for c in df.columns}
    for a in adaylar:
        if a in kucuk:
            return kucuk[a]
    for a in adaylar:
        for k, orijinal in kucuk.items():
            if a in k:
                return orijinal
    if zorunlu:
        raise ValueError(f"Beklenen sütun bulunamadı. Adaylar={adaylar}, mevcut={list(df.columns)}")
    return None


def _sayisal_kontrol(seri: pd.Series, ad: str, alt: float, ust: float) -> pd.Series:
    s = pd.to_numeric(seri, errors="coerce")
    if s.notna().mean() < 0.9:
        raise ValueError(f"'{ad}' sütununda geçerli sayısal değer oranı çok düşük.")
    gecerli = s.dropna()
    if (gecerli < alt).any() or (gecerli > ust).any():
        raise ValueError(f"'{ad}' değerleri fiziksel aralık dışında [{alt}, {ust}].")
    return s


def kaynak_sentetik_mi(alt_klasor: str) -> bool:
    return (RAW / alt_klasor / "SENTETIK.flag").exists()


def yukle_diviner(yol: Path = DIVINER_DOSYA) -> pd.DataFrame:
    df = pd.read_csv(_var_mi(yol))
    lt = sutun_bul(df, ["local_time_h", "local_time", "localtime", "lt", "hour", "yerel_saat"])
    tk = sutun_bul(df, ["tbol_k", "tbol", "temperature", "temp_k", "t_k", "sicaklik"])
    lat = sutun_bul(df, ["lat_deg", "latitude", "lat", "enlem"], zorunlu=False)
    cikti = pd.DataFrame({
        "yerel_saat": _sayisal_kontrol(df[lt], lt, 0, 24.0001),
        "T_K": _sayisal_kontrol(df[tk], tk, 0, 500),
    })
    cikti["enlem"] = _sayisal_kontrol(df[lat], lat, -90, 90) if lat else 0.0
    cikti = cikti.dropna(subset=["yerel_saat", "T_K"]).reset_index(drop=True)
    if len(cikti) < 10:
        raise ValueError("Diviner verisinde yeterli satır yok.")
    return cikti


def yukle_crater_baz(yol: Path = CRATER_BAZ_DOSYA) -> pd.DataFrame:
    """Doz hızını mSv/sa cinsinden döndürür (birim sütun adından anlaşılır)."""
    df = pd.read_csv(_var_mi(yol))
    zaman = sutun_bul(df, ["utc", "time", "date", "timestamp", "zaman"])
    doz = sutun_bul(df, ["dose_rate_msv_gun", "dose_rate_msv_day", "dose_rate_msv_h",
                         "dose_rate_msv_sa", "dose_rate_usv_h", "dose_rate", "dose"])
    k = doz.lower()
    carpan = 1.0
    if "gun" in k or "day" in k:
        carpan = 1 / 24.0
    elif "usv" in k or "µsv" in k:
        carpan = 1 / 1000.0
    t = pd.to_datetime(df[zaman], errors="coerce", utc=True)
    d = _sayisal_kontrol(df[doz], doz, 0, 1e5) * carpan
    cikti = pd.DataFrame({"utc": t, "doz_hizi_msv_sa": d}).dropna()
    if len(cikti) < 3:
        raise ValueError("CRaTER baz verisinde yeterli geçerli satır yok.")
    return cikti.sort_values("utc").reset_index(drop=True)


def yukle_crater_spe(yol: Path = CRATER_SPE_DOSYA) -> dict | None:
    """Varsa SPE doz profili (t_s, doz_hizi_msv_sa). Yoksa/biçim uymuyorsa None."""
    if not yol.exists():
        return None
    try:
        veri = json.loads(yol.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ValueError(f"SPE JSON dosyası bozuk: {e}") from e
    if isinstance(veri, dict) and "t_s" in veri and "doz_hizi_msv_sa" in veri:
        t, d = np.asarray(veri["t_s"], float), np.asarray(veri["doz_hizi_msv_sa"], float)
        if len(t) != len(d) or len(t) < 3 or not np.isfinite(d).all() or (d < 0).any():
            raise ValueError("SPE profilinde uzunluk/değer hatası.")
        return {"olay_id": veri.get("olay_id", "SPE"), "t_s": t, "doz": d}
    return None


def yukle_let(yol: Path = CRATER_LET_DOSYA) -> pd.DataFrame | None:
    if not yol.exists():
        return None
    df = pd.read_csv(yol)
    a = sutun_bul(df, ["let_kev_um", "let"], zorunlu=False)
    b = sutun_bul(df, ["bagil_akis", "flux"], zorunlu=False)
    if a is None or b is None:
        return None
    return df[[a, b]].rename(columns={a: "let_kev_um", b: "bagil_akis"}).dropna()


def yukle_donki(yol: Path = DONKI_DOSYA) -> list[dict]:
    try:
        veri = json.loads(_var_mi(yol).read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ValueError(f"DONKI JSON dosyası bozuk: {e}") from e
    if not isinstance(veri, list) or not veri:
        raise ValueError("DONKI dosyası boş veya liste değil (SEP olayı bulunamadı).")
    return veri


def yukle_cad(yol: Path = CAD_DOSYA) -> pd.DataFrame:
    try:
        veri = json.loads(_var_mi(yol).read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ValueError(f"JPL CAD JSON dosyası bozuk: {e}") from e
    if "fields" not in veri or "data" not in veri:
        raise ValueError("JPL CAD JSON: 'fields'/'data' alanları yok.")
    if not veri["data"]:
        raise ValueError("JPL CAD: yakın geçiş kaydı yok.")
    df = pd.DataFrame(veri["data"], columns=veri["fields"])
    for c in ("dist", "v_rel", "h"):
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    if "dist" not in df or df["dist"].isna().all():
        raise ValueError("JPL CAD: 'dist' sütunu geçersiz.")
    return df
