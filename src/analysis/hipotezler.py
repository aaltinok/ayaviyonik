import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.analysis.ortak import metrikler
from src.models import shielding
from src.scenarios import executor

ANALIZ = Path(__file__).resolve().parents[2] / "data" / "processed" / "analiz"
KANIT = ANALIZ / "hipotez_kanit.json"

ANA_SORU = ("Havasız ortamda, vakumla yalıtılmış küçük bir elektronik bölmenin gece boyunca hayatta kalma enerjisini "
            "hangi fiziksel süreçler belirler; bu süreçler laboratuvarda ölçülebilir mi ve ölçülen değerler uyarı "
            "sisteminin kararlarını nasıl değiştirir?")

ARKA_PLAN = [
    "Ay'da bir gece yaklaşık 354 saat sürer ve yüzey sıcaklığı yaklaşık 95-100 K'e düşer.",
    "Havasız ortamda bir cisim ısıyı yalnızca iletimle (temas) ve ışınımla (ısı ışınları) kaybeder; konveksiyon yoktur.",
    "Elektroniği çalışır sıcaklıkta tutmak için ısıtıcı ve batarya gerekir; harcanan enerji ısı kaybının büyüklüğüne bağlıdır.",
    "Güneş patlamalarında yüksek enerjili protonlar gelir; kalkan kalınlığı dozu azaltır ama protonun enerjisine göre farklı.",
]

