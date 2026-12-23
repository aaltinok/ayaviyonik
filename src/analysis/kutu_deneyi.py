"""Fiziksel doğrulama: yalıtımlı kutu deneyinden R ve C'nin tahmini ve modelle karşılaştırma."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

GEREKLI_KOLONLAR = ["zaman_s", "T_C", "P_W"]


def kontrol(df: pd.DataFrame) -> pd.DataFrame:
    eksik = [k for k in GEREKLI_KOLONLAR if k not in df.columns]
    if eksik:
        raise ValueError(f"Eksik kolon(lar): {eksik}. Gerekli: {GEREKLI_KOLONLAR} (+ isteğe bağlı T_amb_C)")
    d = df.copy()
    for k in GEREKLI_KOLONLAR + (["T_amb_C"] if "T_amb_C" in d.columns else []):
        d[k] = pd.to_numeric(d[k], errors="coerce")
    d = d.dropna(subset=GEREKLI_KOLONLAR).sort_values("zaman_s").reset_index(drop=True)
    if len(d) < 20:
        raise ValueError("En az 20 geçerli ölçüm noktası gerekli.")
    if (np.diff(d["zaman_s"]) <= 0).any():
        raise ValueError("zaman_s artan olmalı (tekrarlı/ters zaman damgası var).")
    return d


def model_tahmin(zaman_s, P_W, T_amb_C, R: float, C: float, T0_C: float) -> np.ndarray:
    """Parçalı-sabit P ve T_amb için analitik adım adım çözüm (ölçüm zamanlarında)."""
    t = np.asarray(zaman_s, float)
    P = np.asarray(P_W, float)
    Ta = np.broadcast_to(np.asarray(T_amb_C, float), t.shape)
    T = np.empty(len(t))
    T[0] = T0_C
    for k in range(len(t) - 1):
        dt = t[k + 1] - t[k]
        Td = Ta[k] + P[k] * R
        T[k + 1] = Td + (T[k] - Td) * np.exp(-dt / (R * C))
    return T


def _uydur(d: pd.DataFrame, T_amb_serbest: bool, p0=None):
    """Parametreler: [R, C, T0, (T_amb)]. T0 serbest bırakılır: ilk ölçümdeki gürültü sonucu yanıltmasın."""
    t, P, y = d["zaman_s"].to_numpy(), d["P_W"].to_numpy(), d["T_C"].to_numpy()
    Ta_olcum = d["T_amb_C"].to_numpy() if "T_amb_C" in d.columns else None
    Ta0 = float(np.nanmin(y[: max(3, len(y) // 20)])) if Ta_olcum is None else float(np.nanmean(Ta_olcum))
    serbest = T_amb_serbest and Ta_olcum is None
    p0 = p0 or [2.0, 500.0, float(np.mean(y[:3]))] + ([Ta0] if serbest else [])
    alt = [1e-3, 1.0, -50.0] + ([-50.0] if serbest else [])
    ust = [1e3, 1e7, 150.0] + ([80.0] if serbest else [])

    def res(p):
        Ta = p[3] if serbest else (Ta_olcum if Ta_olcum is not None else Ta0)
        return model_tahmin(t, P, Ta, p[0], p[1], p[2]) - y

    return least_squares(res, p0, bounds=(alt, ust)), res


def uydur(df: pd.DataFrame) -> dict:
    """(R, C) tahmini + 1σ belirsizlik, RMSE, R²; τ = R·C."""
    d = kontrol(df)
    serbest = "T_amb_C" not in d.columns
    sol, res = _uydur(d, serbest)
    n, k = len(d), len(sol.x)
    r = sol.fun
    s2 = float(np.sum(r ** 2) / max(n - k, 1))
    try:
        cov = np.linalg.inv(sol.jac.T @ sol.jac) * s2
        sd = np.sqrt(np.diag(cov))
    except np.linalg.LinAlgError:
        sd = np.full(k, np.nan)
    y = d["T_C"].to_numpy()
    r2 = 1.0 - float(np.sum(r ** 2) / np.sum((y - y.mean()) ** 2))
    R, C = float(sol.x[0]), float(sol.x[1])
    tau = R * C
    tau_sd = float(np.sqrt((C * sd[0]) ** 2 + (R * sd[1]) ** 2)) if np.all(np.isfinite(sd[:2])) else float("nan")
    return {"R": R, "R_sd": float(sd[0]), "C": C, "C_sd": float(sd[1]), "tau_s": tau, "tau_sd": tau_sd,
            "T0_C": float(sol.x[2]), "T_amb_C": float(sol.x[3]) if k > 3 else None, "rmse": float(np.sqrt(np.mean(r ** 2))), "r2": r2,
            "n": n, "kalinti": r, "tahmin": y + r, "veri": d}


def capraz_dogrulama(df: pd.DataFrame) -> dict:
    """Isıtma fazına uydur -> soğuma fazını tahmin et, ve tersi. Bağımsız (eğitimde görülmemiş) RMSE."""
    d = kontrol(df)
    ac = d["P_W"] > 0
    if ac.all() or (~ac).all():
        raise ValueError("Çapraz doğrulama için hem ısıtma (P>0) hem soğuma (P=0) fazı gerekli.")
    sonuc = {}
    for ad, egit, test in (("isitma_uydur_soguma_tahmin", d[ac], d[~ac]), ("soguma_uydur_isitma_tahmin", d[~ac], d[ac])):
        if len(egit) < 10 or len(test) < 10:
            continue
        egit = egit.reset_index(drop=True)
        test = test.reset_index(drop=True)
        sol, _ = _uydur(egit, "T_amb_C" not in egit.columns)
        R, C = sol.x[0], sol.x[1]
        Ta = (sol.x[3] if len(sol.x) > 3 else (test["T_amb_C"].to_numpy() if "T_amb_C" in test.columns
                                               else float(np.nanmean(egit["T_amb_C"])) if "T_amb_C" in egit.columns else 20.0))
        tahmin = model_tahmin(test["zaman_s"], test["P_W"], Ta, R, C, float(test["T_C"].iloc[:3].mean()))
        e = tahmin - test["T_C"].to_numpy()
        sonuc[ad] = {"R": float(R), "C": float(C), "rmse_bagimsiz": float(np.sqrt(np.mean(e ** 2))),
                     "maks_hata": float(np.max(np.abs(e))), "n_egitim": len(egit), "n_test": len(test),
                     "test_zaman_s": test["zaman_s"].to_numpy(), "test_olcum": test["T_C"].to_numpy(), "test_tahmin": tahmin}
    return sonuc


def biot(h_W_m2K: float, L_m: float, k_W_mK: float) -> float:
    """Biot sayısı Bi = h·L/k. Bi < 0.1 ise lumped (tek düğüm) varsayımı makuldür."""
    return h_W_m2K * L_m / k_W_mK


def ornek_veri_uret(R: float = 2.0, C: float = 600.0, P: float = 6.0, T_amb: float = 22.0,
                    isitma_s: float = 3600.0, soguma_s: float = 3600.0, dt: float = 10.0,
                    sigma: float = 0.1, tohum: int = 3) -> pd.DataFrame:
    """SENTETİK örnek (boru hattını denemek için). GERÇEK DENEY DEĞİLDİR."""
    rng = np.random.default_rng(tohum)
    t = np.arange(0, isitma_s + soguma_s, dt)
    P_arr = np.where(t < isitma_s, P, 0.0)
    T = model_tahmin(t, P_arr, T_amb, R, C, T_amb) + rng.normal(0, sigma, len(t))
    df = pd.DataFrame({"zaman_s": t, "T_C": T.round(3), "P_W": P_arr, "T_amb_C": T_amb})
    df.attrs["sentetik"] = True
    return df


SIGMA = 5.670374419e-8
K0 = 273.15


def model_tahmin_fizik(zaman_s, P_W, T_amb_C, Gc, eA, C, T0_C):
    """C dT/dt = P - Gc (T - Ta) - eA sigma (T^4 - Ta^4); parçalı sabit P, RK4."""
    t = np.asarray(zaman_s, float)
    P = np.asarray(P_W, float)
    Ta = np.broadcast_to(np.asarray(T_amb_C, float), t.shape) + K0
    T = np.empty(len(t))
    T[0] = T0_C + K0
    for k in range(len(t) - 1):
        dt = t[k + 1] - t[k]
        p, ta = P[k], Ta[k]
        f = lambda x: (p - Gc * (x - ta) - eA * SIGMA * (x ** 4 - ta ** 4)) / C
        k1 = f(T[k])
        k2 = f(T[k] + 0.5 * dt * k1)
        k3 = f(T[k] + 0.5 * dt * k2)
        k4 = f(T[k] + dt * k3)
        T[k + 1] = T[k] + dt / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)
    return T - K0


def _fit(d, isinim, c_aralik, baslangic=None):
    t, P, y = d["zaman_s"].to_numpy(), d["P_W"].to_numpy(), d["T_C"].to_numpy()
    ta = d["T_amb_C"].to_numpy() if "T_amb_C" in d.columns else float(np.min(y))
    c0 = 2500.0 if c_aralik is None else float(np.mean(c_aralik))
    clo, chi = (50.0, 1e6) if c_aralik is None else c_aralik
    if isinim:
        lo, hi, xs = [0, 0, clo, y[0] - 5], [10, 1, chi, y[0] + 5], [0.01, 0.001, 100.0, 1.0]
        baslar = baslangic or [[0.02, 0.002, c0, y[0]], [0.005, 0.0005, c0, y[0]], [0.03, 1e-6, c0, y[0]]]
    else:
        lo, hi, xs = [0, clo, y[0] - 5], [10, chi, y[0] + 5], [0.01, 100.0, 1.0]
        baslar = [[0.03, c0, y[0]], [0.01, c0, y[0]]]

    def res(p):
        if isinim:
            return model_tahmin_fizik(t, P, ta, p[0], p[1], p[2], p[3]) - y
        return model_tahmin_fizik(t, P, ta, p[0], 0.0, p[1], p[2]) - y

    en_iyi = None
    for p0 in baslar:
        sol = least_squares(res, p0, bounds=(lo, hi), x_scale=xs)
        if en_iyi is None or sol.cost < en_iyi.cost:
            en_iyi = sol
    n, k = len(y), len(en_iyi.x)
    rss = float(np.sum(en_iyi.fun ** 2))
    return en_iyi, n * np.log(rss / n) + 2 * k, rss, ta


def fizik_uydur(df, c_aralik=None):
    """Işınımlı ve yalnız iletimli modelleri uydurup AIC ile karşılaştırır."""
    d = kontrol(df)
    s_r, aic_r, rss_r, ta = _fit(d, True, c_aralik)
    s_l, aic_l, rss_l, _ = _fit(d, False, c_aralik)
    n = len(d)
    s2 = rss_r / max(n - 4, 1)
    jtj = s_r.jac.T @ s_r.jac
    if np.linalg.cond(jtj) < 1e10:
        sd = np.sqrt(np.diag(np.linalg.inv(jtj) * s2))
    else:
        sd = np.full(4, np.nan)
    Gc, eA, C_, T0 = s_r.x
    t_ort = ta if np.isscalar(ta) else float(np.mean(ta))
    y = d["T_C"].to_numpy()
    iletim = Gc * (y + K0 - (t_ort + K0))
    isinim = eA * SIGMA * ((y + K0) ** 4 - (t_ort + K0) ** 4)
    pay = float(np.mean(isinim / np.maximum(iletim + isinim, 1e-12)))
    return {"Gc": float(Gc), "Gc_sd": float(sd[0]), "eA": float(eA), "eA_sd": float(sd[1]), "C": float(C_),
            "C_sd": float(sd[2]), "T0": float(T0), "G_dogrusal": float(s_l.x[0]), "C_dogrusal": float(s_l.x[1]),
            "aic_isinimli": float(aic_r), "aic_dogrusal": float(aic_l), "delta_aic": float(aic_l - aic_r),
            "rmse_isinimli": float(np.sqrt(rss_r / n)), "rmse_dogrusal": float(np.sqrt(rss_l / n)),
            "isinim_payi_ort": pay, "n": n, "veri": d,
            "tahmin_isinimli": y + s_r.fun, "tahmin_dogrusal": y + s_l.fun}


def termos_ornek_veri(Gc=0.012, eA=0.0025, C=2400.0, T0_C=85.0, T_amb=22.0, sure_s=86400.0, dt=120.0,
                      sigma=0.06, tohum=5):
    """SENTETİK: sıcak su dolu vakumlu kabın soğuması (ısıtıcı yok). Gerçek deney değildir."""
    rng = np.random.default_rng(tohum)
    t = np.arange(0, sure_s, dt)
    T = model_tahmin_fizik(t, np.zeros_like(t), T_amb, Gc, eA, C, T0_C) + rng.normal(0, sigma, len(t))
    df = pd.DataFrame({"zaman_s": t, "T_C": T.round(3), "P_W": 0.0, "T_amb_C": T_amb})
    df.attrs["sentetik"] = True
    return df


def guc_analizi(eA_listesi=(0.0, 0.0005, 0.001, 0.0025), T0_listesi=(35.0, 50.0, 65.0, 85.0), sigma=0.06,
                n=10, esik=10.0, tohum=100):
    """Deney tasarımı: ışınım bileşeni ΔAIC > eşik ile ne sıklıkla yakalanır?."""
    satirlar = []
    for eA in eA_listesi:
        for T0 in T0_listesi:
            alg = 0
            hata = []
            for i in range(n):
                d = termos_ornek_veri(eA=eA, T0_C=T0, sigma=sigma, tohum=tohum + i)
                r = fizik_uydur(d, c_aralik=(2200.0, 2600.0))
                alg += r["delta_aic"] > esik
                hata.append(r["eA"] - eA)
            satirlar.append({"eA_gercek": eA, "T0_C": T0, "algilama_orani": alg / n,
                             "eA_yanlilik": float(np.mean(hata)), "eA_std": float(np.std(hata))})
    return pd.DataFrame(satirlar)
