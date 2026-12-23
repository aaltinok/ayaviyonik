"""Birim ve entegrasyon testleri.  Çalıştırma:  pytest -q   (veya)  python tests/test_models.py"""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.avionics import alarm_manager as AM                      # noqa: E402
from src.config import constants as C                              # noqa: E402
from src.config import thresholds as TH                            # noqa: E402
from src.data import loader, preprocessor                          # noqa: E402
from src.models import dust, power, radiation, sensor_fault, thermal   # noqa: E402
from src.scenarios import comparator, definitions, executor        # noqa: E402

VERI = preprocessor.hepsini_isle(yaz=False)
K0 = 273.15


def test_termal_analitik_cozum():
    """Sabit girdide sayısal sonuç T_denge + (T0-T_denge)exp(-t/tau) ile eşleşmeli."""
    n = 1000
    ts = np.full(n, 300.0)
    d = thermal.coz(ts, np.full(n, 1.5), np.full(n, 50.0), t0_c=20.0)
    t_ort = thermal.etkin_ortam_sicakligi(np.array([300.0]))[0]
    t_denge = t_ort + 50 * 1.5
    tau = 1.5 * C.ISIL_KAPASITE
    beklenen = t_denge + (293.15 - t_denge) * np.exp(-(n - 1) * C.DT / tau)
    assert abs(d["T_ic_K"].iloc[-1] - beklenen) < 1e-6


def test_termal_denge_noktasinda_net_isi_sifir():
    ts = np.full(5, 300.0)
    t_ort = thermal.etkin_ortam_sicakligi(ts)[0]
    t0 = t_ort + 50 * 1.5 - K0
    d = thermal.coz(ts, np.full(5, 1.5), np.full(5, 50.0), t0_c=t0)
    assert np.allclose(d["Q_net_W"], 0, atol=1e-9)


def test_termal_dt_bagimsiz_kararli():
    """Çok büyük dt'de bile (analitik adım) taşma/negatif sıcaklık olmamalı."""
    n = 50
    d = thermal.coz(np.full(n, 95.0), np.full(n, 0.5), np.full(n, 50.0), dt=3600.0)
    assert (d["T_ic_K"] > 0).all() and np.isfinite(d["T_ic_K"]).all()


def test_dusuk_R_daha_cok_soguma():
    n = 600
    ts = np.full(n, 95.0)
    iyi = thermal.coz(ts, np.full(n, 1.5), np.full(n, 50.0))["T_ic_C"].iloc[-1]
    kotu = thermal.coz(ts, np.full(n, 0.5), np.full(n, 50.0))["T_ic_C"].iloc[-1]
    assert kotu < iyi


def test_termal_girdi_dogrulama():
    try:
        thermal.coz(np.ones(3), np.array([1, 1, 0.0]), np.ones(3))
    except ValueError:
        return
    raise AssertionError("R<=0 için ValueError beklenirdi")


def test_diviner_egri_degerleri():
    e = VERI["termal"]
    assert 385 <= e["T_K"].max() <= 395 and 90 <= e["T_K"].min() <= 100


def test_bit_flip_poisson_ortalamasi():
    n = 200_000
    t = np.arange(n) * 60.0
    doz = np.full(n, 20.0)
    f = radiation.bit_flip(doz, t, 60)
    assert abs(f.mean() - (C.SEE_LAMBDA0 + C.SEE_K * 20.0)) < 0.03


def test_bit_flip_tekrarlanabilir():
    t = np.arange(1000) * 60.0
    doz = np.full(1000, 5.0)
    assert (radiation.bit_flip(doz, t, 60, tohum=1) == radiation.bit_flip(doz, t, 60, tohum=1)).all()
    assert (radiation.bit_flip(doz, t, 60, tohum=1) != radiation.bit_flip(doz, t, 60, tohum=2)).any()


def test_birikimli_doz_sabit_hiz():
    d = radiation.birikimli_doz(np.full(61, 60.0), 60)
    assert abs(d[-1] - 61 * 1.0) < 1e-9


def test_optik_verim_monoton_azalir_ve_kayip_orani():
    t = np.arange(0, 24 * 3600 + 1, 60.0)
    eta = dust.optik_verim(dust.toz_akisi(t, True))
    assert (np.diff(eta) <= 0).all()
    assert 13 <= 100 - eta[-1] <= 17


