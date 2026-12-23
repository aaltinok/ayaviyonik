"""Güç alt sistemi: termostatik ısıtıcı + batarya enerji bütçesi."""
from __future__ import annotations

from src.config import constants as C


class IsiticiBatarya:
    def __init__(self, kapasite_wh: float, guc_w: float = C.ISITICI_GUC_W,
                 ac_c: float = C.ISITICI_AC_C, kapa_c: float = C.ISITICI_KAPAT_C,
                 kesme_pct: float = C.BATARYA_KESME_PCT, baslangic_pct: float = 100.0):
        if kapasite_wh <= 0:
            raise ValueError("Batarya kapasitesi pozitif olmalı.")
        if not ac_c < kapa_c:
            raise ValueError("Isıtıcı açma sıcaklığı kapama sıcaklığından küçük olmalı.")
        self.kapasite_wh = float(kapasite_wh)
        self.guc_w = float(guc_w)
        self.ac_c = float(ac_c)
        self.kapa_c = float(kapa_c)
        self.kesme_pct = float(kesme_pct)
        self.enerji_wh = self.kapasite_wh * baslangic_pct / 100.0
        self.acik = False
        self.kilitli = False

    @property
    def soc_pct(self) -> float:
        return 100.0 * self.enerji_wh / self.kapasite_wh

    def adim(self, t_ic_c: float, yuk_w: float, dt: float) -> float:
        """Bu adımdaki ısıtıcı gücünü [W] döndürür ve bataryadan enerji düşer."""
        if not self.kilitli:
            if t_ic_c <= self.ac_c:
                self.acik = True
            elif t_ic_c >= self.kapa_c:
                self.acik = False
        guc = self.guc_w if (self.acik and not self.kilitli) else 0.0
        self.enerji_wh = max(0.0, self.enerji_wh - (yuk_w + guc) * dt / 3600.0)
        if not self.kilitli and self.soc_pct <= self.kesme_pct:
            self.kilitli = True
            self.acik = False
        return guc
