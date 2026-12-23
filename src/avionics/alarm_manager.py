"""Alarm hiyerarşisi ve önceliklendirme."""
from __future__ import annotations

from dataclasses import dataclass

from src.config import constants as C
from src.config import thresholds as TH
from src.models import sensor_fault

SEVIYE_SIRASI = {"KIRMIZI": 3, "SARI": 2, "MAVİ": 1, "YEŞİL": 0}


@dataclass(frozen=True)
class AlarmTanimi:
    kod: str
    oncelik: int
    seviye: str
    baslik: str
    eylem: str
    yanip_sonme: bool = False


KATALOG: dict[str, AlarmTanimi] = {a.kod: a for a in [
    AlarmTanimi("R2", 1, "KIRMIZI", "KRİTİK — RADYASYON ALARMI (GÜNEŞ PARÇACIK OLAYI)",
                "Mürettebat/EVA'yı kalkanlı bölgeye al; kritik olmayan elektroniği kapat; "
                "bellek hata düzeltme (EDAC) ve watchdog kontrollerini artır.", True),
    AlarmTanimi("R4", 2, "KIRMIZI", "KRİTİK — MÜRETTEBAT: 30 GÜNLÜK DOZ LİMİTİNE ULAŞILDI (≥ 250 mSv)",
                "Dışarıdaki tüm faaliyetleri durdur; kalkanlı bölgeye geç; doz kayıtlarını doğrula "
                "ve görev planını limite göre yeniden değerlendir."),
    AlarmTanimi("E2", 3, "KIRMIZI", "KRİTİK — ELEKTRONİK TID TOLERANSININ %80'İNE ULAŞILDI",
                "Kritik olmayan elektroniği kapat; yedek/radyasyona dayanıklı birimlere geç; "
                "parça sağlığı (akım çekişi, bit hata oranı) izlemesini sıklaştır."),
    AlarmTanimi("E1", 10, "SARI", "UYARI — ELEKTRONİK TID TOLERANSININ %50'Sİ AŞILDI",
                "Kalan toplam doz bütçesini hesapla; kalkan ve görev süresi planını gözden geçir."),
    AlarmTanimi("T4", 4, "KIRMIZI", "KRİTİK — İÇ SICAKLIK ÇOK DÜŞÜK (TERMAL ARIZA)",
                "Yedek ısıtıcıları devreye al; kritik olmayan yükleri kapat; yalıtım "
                "bütünlüğünü teşhis et; güneşe bakan yönelim değerlendir."),
    AlarmTanimi("T5", 5, "KIRMIZI", "KRİTİK — AŞIRI ISINMA",
                "İç ısı üretimini azalt (yük atma); radyatör/soğutma döngüsünü etkinleştir; "
                "araç yönelimini gölgeye çevir."),
    AlarmTanimi("P2", 6, "KIRMIZI", "KRİTİK — BATARYA KRİTİK: ISITICI KİLİTLENDİ",
                "Enerji tasarruf moduna geç; yalnızca hayatta kalma yüklerini bırak; "
                "iç sıcaklık düşüşünü izle ve kalan enerjiyi en kritik aviyoniğe ayır."),
    AlarmTanimi("R3", 7, "SARI", "UYARI — BELLEK HATASI (SEE / BİT FLİP ORANI YÜKSEK)",
                "Bellek tarama (scrubbing) sıklığını artır; kritik değişkenleri üçlü "
                "oylamaya (TMR) al; hatalı bankayı izole et."),
    AlarmTanimi("R2U", 8, "SARI", "UYARI — DOZ HIZI YÜKSELİYOR",
                "Doz hızı eğilimini izle; SPE erken uyarı protokolünü hazırla."),
    AlarmTanimi("R4U", 9, "SARI", "UYARI — MÜRETTEBAT: 30 GÜNLÜK DOZ LİMİTİNİN %50'Sİ AŞILDI (≥ 125 mSv)",
                "Doz hızı düşük görünse de birikim sürüyor: dış faaliyeti sınırla, "
                "kalan doz bütçesini planla."),
    AlarmTanimi("T6", 11, "SARI", "UYARI — İÇ SICAKLIK YÜKSEK",
                "Isı üretimini ve yük profilini gözden geçir; radyatör verimini kontrol et."),
    AlarmTanimi("T2", 12, "SARI", "UYARI — İÇ SICAKLIK DÜŞÜK",
                "Isıtıcı güç bütçesini artır; yüksek güçlü yükleri güneşli döneme ertele."),
    AlarmTanimi("P1", 13, "SARI", "UYARI — BATARYA DÜŞÜK (SOC < %30)",
                "Gece bitimine kalan enerji bütçesini hesapla; kritik olmayan yükleri azalt."),
    AlarmTanimi("C2", 14, "SARI", "UYARI — TOZ AKISI YÜKSEK / OPTİK VERİM DÜŞÜYOR",
                "Optik sensörleri koruyucu kapağa al; navigasyonu yedek (IMU) sensöre kaydır."),
    AlarmTanimi("S1", 15, "SARI", "UYARI — DIŞ SICAKLIK SENSÖRÜ KESİNTİSİ (TAHMİNİ DEĞER)",
                "Yedek sensöre geç; son geçerli değer 'TAHMİNİ' etiketiyle gösteriliyor, "
                "kararları buna göre temkinli ver."),
    AlarmTanimi("C1", 16, "MAVİ", "BİLGİ — ASTEROİT YAKIN GEÇİŞİ",
                "Bilimsel gözlem modunu etkinleştir; yönelimi ve kayıt planını güncelle."),
]}

