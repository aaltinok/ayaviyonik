"""Protonlar için Bethe-Bloch durdurma gücü, CSDA menzili ve kalkan arkası doz çarpanı."""
from functools import lru_cache

import numpy as np

ME = 0.51099895
MP = 938.27208816
K = 0.307075
P_US = 1.77
E_ALT = 2.0

MALZEME = {
    "al": (13 / 26.9815385, 166e-6),
    "si": (14 / 28.0855, 173e-6),
    "su": (0.55509, 75e-6),
}


def _bethe(E, malzeme):
    za, i_ort = MALZEME[malzeme]
    g = 1.0 + E / MP
    b2 = 1.0 - 1.0 / g ** 2
    tmax = 2 * ME * b2 * g ** 2 / (1 + 2 * g * ME / MP + (ME / MP) ** 2)
    return K * za / b2 * (0.5 * np.log(2 * ME * b2 * g ** 2 * tmax / i_ort ** 2) - b2)


def durdurma_gucu(E, malzeme="al"):
    E = np.asarray(E, float)
    s = _bethe(np.maximum(E, E_ALT), malzeme)
    alt = _bethe(E_ALT, malzeme) * (np.maximum(E, 1e-6) / E_ALT) ** (1 - P_US)
    return np.where(E >= E_ALT, s, alt)


@lru_cache(maxsize=8)
def _tablo(malzeme):
    e = np.geomspace(E_ALT, 5000.0, 4000)
    s = _bethe(e, malzeme)
    r = np.concatenate([[0.0], np.cumsum(0.5 * (1 / s[1:] + 1 / s[:-1]) * np.diff(e))])
    r += E_ALT / (P_US * _bethe(E_ALT, malzeme))
    return e, r


def menzil(E, malzeme="al"):
    E = np.asarray(E, float)
    e, r = _tablo(malzeme)
    r_alt = r[0] * (np.maximum(E, 1e-6) / E_ALT) ** P_US
    return np.where(E >= E_ALT, np.interp(E, e, r), r_alt)


def enerji_menzilden(R, malzeme="al"):
    R = np.asarray(R, float)
    e, r = _tablo(malzeme)
    e_alt = E_ALT * (np.maximum(R, 0.0) / r[0]) ** (1 / P_US)
    return np.where(R >= r[0], np.interp(R, r, e), e_alt)


def cikis_enerjisi(E, x, malzeme="al"):
    kalan = menzil(E, malzeme) - x
    return np.where(kalan > 0, enerji_menzilden(np.maximum(kalan, 0.0), malzeme), 0.0)


def en_dusuk_enerji(x, malzeme="al"):
    """x g/cm2 kalkanı geçebilen protonun en küçük enerjisi [MeV]."""
    return float(enerji_menzilden(x, malzeme))


def doz_carpani(x, gamma=3.0, emin=10.0, emax=1000.0, kalkan="al", hedef="si", n=600):
    """D(x)/D(0): E^-gamma tayfı için kalkan arkasında silikonda soğurulan doz oranı."""
    e = np.geomspace(emin, emax, n)
    w = e ** (1.0 - gamma)
    ec = cikis_enerjisi(e, x, kalkan)
    d0 = np.sum(w * durdurma_gucu(e, hedef))
    d = np.sum(np.where(ec > 0, w * durdurma_gucu(np.maximum(ec, 1e-3), hedef), 0.0))
    return float(d / d0)
