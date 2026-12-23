"""Tüm senaryoları çalıştırır; metrikleri tabloya döker ve beklenenlerle karşılaştırır."""
from __future__ import annotations

import pandas as pd

from src.avionics import alarm_manager as AM
from src.scenarios import definitions, executor

ORTAM_ADI = {"aydinlik": "Aydınlık", "karanlik": "Karanlık", "gecis": "Geçiş", "uzun_gece": "Uzun Gece"}


def _aralik_icinde(deger: float, aralik) -> bool:
    lo, hi = aralik
    return (lo is None or deger >= lo) and (hi is None or deger <= hi)


def en_yuksek_seviye(df: pd.DataFrame) -> str:
    seviyeler = df["alarm_seviye"].unique().tolist()
    return max(seviyeler, key=lambda s: AM.SEVIYE_SIRASI[s])


def gorulen_alarmlar(df: pd.DataFrame) -> set[str]:
    """Simülasyon boyunca en az bir adımda etkin olan tüm alarm kodları."""
    return {k for a in df["aktif_alarmlar"].unique() for k in a.split(";") if k}


def dogrula(sonuc: executor.SimSonuc) -> tuple[bool, list[str]]:
    """Senaryonun ``beklenen`` alanını simülasyon çıktısıyla karşılaştırır."""
    df, bek = sonuc.df, sonuc.senaryo.get("beklenen", {})
    sorunlar = []
    if "alarm" in bek:
        gercek = en_yuksek_seviye(df)
        if gercek != bek["alarm"]:
            sorunlar.append(f"alarm: beklenen {bek['alarm']}, bulunan {gercek}")
    if "T_ic_son_C" in bek and not _aralik_icinde(df["T_ic_C"].iloc[-1], bek["T_ic_son_C"]):
        sorunlar.append(f"T_iç(son)={df['T_ic_C'].iloc[-1]:.1f} °C aralık dışı {bek['T_ic_son_C']}")
    if "max_doz_msv_sa" in bek and not _aralik_icinde(df["doz_hizi_msv_sa"].max(), bek["max_doz_msv_sa"]):
        sorunlar.append(f"maks doz={df['doz_hizi_msv_sa'].max():.2f} aralık dışı {bek['max_doz_msv_sa']}")
    if "kum_doz_msv" in bek and not _aralik_icinde(df["birikimli_doz_msv"].iloc[-1], bek["kum_doz_msv"]):
        sorunlar.append(f"birikimli doz={df['birikimli_doz_msv'].iloc[-1]:.0f} mSv aralık dışı {bek['kum_doz_msv']}")
    if "T_ic_min_C" in bek and not _aralik_icinde(df["T_ic_C"].min(), bek["T_ic_min_C"]):
        sorunlar.append(f"T_iç(min)={df['T_ic_C'].min():.1f} °C aralık dışı {bek['T_ic_min_C']}")
    if "batarya_son_pct" in bek:
        son = df["soc_pct"].iloc[-1]
        if not (son == son) or not _aralik_icinde(son, bek["batarya_son_pct"]):
            sorunlar.append(f"batarya(son)=%{son:.1f} aralık dışı {bek['batarya_son_pct']}")
    gorulen = gorulen_alarmlar(df)
    eksik = [k for k in bek.get("gerekli_alarmlar", []) if k not in gorulen]
    if eksik:
        sorunlar.append(f"beklenen alarm(lar) hiç görülmedi: {', '.join(eksik)}")
    yasak = [k for k in bek.get("yasak_alarmlar", []) if k in gorulen]
    if yasak:
        sorunlar.append(f"görülmemesi gereken alarm(lar) çıktı: {', '.join(yasak)}")
    if "optik_kayip_pct" in bek:
        kayip = 100 - df["optik_verim"].min()
        if not _aralik_icinde(kayip, bek["optik_kayip_pct"]):
            sorunlar.append(f"optik kayıp=%{kayip:.1f} aralık dışı {bek['optik_kayip_pct']}")
    if bek.get("en_yuksek_oncelikli"):
        coklu = df[df["aktif_alarmlar"].str.count(";") >= 1]
        if coklu.empty or not (coklu["alarm"] == bek["en_yuksek_oncelikli"]).any():
            sorunlar.append("çoklu alarmda beklenen öncelikli alarm görülmedi")
        elif (coklu["alarm"] != bek["en_yuksek_oncelikli"]).all():
            sorunlar.append("çoklu alarmda öncelik yanlış")
    return (not sorunlar), sorunlar


def hepsini_calistir(veri: dict) -> dict[str, executor.SimSonuc]:
    return {sid: executor.calistir(sid, veri) for sid in definitions.SENARYOLAR}


def karsilastirma_tablosu(sonuclar: dict[str, executor.SimSonuc]) -> pd.DataFrame:
    satirlar = []
    for sid, r in sonuclar.items():
        df = r.df
        ok, sorun = dogrula(r)
        satirlar.append({
            "Senaryo": sid, "Ad": r.senaryo["ad"],
            "Ortam": ORTAM_ADI[r.senaryo["ortam"]], "Süre (sa)": r.senaryo["sure_saat"],
            "T_iç min (°C)": round(df["T_ic_C"].min(), 1),
            "T_iç son (°C)": round(df["T_ic_C"].iloc[-1], 1),
            "T_iç maks (°C)": round(df["T_ic_C"].max(), 1),
            "Maks doz hızı (mSv/sa)": round(df["doz_hizi_msv_sa"].max(), 2),
            "Birikimli doz (mSv)": round(df["birikimli_doz_msv"].iloc[-1], 1),
            "Bit flip (adet)": int(df["bit_flip"].sum()),
            "Min optik verim (%)": round(df["optik_verim"].min(), 1),
            "Min batarya (%)": round(df["soc_pct"].min(), 1) if df["soc_pct"].notna().any() else "—",
            "Isıtıcı enerjisi (kWh)": (round(r.meta["isitici_enerji_wh"] / 1000, 1)
                                       if r.senaryo.get("isitici") else "—"),
            "En yüksek alarm": en_yuksek_seviye(df),
            "Beklenen alarm": r.senaryo.get("beklenen", {}).get("alarm", "—"),
            "Tutarlılık": "Tutarlı" if ok else "Sapma: " + "; ".join(sorun),
        })
    return pd.DataFrame(satirlar)