NOMINAL_EYLEM = "Tüm sistemler nominal. Rutin izlemeye devam edin."


def degerlendir(t_ic_c: float, doz_msv_sa: float, bit_flip_dk: float,
                toz_aki: float, optik_verim: float, sensor_durumu: str,
                asteroit_gozlem: bool, onceki: set[str] | None = None,
                birikimli_doz_msv: float = 0.0, soc_pct: float | None = None,
                isitici_kilitli: bool = False, tid_krad: float = 0.0) -> list[str]:
    """Anlık değerleri eşiklerle karşılaştırır; aktif alarm kodlarını (öncelik sırasıyla) döndürür."""
    onceki = onceki or set()

    def ust(kod, deger, esik, marj):
        return deger > (esik - marj if kod in onceki else esik)

    def alt(kod, deger, esik, marj):
        return deger < (esik + marj if kod in onceki else esik)

    aktif = []
    r2 = ust("R2", doz_msv_sa, TH.DOZ_HIZI_KIRMIZI, TH.DOZ_HIZI_KIRMIZI * TH.HIST_DOZ)
    t4 = alt("T4", t_ic_c, TH.T_IC_KIRMIZI_ALT, TH.HIST_SICAKLIK_K)
    t5 = ust("T5", t_ic_c, TH.T_IC_KIRMIZI_UST, TH.HIST_SICAKLIK_K)
    if r2:
        aktif.append("R2")
    if t4:
        aktif.append("T4")
    if t5:
        aktif.append("T5")
    if ust("R3", bit_flip_dk, TH.BIT_FLIP_SARI, TH.BIT_FLIP_SARI * TH.HIST_BIT_FLIP):
        aktif.append("R3")
    if not r2 and ust("R2U", doz_msv_sa, TH.DOZ_HIZI_SARI, TH.DOZ_HIZI_SARI * TH.HIST_DOZ):
        aktif.append("R2U")
    if not t5 and ust("T6", t_ic_c, TH.T_IC_SARI_UST, TH.HIST_SICAKLIK_K):
        aktif.append("T6")
    if not t4 and alt("T2", t_ic_c, TH.T_IC_SARI_ALT, TH.HIST_SICAKLIK_K):
        aktif.append("T2")
    if (ust("C2", toz_aki, TH.TOZ_AKISI_SARI, TH.TOZ_AKISI_SARI * TH.HIST_TOZ)
            or optik_verim < TH.OPTIK_VERIM_SARI):
        aktif.append("C2")
    if sensor_durumu in (sensor_fault.KESINTI, sensor_fault.TAHMINI):
        aktif.append("S1")
    r4 = birikimli_doz_msv >= TH.BIRIKIMLI_DOZ_LIMIT_MSV * TH.BIRIKIMLI_DOZ_KIRMIZI_ORAN
    if r4:
        aktif.append("R4")
    elif birikimli_doz_msv >= TH.BIRIKIMLI_DOZ_LIMIT_MSV * TH.BIRIKIMLI_DOZ_SARI_ORAN:
        aktif.append("R4U")
    tid_oran = tid_krad / C.TID_TOLERANS_KRAD
    if tid_oran >= TH.TID_KIRMIZI_ORAN:
        aktif.append("E2")
    elif tid_oran >= TH.TID_SARI_ORAN:
        aktif.append("E1")
    if isitici_kilitli:
        aktif.append("P2")
    elif soc_pct is not None and soc_pct < TH.BATARYA_SARI_PCT:
        aktif.append("P1")
    if asteroit_gozlem:
        aktif.append("C1")
    return sorted(aktif, key=lambda k: KATALOG[k].oncelik)


def en_yuksek(aktif: list[str]) -> tuple[AlarmTanimi | None, list[AlarmTanimi]]:
    """(banner'daki en yüksek öncelikli alarm, 'Diğer Uyarılar' listesi)."""
    if not aktif:
        return None, []
    sirali = sorted(aktif, key=lambda k: KATALOG[k].oncelik)
    return KATALOG[sirali[0]], [KATALOG[k] for k in sirali[1:]]


def seviye_etiketi(aktif: list[str]) -> str:
    """Aktif alarmların en yüksek seviyesi (YEŞİL/MAVİ/SARI/KIRMIZI)."""
    if not aktif:
        return "YEŞİL"
    return max((KATALOG[k].seviye for k in aktif), key=lambda s: SEVIYE_SIRASI[s])


def onerilen_eylem(aktif: list[str]) -> str:
    ust, _ = en_yuksek(aktif)
    return ust.eylem if ust else NOMINAL_EYLEM
