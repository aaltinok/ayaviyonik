"""Zaman adımı yakınsama analizi."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.scenarios import executor

DT_LISTESI = [15, 30, 60, 120, 300, 600]
SENARYOLAR = ["T1", "T3", "T4", "T5", "R2"]


def yakinsama(veri: dict, senaryolar=SENARYOLAR, dt_listesi=DT_LISTESI) -> pd.DataFrame:
    dt_ref = dt_listesi[0]
    kaba = dt_listesi[-1]
    satirlar = []
    for sid in senaryolar:
        ref = executor.calistir(sid, veri, dt=dt_ref).df
        idx_ref = slice(0, None, int(kaba / dt_ref))
        T_ref = ref["T_ic_C"].to_numpy()[idx_ref]
        D_ref = ref["birikimli_doz_msv"].to_numpy()[idx_ref]
        for dt in dt_listesi[1:]:
            d = executor.calistir(sid, veri, dt=dt).df
            idx = slice(0, None, int(kaba / dt))
            T, D = d["T_ic_C"].to_numpy()[idx], d["birikimli_doz_msv"].to_numpy()[idx]
            n = min(len(T), len(T_ref))
            satirlar.append({
                "senaryo": sid, "dt_s": dt,
                "T_hata_maks_K": float(np.max(np.abs(T[:n] - T_ref[:n]))),
                "doz_hata_bagil_pct": float(abs(D[n - 1] - D_ref[n - 1]) / max(abs(D_ref[n - 1]), 1e-12) * 100),
            })
    df = pd.DataFrame(satirlar)
    df = df.sort_values(["senaryo", "dt_s"]).reset_index(drop=True)
    for kol, ad in (("T_hata_maks_K", "mertebe_T"), ("doz_hata_bagil_pct", "mertebe_doz")):
        df[ad] = np.nan
        for sid, g in df.groupby("senaryo"):
            e, h = g[kol].to_numpy(), g["dt_s"].to_numpy(float)
            for i in range(1, len(e)):
                if e[i - 1] > 1e-12 and e[i] > 1e-12:
                    df.loc[g.index[i], ad] = float(np.log(e[i] / e[i - 1]) / np.log(h[i] / h[i - 1]))
    return df
