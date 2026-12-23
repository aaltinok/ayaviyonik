"""FDIR (Fault Detection, Isolation and Recovery) — model tabanlı sıcaklık sensörü izleme."""
from __future__ import annotations

import numpy as np

from src.config import constants as C
from src.config import thresholds as TH

K0 = 273.15


class SicaklikGozlemcisi:
    def __init__(self, R: float, kapasite: float, dt: float, sigma_olcum: float = 0.3,
                 q_surec: float = 1e-5, T0_K: float = 293.15, P0: float = 1.0):
        self.R, self.dt = R, dt
        self.a = float(np.exp(-dt / (R * kapasite)))
        self.sigma2 = sigma_olcum ** 2
        self.q = q_surec
        self.T = T0_K
        self.P = P0
        self._ilk = True

    def adim(self, y_K: float, T_ort_onceki: float, Q_onceki: float):
        """(T̂ sonsal [K], normalize artık ν). y NaN ise yalnızca tahmin yapılır (ν = 0)."""
        if self._ilk:
            if np.isfinite(y_K):
                self.T = y_K
            self._ilk = False
            return self.T, 0.0
        Td = T_ort_onceki + Q_onceki * self.R
        T_on = Td + (self.T - Td) * self.a
        P_on = self.a ** 2 * self.P + self.q
        if not np.isfinite(y_K):
            self.T, self.P = T_on, P_on
            return self.T, 0.0
        S = P_on + self.sigma2
        nu = (y_K - T_on) / np.sqrt(S)
        K = P_on / S
        self.T = T_on + K * (y_K - T_on)
        self.P = (1.0 - K) * P_on
        return self.T, float(nu)


def cusum(nu: np.ndarray, kappa: float = 1.0) -> np.ndarray:
    """İki yönlü CUSUM istatistiği g[k] = max(g⁺, g⁻) (alarm sonrası sıfırlama yok)."""
    gp = gm = 0.0
    g = np.empty(len(nu))
    for i, v in enumerate(nu):
        gp = max(0.0, gp + v - kappa)
        gm = max(0.0, gm - v - kappa)
        g[i] = max(gp, gm)
    return g


def ilk_asma(seri: np.ndarray, esik: float) -> int | None:
    """Serinin ilk kez eşiği aştığı indeks (yoksa None)."""
    idx = np.flatnonzero(np.asarray(seri) > esik)
    return int(idx[0]) if len(idx) else None


def esik_dedektoru(y_K: np.ndarray) -> int | None:
    """Taban yöntem: ölçüm kırmızı alarm sınırlarının dışına çıkarsa arıza (mevcut alarm mantığı)."""
    y_c = np.asarray(y_K) - K0
    idx = np.flatnonzero((y_c < TH.T_IC_KIRMIZI_ALT) | (y_c > TH.T_IC_KIRMIZI_UST))
    return int(idx[0]) if len(idx) else None


def gozlemci_calistir(y_K, T_ort_K, Q_W, R=C.R_YALITIM_NOMINAL, kapasite=C.ISIL_KAPASITE,
                      dt=C.DT, sigma_olcum=0.3, q_surec=1e-5):
    """Tüm seri üzerinde gözlemci: (T̂ dizisi [K], ν dizisi)."""
    n = len(y_K)
    g = SicaklikGozlemcisi(R, kapasite, dt, sigma_olcum, q_surec)
    T_hat = np.empty(n)
    nu = np.empty(n)
    for k in range(n):
        T_hat[k], nu[k] = g.adim(y_K[k], T_ort_K[k - 1] if k else T_ort_K[0], Q_W[k - 1] if k else Q_W[0])
    return T_hat, nu
