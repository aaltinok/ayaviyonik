"""Senaryo tanımları: T1-T7, R1-R4, C1-C3, S1."""
from __future__ import annotations

import copy

from src.config import constants as C
from src.config import thresholds as TH

R0 = C.R_YALITIM_NOMINAL
Q0 = C.IC_ISI_URETIMI

SENARYOLAR = {
    "T1": {"ad": "Aydınlık-Nominal", "ortam": "aydinlik", "fault": None,
           "R_yalitim": R0, "Q_ic": Q0, "sure_saat": 24,
           "beklenen": {"alarm": "YEŞİL", "T_ic_son_C": (20, 30)}},
    "T2": {"ad": "Karanlık-Nominal", "ortam": "karanlik", "fault": None,
           "R_yalitim": R0, "Q_ic": Q0, "sure_saat": 30,
           "beklenen": {"alarm": "SARI", "T_ic_son_C": (-5, 10)}},
    "T3": {"ad": "Aydınlık→Karanlık Geçiş", "ortam": "gecis", "fault": None,
           "R_yalitim": R0, "Q_ic": Q0, "sure_saat": 48,
           "beklenen": {"alarm": "SARI", "T_ic_son_C": (-10, 20)}},
    "T4": {"ad": "Yalıtım Arızası", "ortam": "karanlik",
           "fault": {"tip": "yalitim", "zaman": 3600, "deger": C.R_YALITIM_ARIZALI},
           "R_yalitim": R0, "Q_ic": Q0, "sure_saat": 24,
           "beklenen": {"alarm": "KIRMIZI", "T_ic_son_C": (None, -10)}},
    "T5": {"ad": "Aşırı Isınma", "ortam": "aydinlik",
           "fault": {"tip": "asiri_isinma", "zaman": 1800, "deger": 150},
           "R_yalitim": R0, "Q_ic": Q0, "sure_saat": 48,
           "beklenen": {"alarm": "KIRMIZI", "T_ic_son_C": (60, None)}},
    "R1": {"ad": "Nominal GCR", "ortam": "karanlik", "radyasyon": "baz", "fault": None,
           "sure_saat": 24,
           "beklenen": {"alarm": "YEŞİL", "max_doz_msv_sa": (None, 1.0)}},
    "R2": {"ad": "Güneş Patlaması (SPE)", "ortam": "karanlik", "radyasyon": "spe", "fault": None,
           "sure_saat": 24,
           "beklenen": {"alarm": "KIRMIZI", "max_doz_msv_sa": (10, None)}},
    "R3": {"ad": "Bit Flip (SEE)", "ortam": "karanlik", "radyasyon": "baz",
           "fault": {"tip": "bit_flip"}, "sure_saat": 24,
           "beklenen": {"alarm": "SARI"}},
    "C1": {"ad": "Asteroit Geçişi", "ortam": "aydinlik", "asteroit": True, "fault": None,
           "sure_saat": 24, "beklenen": {"alarm": "MAVİ"}},
    "C2": {"ad": "Toz Akısı Artışı", "ortam": "aydinlik", "toz": True, "fault": None,
           "sure_saat": 24,
           "beklenen": {"alarm": "SARI", "optik_kayip_pct": (13, 17)}},
    "C3": {"ad": "Bütünleşik (T4+R2+C2)", "ortam": "karanlik",
           "fault": {"tip": "bilesik", "alt": ["T4", "R2", "C2"]}, "sure_saat": 24,
           "beklenen": {"alarm": "KIRMIZI", "en_yuksek_oncelikli": "R2"}},
    "S1": {"ad": "Sensör Kesintisi", "ortam": "karanlik",
           "fault": {"tip": "sensor_kesintisi", "zaman": 1200, "sure": 300},
           "sure_saat": 24, "beklenen": {"alarm": "SARI"}},
    "T6": {"ad": "Uzun Gece — Isıtıcı Enerji Bütçesi", "ortam": "uzun_gece", "fault": None,
           "optik_kapakta": True,
           "R_yalitim": R0, "Q_ic": Q0, "sure_saat": C.UZUN_GECE_SURE_SAAT,
           "isitici": {"kapasite_wh": C.BATARYA_T6_WH},
           "beklenen": {"alarm": "SARI", "T_ic_min_C": (0, None),
                        "batarya_son_pct": (C.BATARYA_KESME_PCT, 30),
                        "gerekli_alarmlar": ["P1"], "yasak_alarmlar": ["P2", "T4"]}},
    "T7": {"ad": "Uzun Gece — Yetersiz Batarya", "ortam": "uzun_gece", "fault": None,
           "optik_kapakta": True,
           "R_yalitim": R0, "Q_ic": Q0, "sure_saat": C.UZUN_GECE_SURE_SAAT,
           "isitici": {"kapasite_wh": C.BATARYA_T7_WH},
           "beklenen": {"alarm": "KIRMIZI", "T_ic_son_C": (None, -10),
                        "gerekli_alarmlar": ["P1", "P2", "T4"]}},
    "R4": {"ad": "Sessiz Doz Birikimi (14 gün)", "ortam": "aydinlik", "radyasyon": "baz",
           "optik_kapakta": True, "R_yalitim": 1.0, "Q_ic": Q0,
           "fault": None, "sure_saat": C.R4_SURE_SAAT,
           "ek_doz": {"baslangic_s": 0, "msv_sa": C.R4_EK_DOZ_MSV_SA},
           "beklenen": {"alarm": "KIRMIZI", "max_doz_msv_sa": (None, TH.DOZ_HIZI_SARI),
                        "gerekli_alarmlar": ["R4U", "R4"], "yasak_alarmlar": ["R2", "R2U"]}},
    "R5": {"ad": "Büyük Güneş Patlaması (Ağustos 1972 ölçeği)", "ortam": "karanlik", "radyasyon": "spe", "fault": None,
           "spe_carpan": C.R5_SPE_CARPAN, "sure_saat": 24,
           "beklenen": {"alarm": "KIRMIZI", "gerekli_alarmlar": ["R2", "R4"], "kum_doz_msv": (1100, 1500)}},
}