HIPOTEZLER = [
    dict(
        id="H1", baslik="Isı kaybında ışınımın payı ölçülebilir mi?", tur="Deney",
        gozlem="Stefan-Boltzmann yasasına göre ışınım gücü T'nin dördüncü kuvvetiyle artar; iletim ise sıcaklık farkıyla doğru orantılıdır. "
               "Sıcaklık farkı büyüdükçe ışınımın payı büyümelidir.",
        h0="Vakumlu kabın ısı kaybı yalnızca iletimledir: Q = G (T - To).",
        h1="Işınım anlamlıdır: Q = G (T - To) + eA sigma (T^4 - To^4), eA > 0.",
        tahmin="Başlangıç sıcaklığı 60 C ve üstü olan soğuma eğrisinde doğrusal model sistematik artık bırakır ve AIC farkı 10'u aşar; "
               "35 C başlangıçta iki model ayırt edilemez.",
        curutme="AIC farkı 2'nin altında kalır ve eA tahmininin belirsizliği 0'ı içerirse H1 reddedilir: ışınım bu kapta ihmal edilebilir.",
        yontem="Sıcak su dolu vakumlu kapta 24 saatlik soğuma, 2 dakikada bir ölçüm, en az 3 tekrar. Modeller AIC ile karşılaştırılır "
               "(AIC uyumu karmaşıklık cezasıyla birlikte puanlar; fark 10'dan büyükse karmaşık model gerçekten daha iyidir).",
        karistirici="Kapak ve boğaz iletimi, kalan gaz, oda sıcaklığı dalgalanması (ölçülmeli), su kütlesi ve kabın ısıl kapasitesi (C belirsizliği), "
                    "buharlaşma, sensör kayması.",
        durum="Deney bekleniyor; deney tasarımı güç analiziyle hazır."),
    dict(
        id="H2", baslik="Enerji bütçesi yalıtım ölçümüne ne kadar duyarlı?", tur="Model",
        gozlem="Gece boyu ortalama ısıtıcı gücü, bölmenin ısı kaybı eksi iç ısı üretimidir; ısı kaybı yalıtım direncine R bağlıdır.",
        h0="Gece sonu batarya şarjı R'deki bağıl belirsizliğe duyarsızdır.",
        h1="Batarya şarjı R belirsizliğiyle yaklaşık doğrusal değişir; R ölçümü iyileşmeden enerji marjı güvenle belirlenemez.",
        tahmin="R'de ± %20 belirsizlik gece sonu şarjı geniş bir aralığa yayar; ± %5 ölçüm belirsizliği bunun yaklaşık dörtte biri kadar.",
        curutme="Plus/eksi %5 ve ± %20 sonuçları doğrusal ölçeklenmezse (oran 4'e yakın değilse) doğrusal duyarlılık hipotezi reddedilir.",
        yontem="Hassasiyet analizi ve Monte Carlo; R, H1 deneyindeki soğuma verisinden ölçülür.",
        karistirici="Görüş faktörü F ve ısıl kapasite C de sonucu etkiler (aynı anda belirsizlerse etkiler birleşir).",
        durum="Model tahmini hazır; ölçülen R bekleniyor."),
    dict(
        id="H3", baslik="Kalkan dozu üstel mi azaltır?", tur="Model + doğrulama",
        gozlem="x g/cm2 kalınlıktaki kalkan, menzili x'ten kısa olan protonları tamamen durdurur. Arkadaki doz, geçen yüksek enerjili kuyruktan gelir.",
        h0="Kalkan arkası doz kalınlıkla tek üstel yasayla azalır (ortam ve tayftan bağımsız).",
        h1="Azalma üstel değildir ve tayf sertliğine (gamma) bağlıdır: sert tayfta (küçük gamma) azalma yavaştır.",
        tahmin="Bethe-Bloch ve CSDA ile hesaplanan D(x)/D(0) eğrileri gamma=2,3,4 için belirgin biçimde ayrışır.",
        curutme="Hesaplanan proton menzilleri NIST PSTAR tablosundan %5'ten fazla sapıyorsa model reddedilir. Gerçek dozlar, "
                "CSDA'nın hesaba katmadığı nükleer etkileşim ve ikincil parçacıklar yüzünden bu hesaptan yüksek olur (hesap alt sınırdır).",
        yontem="Bethe-Bloch durdurma gücü, CSDA menzili, güç yasası tayf; proton animasyonuyla görselleştirilir.",
        karistirici="Saçılma, eğik geliş, ikincil nötronlar ve gama ışınları, tayf biçimi (güç yasası varsayımı).",
        durum="Hesap hazır; PSTAR değerlerini sizin teyit etmeniz gerekir."),
    dict(
        id="H4", baslik="Eşiğin altında kalan yüksek doz görünmez olabilir mi?", tur="Model (tasarım)",
        gozlem="Doz hızı alarmı yalnızca o anki hıza bakar; uzun süre eşiğin hemen altında kalan hız, toplamda limiti aşabilir.",
        h0="Doz hızı eşiği, 30 günlük limitin aşılmasını da zamanında yakalar.",
        h1="Hız eşiği sessiz birikimi kaçırır; kayan pencereli birikimli doz izleme gerekir.",
        tahmin="Hız eşiğinin altında kalan sabit ek doz altında hız alarmları hiç çalışmaz, birikimli doz alarmı çalışır.",
        curutme="Hız alarmı, birikimli limit aşılmadan önce çalışırsa H4 reddedilir.",
        yontem="R4 senaryosu: 14 gün boyunca hız eşiğinin altında ek doz.",
        karistirici="Eşik değerinin seçimi; gerçek ortamda hız dalgalanır.",
        durum="Model içinde gösterildi (ölçüm gerektirmez)."),
    dict(
        id="H5", baslik="Sensör arızası ne zaman fark edilemez?", tur="Model",
        gozlem="Model tabanlı gözlemci, ölçüm ile model tahmini arasındaki farka bakar. Sıcaklık değişirken donmuş bir ölçüm hızla çelişir; "
               "sıcaklık durağansa çelişki yavaş büyür.",
        h0="Takılma arızasının tespit gecikmesi sıcaklığın değişim hızından bağımsızdır.",
        h1="Tespit gecikmesi |dT/dt| ile ters orantılıdır; durağan rejimde gecikme belirgin uzar.",
        tahmin="Gün batımı geçişinde takılma daha erken yakalanır; aydınlık rejimde (durağan) çok daha geç.",
        curutme="İki rejimde gecikme istatistiksel olarak aynıysa H5 reddedilir.",
        yontem="Kalman gözlemcisi ve CUSUM, 150 Monte Carlo koşusu, iki rejim.",
        karistirici="Ölçüm gürültüsü, model hatası ve bozucular varsayımdır; gerçek sensör verisiyle yeniden kalibre edilmeli.",
        durum="Model tahmini hazır; gerçek sensör verisi bekleniyor."),
    dict(
        id="H6", baslik="Işınım payı Ay gecesi enerji bütçesini değiştirir mi?", tur="Model (H1'e bağlı)",
        gozlem="Işınım T^4 ile azaldığından, aynı referans kayıpla kalibre edilen iki model soğuk ortamda farklı ısı kaybı verir.",
        h0="Isı kaybının iletim/ışınım dağılımı gece sonu batarya şarjını değiştirmez.",
        h1="Işınım payı arttıkça gece sonu şarjı artar (soğuk ortamda ışınım kaybı küçülür).",
        tahmin="Işınım payı 0'dan 1'e çıkarken gece sonu şarjı belirgin artar ve yetersiz bataryanın ısıtıcı kilidi daha geç gelir.",
        curutme="Şarj ışınım payından bağımsız kalırsa H6 reddedilir. H1 deneyi ışınımı sıfır bulursa etki zaten ortadan kalkar.",
        yontem="T6/T7 senaryoları, ısıl model seçeneği (iletim + ışınım) ve f_rad taraması.",
        karistirici="Kalibrasyon referans noktasının seçimi (sıcaklıklar) sonucu etkiler.",
        durum="Model tahmini hazır; ışınım payı H1 deneyinden gelecek."),
]