def test_sensor_kesintisi_son_gecerli_deger():
    t = np.arange(0, 2000, 60.0)
    x = np.linspace(100, 200, len(t))
    y, durum = sensor_fault.uygula(x, t, 1200, 300)
    i0 = int(1200 // 60)
    assert durum[i0] == "KESİNTİ" and durum[i0 + 3] == "TAHMİNİ" and durum[i0 + 5] == "OK"
    assert y[i0 + 3] == x[i0 - 1] and y[i0 + 5] == x[i0 + 5]


def _al(**kw):
    a = dict(t_ic_c=20, doz_msv_sa=0.06, bit_flip_dk=0, toz_aki=0.05, optik_verim=99,
             sensor_durumu="OK", asteroit_gozlem=False)
    a.update(kw)
    return AM.degerlendir(**a)


def test_alarm_nominal_bos():
    assert _al() == []


def test_alarm_oncelik_siralamasi():
    aktif = _al(t_ic_c=-20, doz_msv_sa=TH.DOZ_HIZI_KIRMIZI * 1.5, toz_aki=0.9, sensor_durumu="TAHMİNİ",
                asteroit_gozlem=True)
    assert aktif[0] == "R2" and aktif.index("T4") < aktif.index("C2") < aktif.index("S1") < aktif.index("C1")
    ust, digerleri = AM.en_yuksek(aktif)
    assert ust.kod == "R2" and "R2" not in [d.kod for d in digerleri]


def test_alarm_histerezis():
    k = TH.DOZ_HIZI_KIRMIZI
    assert "R2" not in _al(doz_msv_sa=k * 0.95)
    assert "R2" in AM.degerlendir(20, k * 0.95, 0, 0.05, 99, "OK", False, {"R2"})
    assert "R2" not in AM.degerlendir(20, k * 0.85, 0, 0.05, 99, "OK", False, {"R2"})


def test_alarm_seviyeleri():
    assert AM.seviye_etiketi([]) == "YEŞİL"
    assert AM.seviye_etiketi(["C1"]) == "MAVİ"
    assert AM.seviye_etiketi(["C1", "T2"]) == "SARI"
    assert AM.seviye_etiketi(["T2", "T4"]) == "KIRMIZI"


def test_loader_dosya_yok():
    try:
        loader.yukle_diviner(Path("/tmp/yok_boyle_dosya.csv"))
    except FileNotFoundError:
        return
    raise AssertionError("FileNotFoundError beklenirdi")


def test_loader_bozuk_veri():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "x.csv"
        p.write_text("local_time_h,tbol_K\n1,abc\n2,def\n3,ghi\n", encoding="utf-8")
        try:
            loader.yukle_diviner(p)
        except ValueError:
            pass
        else:
            raise AssertionError("ValueError beklenirdi")
        j = Path(d) / "c.json"
        j.write_text("{bozuk", encoding="utf-8")
        try:
            loader.yukle_cad(j)
        except ValueError:
            return
        raise AssertionError("bozuk JSON için ValueError beklenirdi")


def test_loader_fiziksel_aralik_disi():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "x.csv"
        pd.DataFrame({"local_time_h": np.arange(20.0), "tbol_K": np.full(20, 9999.0)}).to_csv(p, index=False)
        try:
            loader.yukle_diviner(p)
        except ValueError:
            return
        raise AssertionError("aralık dışı sıcaklık için ValueError beklenirdi")


def test_loader_alternatif_sutun_adlari_ve_birim():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "c.csv"
        pd.DataFrame({"time": pd.date_range("2012-01-01", periods=5, freq="h"),
                      "dose_rate_usv_h": [57.0] * 5}).to_csv(p, index=False)
        df = loader.yukle_crater_baz(p)
        assert abs(df["doz_hizi_msv_sa"].iloc[0] - 0.057) < 1e-9


def test_tum_senaryolar_beklenen_sonucla_uyumlu():
    sonuclar = comparator.hepsini_calistir(VERI)
    assert set(sonuclar) == {"T1", "T2", "T3", "T4", "T5", "R1", "R2", "R3", "C1", "C2", "C3", "S1",
                             "T6", "T7", "R4", "R5"}
    for sid, r in sonuclar.items():
        ok, sorun = comparator.dogrula(r)
        assert ok, f"{sid}: {sorun}"


def test_c3_r2_oncelikli():
    r = executor.calistir("C3", VERI)
    coklu = r.df[r.df["aktif_alarmlar"].str.contains("R2;")]
    assert len(coklu) > 0 and (coklu["alarm"] == "R2").all()
    assert r.df["aktif_alarmlar"].str.contains("T4").any() and r.df["aktif_alarmlar"].str.contains("C2").any()


def test_plan_cikti_bicimi():
    d = executor.calistir("T1", VERI).as_dict()
    assert set(d) == {"zaman", "T_ic", "doz", "bit_flip", "alarm"}
    assert len({len(v) for v in d.values()}) == 1


def test_olay_gunlugu_dolu_ve_sirali():
    r = executor.calistir("S1", VERI)
    assert {"SENSÖR", "ALARM", "ALARM SONU"} <= set(r.olaylar["tur"])
    assert r.olaylar["t_s"].is_monotonic_increasing


def test_tekrarlanabilirlik():
    a, b = executor.calistir("R3", VERI), executor.calistir("R3", VERI)
    assert (a.df["bit_flip"] == b.df["bit_flip"]).all()


def test_kenar_cubugu_secimi():
    assert definitions.coz_secim("Aydınlık", "Nominal")[0] == "T1"
    assert definitions.coz_secim("Karanlık", "Termal Arıza")[0] == "T4"
    sid, tanim = definitions.coz_secim("Aydınlık", "Radyasyon")
    assert sid == "R2*" and tanim["ortam"] == "aydinlik"
    r = executor.calistir(sid, VERI, tanim)
    assert r.df["doz_hizi_msv_sa"].max() > TH.DOZ_HIZI_KIRMIZI


def test_bilinmeyen_ariza_tipi():
    try:
        definitions.normalize("X", {"ortam": "karanlik", "fault": {"tip": "yok"}})
    except ValueError:
        return
    raise AssertionError("ValueError beklenirdi")


def test_isitici_histerezis_ve_kilit():
    b = power.IsiticiBatarya(kapasite_wh=1000.0, guc_w=100.0, ac_c=5.0, kapa_c=10.0, kesme_pct=10.0)
    assert b.adim(20.0, 50.0, 3600) == 0.0 and abs(b.enerji_wh - 950.0) < 1e-9
    assert b.adim(4.0, 50.0, 3600) == 100.0
    assert b.adim(7.0, 50.0, 3600) == 100.0
    assert b.adim(11.0, 50.0, 3600) == 0.0
    for _ in range(20):
        b.adim(0.0, 50.0, 3600)
    assert b.kilitli and b.adim(0.0, 50.0, 3600) == 0.0 and b.enerji_wh >= 0.0
    assert b.soc_pct <= 10.0


def test_isitici_girdi_dogrulama():
    for kw in ({"kapasite_wh": 0}, {"kapasite_wh": 100, "ac_c": 10, "kapa_c": 5}):
        try:
            power.IsiticiBatarya(**kw)
        except ValueError:
            continue
        raise AssertionError("ValueError beklenirdi")


def test_isiticisiz_termal_geriye_donuk_uyumlu():
    n = 500
    ts, r, q = np.full(n, 300.0), np.full(n, 1.5), np.full(n, 50.0)
    a = thermal.coz(ts, r, q)
    assert (a["Q_isitici_W"] == 0).all() and a["soc_pct"].isna().all() and not a["isitici_kilitli"].any()
    b = thermal.coz(ts, r, q, isitici=power.IsiticiBatarya(kapasite_wh=1e6))
    assert np.allclose(a["T_ic_K"], b["T_ic_K"], atol=1e-12)


def test_birikimli_doz_alarmi():
    lim = TH.BIRIKIMLI_DOZ_LIMIT_MSV
    assert not {"R4", "R4U"} & set(_al(birikimli_doz_msv=lim * 0.49))
    assert _al(birikimli_doz_msv=lim * 0.5) == ["R4U"]
    assert _al(birikimli_doz_msv=lim * 1.0) == ["R4"]
    assert AM.degerlendir(20, 0.06, 0, 0.05, 99, "OK", False) == []


def test_enerji_alarmlari():
    assert _al(soc_pct=50.0) == [] and _al(soc_pct=None) == []
    assert _al(soc_pct=TH.BATARYA_SARI_PCT - 1) == ["P1"]
    assert _al(soc_pct=5.0, isitici_kilitli=True) == ["P2"]


def test_alarm_oncelikleri_benzersiz_ve_plan_sirasi_korunur():
    on = {k: a.oncelik for k, a in AM.KATALOG.items()}
    assert len(set(on.values())) == len(on)
    assert on["R2"] < on["T4"] < on["T5"] < on["C2"] < on["S1"] < on["C1"]
    assert on["R2"] < on["R4"] < on["T4"] and on["T5"] < on["P2"] < on["R3"]
    assert AM.KATALOG["R4"].seviye == "KIRMIZI" and AM.KATALOG["R4U"].seviye == "SARI"
    assert AM.KATALOG["P2"].seviye == "KIRMIZI" and AM.KATALOG["P1"].seviye == "SARI"


def test_t6_isitici_geceyi_tasir():
    r = executor.calistir("T6", VERI)
    df = r.df
    assert df["T_ic_C"].min() > TH.T_IC_SARI_ALT
    assert not df["isitici_kilitli"].any()
    assert TH.BATARYA_SARI_PCT > df["soc_pct"].iloc[-1] > C.BATARYA_KESME_PCT
    assert "P1" in comparator.gorulen_alarmlar(df) and "P2" not in comparator.gorulen_alarmlar(df)
    assert (df["Q_isitici_W"] > 0).any()


def test_t7_batarya_yetersiz_isitici_kilitlenir():
    df = executor.calistir("T7", VERI).df
    g = lambda k: float(df.loc[df["aktif_alarmlar"].str.contains(rf"(?:^|;){k}(?:;|$)"), "zaman_saat"].iloc[0])  # noqa: E731
    assert g("P1") < g("P2") < g("T4")
    assert df["isitici_kilitli"].iloc[-1] and df["Q_isitici_W"].iloc[-1] == 0.0
    assert df["T_ic_C"].iloc[-1] < TH.T_IC_KIRMIZI_ALT
    assert df["soc_pct"].min() >= 0.0


def test_r4_sessiz_birikim_hiz_alarmlari_susar_birikimli_yakalar():
    df = executor.calistir("R4", VERI).df
    gorulen = comparator.gorulen_alarmlar(df)
    assert df["doz_hizi_msv_sa"].max() < TH.DOZ_HIZI_SARI
    assert not {"R2", "R2U"} & gorulen and {"R4U", "R4"} <= gorulen
    g = lambda k: float(df.loc[df["aktif_alarmlar"].str.contains(rf"(?:^|;){k}(?:;|$)"), "zaman_saat"].iloc[0])  # noqa: E731
    assert g("R4U") < g("R4")
    assert df["birikimli_doz_msv"].iloc[-1] > TH.BIRIKIMLI_DOZ_LIMIT_MSV


def test_r2_birikimli_uyari_da_gorulur():
    gorulen = comparator.gorulen_alarmlar(executor.calistir("R2", VERI).df)
    assert "R2" in gorulen and "R4U" in gorulen and "R4" not in gorulen


def test_ilk_12_senaryo_sonuclari_degismedi():
    """Eklemelerden önce kaydedilen referans değerler (regresyon)."""
    ref = {"T1": (20.0, 26.9), "T4": (-41.6, 20.0), "T5": (20.0, 66.5)}
    for sid, (lo, hi) in ref.items():
        df = executor.calistir(sid, VERI).df
        assert abs(df["T_ic_C"].min() - lo) < 0.05 and abs(df["T_ic_C"].max() - hi) < 0.05, sid
    assert int(executor.calistir("R2", VERI).df["bit_flip"].sum()) == 1205
    assert int(executor.calistir("R3", VERI).df["bit_flip"].sum()) == 207
    assert abs(executor.calistir("C2", VERI).df["optik_verim"].min() - 85.0) < 0.05


def test_senaryo_sayisi_ve_yeni_olaylar():
    assert list(definitions.SENARYOLAR)[:12] == ["T1", "T2", "T3", "T4", "T5", "R1", "R2", "R3",
                                                  "C1", "C2", "C3", "S1"]
    assert {"T6", "T7", "R4", "R5"} <= set(definitions.SENARYOLAR) and len(definitions.SENARYOLAR) == 16
    for olay, sid in definitions.SABIT_ORTAMLI_OLAYLAR.items():
        for ortam in definitions.ORTAMLAR:
            assert definitions.coz_secim(ortam, olay)[0] == sid


if __name__ == "__main__":
    gecen = 0
    testler = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_")]
    for ad, fn in testler:
        fn()
        gecen += 1
        print("OK", ad)
    print(f"\n{gecen}/{len(testler)} test geçti.")