OLAYLAR = ["Nominal", "Termal Arıza", "Radyasyon", "Bit Flip (SEE)", "Toz Akısı",
           "Asteroit", "Bütünleşik", "Sensör Kesintisi",
           "Uzun Gece (Isıtıcı Bütçesi)", "Yetersiz Batarya", "Sessiz Doz Birikimi", "Büyük Patlama (1972 ölçeği)"]
SABIT_ORTAMLI_OLAYLAR = {"Uzun Gece (Isıtıcı Bütçesi)": "T6", "Yetersiz Batarya": "T7",
                         "Sessiz Doz Birikimi": "R4", "Büyük Patlama (1972 ölçeği)": "R5"}
ORTAMLAR = {"Aydınlık": "aydinlik", "Karanlık": "karanlik", "Geçiş": "gecis"}


def normalize(sid: str, tanim: dict | None = None) -> dict:
    """Senaryoyu düz bayraklara açar (bileşik senaryolar dahil)."""
    s = tanim if tanim is not None else SENARYOLAR[sid]
    duz = {"id": sid, "ad": s.get("ad", sid), "ortam": s["ortam"],
           "sure_saat": s.get("sure_saat", C.VARSAYILAN_SURE_SAAT),
           "R": s.get("R_yalitim", R0), "Q": s.get("Q_ic", Q0),
           "yalitim_arizasi": None, "isinma_arizasi": None, "spe": False,
           "spe_carpan": float(s.get("spe_carpan", 1.0)),
           "bit_flip_patlamasi": False, "toz": bool(s.get("toz")),
           "asteroit": bool(s.get("asteroit")), "sensor": None,
           "optik_kapakta": bool(s.get("optik_kapakta")),
           "isitici": copy.deepcopy(s.get("isitici")), "ek_doz": copy.deepcopy(s.get("ek_doz")),
           "beklenen": s.get("beklenen", {})}
    if s.get("radyasyon") == "spe":
        duz["spe"] = True

    def _uygula(f: dict):
        tip = f["tip"]
        if tip == "yalitim":
            duz["yalitim_arizasi"] = {"zaman": f["zaman"], "R": f["deger"]}
        elif tip == "asiri_isinma":
            duz["isinma_arizasi"] = {"zaman": f["zaman"], "Q": f["deger"]}
        elif tip == "bit_flip":
            duz["bit_flip_patlamasi"] = True
        elif tip == "sensor_kesintisi":
            duz["sensor"] = {"zaman": f["zaman"], "sure": f["sure"]}
        elif tip == "bilesik":
            for alt in f["alt"]:
                a = normalize(alt)
                duz["spe"] |= a["spe"]
                duz["toz"] |= a["toz"]
                duz["asteroit"] |= a["asteroit"]
                duz["bit_flip_patlamasi"] |= a["bit_flip_patlamasi"]
                for k in ("yalitim_arizasi", "isinma_arizasi", "sensor"):
                    if a[k] is not None:
                        duz[k] = a[k]
        else:
            raise ValueError(f"Bilinmeyen arıza tipi: {tip}")

    if s.get("fault"):
        _uygula(s["fault"])
    return duz


def coz_secim(ortam_etiket: str, olay: str) -> tuple[str, dict]:
    """Kenar çubuğu seçimini (Ortam, Olay) senaryoya çevirir."""
    if olay in SABIT_ORTAMLI_OLAYLAR:
        sid = SABIT_ORTAMLI_OLAYLAR[olay]
        return sid, copy.deepcopy(SENARYOLAR[sid])
    ortam = ORTAMLAR[ortam_etiket]
    if olay == "Nominal":
        sid = {"aydinlik": "T1", "karanlik": "T2", "gecis": "T3"}[ortam]
    elif olay == "Termal Arıza":
        sid = "T5" if ortam == "aydinlik" else "T4"
    else:
        sid = {"Radyasyon": "R2", "Bit Flip (SEE)": "R3", "Toz Akısı": "C2",
               "Asteroit": "C1", "Bütünleşik": "C3", "Sensör Kesintisi": "S1"}[olay]
    tanim = copy.deepcopy(SENARYOLAR[sid])
    if tanim["ortam"] != ortam:
        tanim["ortam"] = ortam
        tanim["ad"] += f" ({ortam_etiket})"
        sid += "*"
    return sid, tanim