def _tornado_r(tor):
    g = tor[(tor["etiket"].str.startswith("T6")) & (tor["parametre"] == "R")]
    return None if g.empty else float(g["etki"].iloc[0])


def kanit_uret(veri: dict, kaydet: bool = True) -> dict:
    k = {}
    guc = ANALIZ / "guc_analizi.csv"
    if guc.exists():
        k["h1_guc"] = pd.read_csv(guc).to_dict("records")
    tor = ANALIZ / "tornado.csv"
    if tor.exists():
        etki = _tornado_r(pd.read_csv(tor))
        if etki is not None:
            k["h2"] = {"r_pm20_soc_etki": etki, "r_pm5_soc_etki": etki / 4.0}
    xs = [1, 2, 5, 10, 20]
    k["h3"] = {"x": xs, "gamma": {str(g): [shielding.doz_carpani(x, g) for x in xs] for g in (2.0, 3.0, 4.0)},
               "e_min": [shielding.en_dusuk_enerji(x) for x in xs],
               "su_menzil": {"10": float(shielding.menzil(10, "su")), "100": float(shielding.menzil(100, "su"))},
               "ustel_ornek": [float(np.exp(-x / 5.0)) for x in xs]}
    m = metrikler(executor.calistir("R4", veri))
    k["h4"] = {"doz_max": m["doz_max"], "kum_doz": m["kum_doz"], "t_R4U": m["t_R4U_sa"], "t_R4": m["t_R4_sa"]}
    fz = ANALIZ / "fdir_ozet.csv"
    if fz.exists():
        f = pd.read_csv(fz)
        h5 = {}
        for o, g in f[(f["yontem"] == "cusum_14") & (f["ariza"] == "takilma")].groupby("ortam"):
            h5[o] = float(g["gecikme_medyan_dk"].iloc[0])
        k["h5"] = h5
    sw = []
    for fr in (0.0, 0.5, 1.0):
        a = metrikler(executor.calistir("T6", veri, ayar={"isil_model": 1.0, "f_rad": fr}))
        b = metrikler(executor.calistir("T7", veri, ayar={"isil_model": 1.0, "f_rad": fr}))
        sw.append({"f_rad": fr, "t6_soc_son": a["soc_son"], "t7_t_p2": b["t_P2_sa"]})
    k["h6"] = sw
    if kaydet:
        ANALIZ.mkdir(parents=True, exist_ok=True)
        KANIT.write_text(json.dumps(k, indent=1, default=float), encoding="utf-8")
    return k


def kanit_oku() -> dict | None:
    return json.loads(KANIT.read_text(encoding="utf-8")) if KANIT.exists() else None


