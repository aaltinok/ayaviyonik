"""Seçilen senaryoyu adım adım çalıştırır: modelleri sırayla çağırır, alarmları üretir."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from src.avionics import alarm_manager as AM
from src.avionics.event_logger import OlayGunlugu
from src.config import constants as C
from src.config import thresholds as TH
from src.models import asteroid, dust, power, radiation, sensor_fault, thermal
from src.scenarios import definitions

K0 = 273.15


@dataclass
class SimSonuc:
    senaryo_id: str
    senaryo: dict
    df: pd.DataFrame
    olaylar: pd.DataFrame
    meta: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        """Plandaki çıktı biçimi: {"zaman","T_ic","doz","bit_flip","alarm"}."""
        return {"zaman": self.df["zaman_s"].tolist(), "T_ic": self.df["T_ic_C"].tolist(),
                "doz": self.df["doz_hizi_msv_sa"].tolist(),
                "bit_flip": self.df["bit_flip"].tolist(), "alarm": self.df["alarm"].tolist()}


def calistir(sid: str, veri: dict, tanim: dict | None = None,
             tohum: int = C.SEE_RASTGELE_TOHUM, *, ayar: dict | None = None,
             dt: float | None = None) -> SimSonuc:
    """Tek bir senaryoyu çalıştırır."""
    s = definitions.normalize(sid, tanim)
    A = dict(C.AYAR_VARSAYILAN)
    if ayar:
        bilinmeyen = set(ayar) - set(A)
        if bilinmeyen:
            raise KeyError(f"Bilinmeyen ayar anahtarı: {sorted(bilinmeyen)}; geçerli: {sorted(A)}")
        A.update(ayar)
    dt = C.DT if dt is None else dt
    t = np.arange(0, s["sure_saat"] * 3600 + 1, dt, dtype=float)
    n = len(t)

    t_yuzey = thermal.yuzey_sicakligi_serisi(veri["termal"], s["ortam"], t)
    r = np.full(n, s["R"] * A["R"], float)
    q = np.full(n, s["Q"] * A["Q"], float)
    if s["yalitim_arizasi"]:
        r[t >= s["yalitim_arizasi"]["zaman"]] = s["yalitim_arizasi"]["R"] * A["R"]
    if s["isinma_arizasi"]:
        q[t >= s["isinma_arizasi"]["zaman"]] = s["isinma_arizasi"]["Q"] * A["Q"]
    bat = power.IsiticiBatarya(**s["isitici"]) if s["isitici"] else None
    if A["isil_model"] >= 0.5:
        term = thermal.coz_fizik(t_yuzey, r, q, f_rad=A["f_rad"], dt=dt, kapasite=C.ISIL_KAPASITE * A["C"],
                                 isitici=bat, f_gorus=C.GORUS_F * A["F"])
    else:
        term = thermal.coz(t_yuzey, r, q, dt=dt, kapasite=C.ISIL_KAPASITE * A["C"], isitici=bat,
                           f_gorus=C.GORUS_F * A["F"])

    gcr, spe_ek = radiation.doz_bilesenleri(t, veri["radyasyon"], veri["spe"], s["spe"])
    gcr = gcr * A["baz_doz"]
    kalkan = radiation.kalkan_faktoru_sec(A)
    spe_ek = spe_ek * A["spe"] * s["spe_carpan"] * kalkan
    if s["ek_doz"]:
        spe_ek = spe_ek + np.where(t >= s["ek_doz"]["baslangic_s"], s["ek_doz"]["msv_sa"], 0.0) * kalkan
    doz = gcr + spe_ek
    patlama = None
    if s["bit_flip_patlamasi"]:
        patlama = {"baslangic_s": C.SEE_PATLAMA_BASLANGIC_S, "sure_s": C.SEE_PATLAMA_SURE_S,
                   "lambda_dk": C.SEE_PATLAMA_LAMBDA}
    flips = radiation.bit_flip(doz, t, dt, patlama, tohum, k_see=C.SEE_K * A["see_k"])
    pencere = max(1, int(round(TH.BIT_FLIP_PENCERE_DK * 60 / dt)))
    flips_dk = (pd.Series(flips, dtype=float).rolling(pencere, min_periods=1).mean()
                .to_numpy() * (60.0 / dt))
    kum = radiation.birikimli_doz(doz, dt)
    kum30 = radiation.kayan_doz(kum, dt)
    tid = radiation.tid_krad(gcr, spe_ek, dt)

    aki = dust.toz_akisi(t, s["toz"])
    eta = dust.optik_verim(aki, dt, C.TOZ_BETA * A["toz_beta"])
    if s["optik_kapakta"]:
        eta = np.full_like(eta, 100.0)
    if s["asteroit"]:
        gecis = asteroid.en_yakin_gecis(veri["asteroit"])
        mesafe = asteroid.mesafe_serisi(t, gecis)
        goz = asteroid.gozlem_onerisi(mesafe)
    else:
        gecis, mesafe, goz = None, np.full(n, np.nan), np.zeros(n, bool)
    sens = s["sensor"] or {}
    t_dis_gor_k, sensor_durum = sensor_fault.uygula(
        t_yuzey, t, sens.get("zaman"), sens.get("sure"))

    log = OlayGunlugu()
    log.ekle(0, "SİSTEM", f"Simülasyon başladı: {sid} — {s['ad']} "
             f"(ortam={s['ortam']}, süre={s['sure_saat']} sa)")
    if s["yalitim_arizasi"]:
        log.ekle(s["yalitim_arizasi"]["zaman"], "ARIZA",
                 f"Yalıtım hasarı enjekte edildi: R {s['R']} → {s['yalitim_arizasi']['R']} K/W", "UYARI")
    if s["isinma_arizasi"]:
        log.ekle(s["isinma_arizasi"]["zaman"], "ARIZA",
                 f"Aşırı ısınma enjekte edildi: Q_iç {s['Q']} → {s['isinma_arizasi']['Q']} W", "UYARI")
    if s["spe"]:
        log.ekle(C.SPE_BASLANGIC_S, "ÇEVRE",
                 f"Güneş parçacık olayı (SPE) başladı [{veri['spe']['olay_id'].iloc[0]}]", "UYARI")
    if s["toz"]:
        log.ekle(C.TOZ_BASLANGIC_S, "ÇEVRE", "Toz akısı artışı başladı", "UYARI")
    if s["bit_flip_patlamasi"]:
        log.ekle(C.SEE_PATLAMA_BASLANGIC_S, "ÇEVRE", "SEE patlaması (yüksek bit flip oranı) başladı", "UYARI")
    if s["ek_doz"]:
        log.ekle(s["ek_doz"]["baslangic_s"], "ÇEVRE",
                 f"Sürekli yüksek doz ortamı başladı (+{s['ek_doz']['msv_sa']} mSv/sa)", "UYARI")
    if bat is not None:
        log.ekle(0, "GÜÇ", f"Isıtıcı+batarya etkin: {bat.guc_w:.0f} W ısıtıcı "
                 f"({bat.ac_c:g}–{bat.kapa_c:g} °C histerezis), batarya {bat.kapasite_wh / 1000:.0f} kWh, "
                 f"ısıtıcı kilidi SOC ≤ %{bat.kesme_pct:g}")
    if gecis:
        log.ekle((t[0] + t[-1]) / 2, "ÇEVRE",
                 f"{gecis['ad']} Ay'a en yakın geçişte: {gecis['d_min_km']:,.0f} km, "
                 f"v={gecis['v_km_s']:.1f} km/s")

    soc = term["soc_pct"].to_numpy()
    kilit = term["isitici_kilitli"].to_numpy()
    aktif_onceki: set[str] = set()
    sensor_onceki = sensor_fault.OK
    top, seviye, hepsi = [], [], []
    for i in range(n):
        aktif = AM.degerlendir(term["T_ic_C"].iat[i], doz[i], flips_dk[i], aki[i],
                               eta[i], sensor_durum[i], bool(goz[i]), aktif_onceki,
                               birikimli_doz_msv=kum30[i], tid_krad=float(tid[i]),
                               soc_pct=None if np.isnan(soc[i]) else float(soc[i]),
                               isitici_kilitli=bool(kilit[i]))
        yeni = set(aktif)
        for k in sorted(yeni - aktif_onceki, key=lambda x: AM.KATALOG[x].oncelik):
            a = AM.KATALOG[k]
            log.ekle(t[i], "ALARM", f"[{k}] {a.baslik}", a.seviye)
        for k in sorted(aktif_onceki - yeni, key=lambda x: AM.KATALOG[x].oncelik):
            log.ekle(t[i], "ALARM SONU", f"[{k}] alarm koşulu sona erdi", "BİLGİ")
        aktif_onceki = yeni
        if sensor_durum[i] != sensor_onceki:
            if sensor_durum[i] == sensor_fault.KESINTI:
                log.ekle(t[i], "SENSÖR", "Dış sıcaklık sensöründen veri gelmiyor (KESİNTİ)", "UYARI")
            elif sensor_durum[i] == sensor_fault.TAHMINI:
                log.ekle(t[i], "SENSÖR", "Son geçerli değer TAHMİNİ etiketiyle tutuluyor", "UYARI")
            else:
                log.ekle(t[i], "SENSÖR", "Sensör verisi yeniden geldi (OK)", "BİLGİ")
            sensor_onceki = sensor_durum[i]
        if flips[i] > 0:
            log.ekle(t[i], "BİT FLİP", f"{int(flips[i])} bit flip (doz hızı {doz[i]:.2f} mSv/sa)",
                     "UYARI" if flips_dk[i] > TH.BIT_FLIP_SARI else "BİLGİ")
        top.append(aktif[0] if aktif else "NOM")
        seviye.append(AM.seviye_etiketi(aktif))
        hepsi.append(";".join(aktif))

    df = pd.DataFrame({
        "zaman_s": t, "zaman_saat": t / 3600.0,
        "T_dis_K": t_yuzey, "T_dis_C": t_yuzey - K0,
        "T_dis_gor_C": t_dis_gor_k - K0, "sensor": sensor_durum,
        "T_ic_C": term["T_ic_C"].to_numpy(), "Q_net_W": term["Q_net_W"].to_numpy(),
        "Q_isitici_W": term["Q_isitici_W"].to_numpy(), "soc_pct": soc, "isitici_kilitli": kilit,
        "doz_hizi_msv_sa": doz, "birikimli_doz_msv": kum, "doz_30gun_msv": kum30, "tid_krad": tid,
        "bit_flip": flips, "bit_flip_dk": flips_dk,
        "toz_aki": aki, "optik_verim": eta, "asteroit_km": mesafe, "gozlem_onerisi": goz,
        "alarm": top, "alarm_seviye": seviye, "aktif_alarmlar": hepsi,
    })
    meta = {"dt_s": dt, "ayar": A, "asteroit": gecis, "R_nominal": s["R"], "Q_nominal": s["Q"],
            "isitici_enerji_wh": float(term["Q_isitici_W"].sum() * dt / 3600.0),
            "batarya_kapasite_wh": bat.kapasite_wh if bat else None}
    return SimSonuc(sid, s, df, log.dataframe(), meta)
