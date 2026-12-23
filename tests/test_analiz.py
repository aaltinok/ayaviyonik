"""Analiz katmanı testleri: ayar çarpanları, TID/kayan doz, E1/E2, yakınsama, Monte Carlo, FDIR, kutu deneyi,"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.analysis import convergence, fdir_analiz, kutu_deneyi, monte_carlo, sensitivity  # noqa: E402
from src.analysis.ortak import metrikler  # noqa: E402
from src.avionics import alarm_manager as AM  # noqa: E402
from src.avionics import fdir  # noqa: E402
from src.config import constants as C  # noqa: E402
from src.config import provenance  # noqa: E402
from src.config import thresholds as TH  # noqa: E402
from src.data import cache_manager  # noqa: E402
from src.analysis import hipotezler, literatur  # noqa: E402
from src.scenarios import comparator  # noqa: E402
from src.models import radiation, shielding, thermal  # noqa: E402
from src.scenarios import executor  # noqa: E402

VERI = cache_manager.veri_paketi()


def _al(**kw):
    ref = dict(t_ic_c=20.0, doz_msv_sa=0.06, bit_flip_dk=0.0, toz_aki=0.05, optik_verim=99.0,
               sensor_durumu="OK", asteroit_gozlem=False)
    ref.update(kw)
    return AM.degerlendir(**ref)


def test_ayar_birler_degisiklik_yapmaz():
    a = executor.calistir("R2", VERI).df
    b = executor.calistir("R2", VERI, ayar=dict(C.AYAR_VARSAYILAN)).df
    pd.testing.assert_frame_equal(a, b)


def test_ayar_gecersiz_anahtar():
    try:
        executor.calistir("T1", VERI, ayar={"yok": 1.0})
    except KeyError:
        return
    raise AssertionError("KeyError beklenirdi")


def test_ayar_yonleri():
    m0 = metrikler(executor.calistir("T2", VERI))
    assert metrikler(executor.calistir("T2", VERI, ayar={"R": 1.2}))["T_ic_son"] > m0["T_ic_son"]
    t5 = metrikler(executor.calistir("T5", VERI))["T_ic_max"]
    assert metrikler(executor.calistir("T5", VERI, ayar={"Q": 1.2}))["T_ic_max"] > t5
    r2 = metrikler(executor.calistir("R2", VERI))
    assert metrikler(executor.calistir("R2", VERI, ayar={"spe": 0.0}))["t_R2_sa"] != r2["t_R2_sa"]
    assert np.isnan(metrikler(executor.calistir("R2", VERI, ayar={"spe": 0.0}))["t_R2_sa"])
    assert metrikler(executor.calistir("R2", VERI, ayar={"see_k": 2.0}))["bit_flip_toplam"] > r2["bit_flip_toplam"]


def test_kalkan_sadece_spe_dozunu_azaltir():
    d0 = executor.calistir("R2", VERI).df
    d1 = executor.calistir("R2", VERI, ayar={"kalkan_gcm2": 10.0}).df
    f = float(np.exp(-10.0 / C.KALKAN_X0_GCM2))
    assert d1["doz_hizi_msv_sa"].max() < d0["doz_hizi_msv_sa"].max() * 0.5
    gcr0 = d0["doz_hizi_msv_sa"].iloc[0]
    assert abs(d1["doz_hizi_msv_sa"].iloc[0] - gcr0) < 1e-9
    assert abs(radiation.kalkan_faktoru(10.0) - f) < 1e-12 and radiation.kalkan_faktoru(0.0) == 1.0


def test_tid_dogru_donusum():
    n = 1440
    tid = radiation.tid_krad(np.full(n, 0.057), np.zeros(n), 60.0)
    beklenen = 0.057 * n * 60 / 3600 / C.KALITE_GCR / 1000 * C.GY_KRAD
    assert abs(tid[-1] - beklenen) < 1e-12 and abs(beklenen - 3.18e-5) < 1e-6
    assert radiation.tid_krad(np.zeros(5), np.ones(5), 3600.0)[-1] > 0


def test_tid_mertebesi_gorevde_ihmal_edilebilir():
    df = executor.calistir("R2", VERI).df
    assert df["tid_krad"].iloc[-1] < 0.05 * C.TID_TOLERANS_KRAD
    assert "E1" not in "".join(df["aktif_alarmlar"].unique())


def test_kayan_doz():
    kum = radiation.birikimli_doz(np.full(100, 1.0), 3600.0)
    assert np.allclose(radiation.kayan_doz(kum, 3600.0, 30), kum)
    k1 = radiation.kayan_doz(kum, 3600.0, 1)
    assert abs(k1[-1] - 24.0) < 1e-9 and abs(k1[10] - kum[10]) < 1e-9


def test_e1_e2_alarmlari():
    tol = C.TID_TOLERANS_KRAD
    assert _al(tid_krad=0.49 * tol) == []
    assert _al(tid_krad=0.5 * tol) == ["E1"]
    assert _al(tid_krad=0.8 * tol) == ["E2"]
    on = {k: a.oncelik for k, a in AM.KATALOG.items()}
    assert on["R4"] < on["E2"] < on["T4"] and on["R4U"] < on["E1"] < on["T6"]
    assert len(set(on.values())) == len(on)


def test_yakinsama_hata_dt_ile_azalir():
    y = convergence.yakinsama(VERI, senaryolar=["T4"], dt_listesi=[15, 60, 300, 600])
    assert y["T_hata_maks_K"].is_monotonic_increasing and y["T_hata_maks_K"].max() < 0.2
    assert y["doz_hata_bagil_pct"].is_monotonic_increasing
    g = y[y["dt_s"] == 60]
    assert g["T_hata_maks_K"].iloc[0] < 0.02


def test_tohum_mc_poisson_tutarli():
    r = monte_carlo.tohum_mc(VERI, "R2", n=40)
    assert abs(r["z_ort"]) < 4 and r["p2_5"] <= r["ort"] <= r["p97_5"]
    assert 0.6 < r["std"] / r["teorik_std"] < 1.5


def test_parametre_mc_tekrarlanabilir_ve_olasiliklar():
    a = monte_carlo.parametre_mc(VERI, "T4", n=6, tohum=3)
    b = monte_carlo.parametre_mc(VERI, "T4", n=6, tohum=3)
    pd.testing.assert_frame_equal(a, b)
    assert monte_carlo.alarm_olasiliklari(a).set_index("alarm").loc["T4", "olasilik_pct"] == 100.0
    rng = np.random.default_rng(0)
    ornek = pd.DataFrame([monte_carlo.cek(rng) for _ in range(4000)])
    assert abs(ornek["baz_doz"].std() - 10.6 / 57.1) < 0.01
    assert abs(ornek["R"].median() - 1.0) < 0.02


def test_hassasiyet_kalkan_taramasi_tekduze():
    k = sensitivity.kalkan_taramasi(VERI, kalinliklar=(0, 5, 20))
    assert k["kum_doz"].is_monotonic_decreasing and k["doz_max"].is_monotonic_decreasing


def test_gozlemci_ve_cusum_saglam_sensorde_sessiz():
    rng = np.random.default_rng(1)
    g = fdir_analiz.gercek_senaryo(VERI, rng, "gecis")
    y = g["T_gercek_K"] + rng.normal(0, fdir_analiz.SIGMA_OLCUM_K, len(g["t"]))
    _, nu = fdir.gozlemci_calistir(y, g["T_ort_nom_K"], g["Q_nom_W"], sigma_olcum=fdir_analiz.SIGMA_OLCUM_K)
    assert abs(nu.mean()) < 0.5 and 0.5 < nu.std() < 1.8
    assert fdir.ilk_asma(fdir.cusum(nu, fdir_analiz.KAPPA), 14) is None


def test_sicrama_hizla_tespit_ve_esik_kacirir():
    d = fdir_analiz.fdir_mc(VERI, "gecis", n=8, tohum=2)
    o = fdir_analiz.fdir_ozet(d).set_index(["yontem", "ariza"])
    assert o.loc[("cusum_14", "sicrama_5"), "tespit_olasiligi_pct"] == 100.0
    assert o.loc[("cusum_14", "sicrama_5"), "gecikme_medyan_dk"] < 10
    assert o.loc[("esik", "sicrama_5"), "tespit_olasiligi_pct"] == 0.0
    assert o.loc[("cusum_14", "sicrama_5"), "yanlis_alarm_pct"] == 0.0


def test_dropout_tahmin_model_daha_iyi_uzun_kesintide():
    k = fdir_analiz.kesinti_tahmin(VERI, n=40).set_index(["sure_dk", "yontem"])
    assert k.loc[(240, "model"), "rmse_K"] < 0.6 * k.loc[(240, "son_deger"), "rmse_K"]


def test_gozlemci_nan_olcumde_tahmin_yapar():
    g = fdir.SicaklikGozlemcisi(C.R_YALITIM_NOMINAL, C.ISIL_KAPASITE, 60.0, T0_K=293.15)
    g.adim(293.15, 250.0, 50.0)
    T, nu = g.adim(float("nan"), 250.0, 50.0)
    assert np.isfinite(T) and nu == 0.0


def test_kutu_deneyi_geri_kazanim():
    z = []
    for sd in range(12):
        r = kutu_deneyi.uydur(kutu_deneyi.ornek_veri_uret(tohum=sd))
        z.append(((r["R"] - 2.0) / r["R_sd"], (r["C"] - 600.0) / r["C_sd"]))
    z = np.array(z)
    assert np.abs(z.mean(axis=0)).max() < 1.0 and z.std(axis=0).max() < 1.8
    cv = kutu_deneyi.capraz_dogrulama(kutu_deneyi.ornek_veri_uret())
    assert set(cv) == {"isitma_uydur_soguma_tahmin", "soguma_uydur_isitma_tahmin"}
    assert all(v["rmse_bagimsiz"] < 0.2 for v in cv.values())


def test_kutu_deneyi_hatali_veri():
    d = kutu_deneyi.ornek_veri_uret()
    for kotu in (d.drop(columns=["P_W"]), d.head(5), d.assign(zaman_s=0.0)):
        try:
            kutu_deneyi.uydur(kotu)
        except ValueError:
            continue
        raise AssertionError("ValueError beklenirdi")
    try:
        kutu_deneyi.capraz_dogrulama(d.assign(P_W=6.0))
    except ValueError:
        pass
    else:
        raise AssertionError("tek fazlı veri reddedilmeliydi")
    assert kutu_deneyi.biot(10, 0.02, 200) < 0.1 < kutu_deneyi.biot(10, 0.05, 0.2)


def test_provenance_tutarli():
    t = provenance.tablo()
    assert t["anahtar"].is_unique and set(t["sinif"]) <= set(provenance.SINIFLAR)
    for r in t.itertuples():
        kaynak = getattr(C, r.anahtar, None)
        kaynak = getattr(TH, r.anahtar, None) if kaynak is None else kaynak
        assert kaynak is not None, f"{r.anahtar} constants/thresholds içinde yok"
        assert abs(float(kaynak) - float(r.deger)) < 1e-12, r.anahtar
    olcum = t[t["sinif"] == "ÖLÇÜM"]
    assert len(olcum) >= 2 and (olcum["durum"] == "DOĞRULANDI").all()
    assert set(provenance.HASSASIYET_ESLEME) == set(sensitivity.PARAMETRELER)
    assert provenance.sinif_of("R") == "KALİBRASYON" and provenance.sinif_of("baz_doz") == "ÖLÇÜM"


def test_bethe_menzil_pstar_ile_uyumlu():
    assert abs(float(shielding.menzil(10, "su")) / 0.1230 - 1) < 0.03
    assert abs(float(shielding.menzil(100, "su")) / 7.718 - 1) < 0.01


def test_menzil_monoton_ve_ters_fonksiyon():
    e = np.geomspace(1.0, 2000.0, 60)
    r = shielding.menzil(e, "al")
    assert np.all(np.diff(r) > 0)
    assert np.allclose(shielding.enerji_menzilden(r, "al"), e, rtol=2e-3)
    assert shielding.durdurma_gucu(100.0, "al") < shielding.durdurma_gucu(10.0, "al")


def test_kalkan_doz_carpani_fizigi():
    assert shielding.doz_carpani(0.0) == 1.0
    xs = [1, 2, 5, 10, 20]
    for g in (2.0, 3.0, 4.0):
        d = [shielding.doz_carpani(x, g) for x in xs]
        assert all(a > b for a, b in zip(d, d[1:]))
    assert shielding.doz_carpani(5, 2.0) > shielding.doz_carpani(5, 3.0) > shielding.doz_carpani(5, 4.0)
    assert abs(shielding.en_dusuk_enerji(5.0) - 68.0) < 3.0
    assert float(shielding.cikis_enerjisi(shielding.en_dusuk_enerji(5.0) * 0.99, 5.0)) == 0.0


def test_kalkan_modeli_secimi_yurutucude():
    a = executor.calistir("R2", VERI, ayar={"kalkan_gcm2": 5.0, "kalkan_model": 1.0, "gamma": 3.0}).df
    b = executor.calistir("R2", VERI, ayar={"kalkan_gcm2": 5.0}).df
    assert a["doz_hizi_msv_sa"].max() < b["doz_hizi_msv_sa"].max()


def test_fiziksel_termal_model():
    d0 = executor.calistir("T6", VERI).df
    d1 = executor.calistir("T6", VERI, ayar={"isil_model": 1.0, "f_rad": 0.0}).df
    assert float(np.abs(d0["T_ic_C"] - d1["T_ic_C"]).max()) < 1e-6
    soc = [executor.calistir("T6", VERI, ayar={"isil_model": 1.0, "f_rad": f}).df["soc_pct"].iloc[-1] for f in (0.0, 0.5, 1.0)]
    assert soc[0] < soc[1] < soc[2]
    g, k = thermal.kayip_katsayilari(0.5)
    ref = (293.15 - 67.2) / C.R_YALITIM_NOMINAL
    toplam = g * (293.15 - 67.2) + k * (293.15 ** 4 - 67.2 ** 4)
    assert abs(toplam - ref) < 1e-9


def test_termos_uydurma_isinimi_ayirt_eder():
    r = kutu_deneyi.fizik_uydur(kutu_deneyi.termos_ornek_veri(eA=0.0025), c_aralik=(2200, 2600))
    assert r["delta_aic"] > 10 and abs(r["eA"] / 0.0025 - 1) < 0.1 and 0.4 < r["isinim_payi_ort"] < 0.8
    r0 = kutu_deneyi.fizik_uydur(kutu_deneyi.termos_ornek_veri(eA=0.0, tohum=2), c_aralik=(2200, 2600))
    assert r0["delta_aic"] < 10 and r0["eA"] < 2e-4
    dusuk = kutu_deneyi.fizik_uydur(kutu_deneyi.termos_ornek_veri(eA=0.0025, T0_C=30.0), c_aralik=(2200, 2600))
    assert dusuk["delta_aic"] < r["delta_aic"]


def test_termos_guc_analizi_kucuk():
    g = kutu_deneyi.guc_analizi(eA_listesi=(0.0, 0.0025), T0_listesi=(35.0, 85.0), n=3)
    d = g.set_index(["eA_gercek", "T0_C"])["algilama_orani"]
    assert d[(0.0, 85.0)] == 0.0 and d[(0.0025, 85.0)] == 1.0


def test_hipotezler_yapisi_ve_kanit():
    assert [h["id"] for h in hipotezler.HIPOTEZLER] == ["H1", "H2", "H3", "H4", "H5", "H6"]
    for h in hipotezler.HIPOTEZLER:
        for alan in ("gozlem", "h0", "h1", "tahmin", "curutme", "yontem", "karistirici", "durum"):
            assert h[alan].strip(), (h["id"], alan)
    k = hipotezler.kanit_uret(VERI, kaydet=False)
    assert k["h4"]["t_R4U"] < k["h4"]["t_R4"] and k["h4"]["doz_max"] < TH.DOZ_HIZI_SARI
    assert k["h6"][0]["t6_soc_son"] < k["h6"][-1]["t6_soc_son"]
    assert k["h3"]["gamma"]["2.0"][2] > k["h3"]["gamma"]["4.0"][2]
    for h in hipotezler.HIPOTEZLER:
        assert "Kanıt henüz" not in hipotezler.kanit_metni(h["id"], k) or h["id"] in ("H1", "H2", "H5")
    assert "H6" in hipotezler.markdown(k)


def test_r5_tarihsel_olcek():
    d = executor.calistir("R5", VERI).df
    assert 1100 < d["birikimli_doz_msv"].iloc[-1] < 1500
    assert {"R2", "R4"} <= comparator.gorulen_alarmlar(d)
    assert d["tid_krad"].iloc[-1] < 0.05 * C.TID_TOLERANS_KRAD
    assert comparator.dogrula(executor.calistir("R5", VERI))[0]


def test_literatur_tablosu():
    t = literatur.tablo(VERI)
    gecerli = {"Tutarlı", "Sapma", "Girdiden türetildi", "Bilgi", "Karşılaştırılamaz", "Teyit bekliyor"}
    assert set(t["durum"]) <= gecerli
    ogle = t[t["büyüklük"].str.contains("öğle")].iloc[0]
    assert ogle["durum"] == "Tutarlı"
    kalkan = t[t["büyüklük"].str.contains("kalkan")]
    assert len(kalkan) == 3 and (kalkan["durum"] == "Karşılaştırılamaz").all()
    assert "Sapma" in set(t["durum"])
    assert "| Büyüklük |" in literatur.markdown(t)


def test_sekiller_uretilir():
    try:
        import matplotlib  # noqa: F401
    except ImportError:
        return
    import tempfile
    from src.analysis import sekiller
    with tempfile.TemporaryDirectory() as d:
        yollar = sekiller.uret(Path(d))
        assert len(yollar) == 11 and all(y.stat().st_size > 20_000 for y in yollar)


if __name__ == "__main__":
    n = 0
    for ad, fn in sorted(globals().items()):
        if ad.startswith("test_") and callable(fn):
            fn()
            n += 1
            print("OK", ad)
    print(f"\n{n}/{n} test geçti.")