def kanit_metni(h_id: str, k: dict) -> str:
    if h_id == "H1" and "h1_guc" in k:
        g = pd.DataFrame(k["h1_guc"])
        zor = g[(g["eA_gercek"] > 0) & (g["T0_C"] == g["T0_C"].min())]["algilama_orani"].mean()
        iyi = g[(g["eA_gercek"] > 0) & (g["T0_C"] >= 60)]["algilama_orani"].mean()
        yp = g[g["eA_gercek"] == 0]["algilama_orani"].mean()
        return (f"Güç analizi (sentetik deneyler): başlangıç {g['T0_C'].min():.0f} C iken ışınım ortalama %{zor * 100:.0f} oranında yakalanıyor; "
                f"60 C ve üstünde %{iyi * 100:.0f}. Işınım yokken yanlış pozitif oranı %{yp * 100:.0f}. "
                "Sonuç: deneyi 60 C üstünde başlatın. (Varsayımlar: gürültü 0,06 K, 24 saat, 2 dk aralık, kabın ısıl kapasitesi ±%8 biliniyor.)")
    if h_id == "H2" and "h2" in k:
        e = k["h2"]
        return (f"Modelde R'de ± %20 değişim, T6 gece sonu şarjını {abs(e['r_pm20_soc_etki']):.0f} puan oynatır; "
                f"± %5 ölçüm belirsizliği yaklaşık {abs(e['r_pm5_soc_etki']):.0f} puan.")
    if h_id == "H3" and "h3" in k:
        h = k["h3"]
        i = h["x"].index(5)
        return (f"x = 5 g/cm2 alüminyumda D/D0: gamma=2 için {h['gamma']['2.0'][i]:.3f}, gamma=3 için {h['gamma']['3.0'][i]:.4f}, "
                f"gamma=4 için {h['gamma']['4.0'][i]:.4f}; geçebilen en küçük proton enerjisi {h['e_min'][i]:.0f} MeV. "
                f"Su menzili: 10 MeV için {h['su_menzil']['10']:.4f}, 100 MeV için {h['su_menzil']['100']:.3f} g/cm2 "
                "(PSTAR değerleriyle karşılaştırın). Uyarı: tam taşınım hesabında kan yapıcı organ dozu 5 g/cm2 regolit arkasında sıfır kalkana göre 0,165'e "
                "iner (Pak ve Cucinotta 2024); CSDA silikon hesabı çok daha düşük çıkar. Bu farklı bir büyüklüktür, ama CSDA sonuçları mutlak doz tahmini değil alt sınır olarak okunmalıdır.")
    if h_id == "H4" and "h4" in k:
        h = k["h4"]
        return (f"R4: en yüksek doz hızı {h['doz_max']:.2f} mSv/sa (eşik altında), 14 günde {h['kum_doz']:.0f} mSv; "
                f"birikimli uyarı {h['t_R4U']:.0f}. saatte, limit alarmı {h['t_R4']:.0f}. saatte.")
    if h_id == "H5" and "h5" in k:
        h = k["h5"]
        if "gecis" in h and "aydinlik" in h:
            return (f"Takılma arızası medyan tespit gecikmesi: gün batımı geçişinde {h['gecis']:.0f} dk, aydınlık (durağan) rejimde "
                    f"{h['aydinlik']:.0f} dk.")
    if h_id == "H6" and "h6" in k:
        s = k["h6"]
        return (f"Işınım payı {s[0]['f_rad']:.0f} -> {s[-1]['f_rad']:.0f}: T6 gece sonu şarjı {s[0]['t6_soc_son']:.1f} -> {s[-1]['t6_soc_son']:.1f} %, "
                f"T7 ısıtıcı kilidi {s[0]['t7_t_p2']:.0f}. saat -> {s[-1]['t7_t_p2']:.0f}. saat.")
    return "Kanıt henüz üretilmedi (python run_analysis.py)."


def markdown(k: dict) -> str:
    s = ["# Araştırma sorusu ve hipotezler", "", "## Ana araştırma sorusu", "", ANA_SORU, "", "## Arka plan", ""]
    s += [f"- {a}" for a in ARKA_PLAN]
    s += ["", "Her hipotez, ölçülebilir bir tahmin ve onu çürütecek bir ölçüt içerir (çürütülebilirlik ilkesi). "
          "Model tahminleri, simülasyonun kendi varsayımlarına koşulludur; yalnızca deney ve bağımsız veri hipotezi sınar.", ""]
    for h in HIPOTEZLER:
        s += [f"## {h['id']}: {h['baslik']} ({h['tur']})", "",
              f"**Gözlem ve fiziksel gerekçe.** {h['gozlem']}", "",
              f"**Sıfır hipotezi (H0).** {h['h0']}", "",
              f"**Alternatif hipotez (H1).** {h['h1']}", "",
              f"**Ölçülebilir tahmin.** {h['tahmin']}", "",
              f"**Çürütme ölçütü.** {h['curutme']}", "",
              f"**Yöntem.** {h['yontem']}", "",
              f"**Karıştırıcı etkenler.** {h['karistirici']}", "",
              f"**Mevcut kanıt.** {kanit_metni(h['id'], k)}", "",
              f"**Durum.** {h['durum']}", ""]
    return "\n".join(s)
