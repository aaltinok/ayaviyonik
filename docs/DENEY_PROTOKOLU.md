# Deney protokolleri: modelin termal çekirdeğinin fiziksel doğrulaması

# Deney A (önerilen): vakumlu termosta ışınım ve iletim ayrışımı (hipotez H1)

**Soru.** Vakum yalıtımlı bir kabın ısı kaybında ışınımın payı ölçülebilir mi? Işınım gücü T'nin dördüncü kuvvetiyle artar, iletim ise
sıcaklık farkıyla doğru orantılıdır. Sıcaklık farkı büyüdükçe ışınımın payı artmalıdır.

**Neden termos?** Çift cidarlı vakumlu kapta konveksiyon yok denecek kadar azdır; ısı yalnızca kapak-boğaz iletimi ve cidarlar arası ışınımla
kaybolur. Bu, Ay'ın havasız ortamına ucuz bir benzetmedir. Elektrikli ısıtıcı gerekmez: sıcak su yeterlidir.

**Malzeme.** Vakumlu paslanmaz çelik termos (0,5-1 L), sıcaklık sensörü (en az 0,06 K çözünürlük; kapağa delik açmadan, sıvı içine giren ince bir
sonda), oda sıcaklığı sensörü, hassas terazi (su kütlesi için), kayıt cihazı (Arduino/ESP32 veya veri kaydedici).

**Prosedür.**
1. Termosu önce sıcak suyla ısıtıp boşaltın (kabın duvarı dengede olsun).
2. Terazide tartılmış (örn. 500 g) 85-90 C su doldurun; sensörü sıvı ortasına yerleştirin; kapağı kapatın.
3. 24 saat boyunca 2 dakikada bir sıcaklığı ve oda sıcaklığını kaydedin. Oda sıcaklığı mümkünse sabit (± 1 K) kalsın.
4. En az 3 tekrar yapın (her seferinde aynı su miktarı ve aynı başlangıç sıcaklığı). Bir de düşük başlangıçlı (35-40 C) kontrol deneyi yapın:
   H1 doğruysa bu deneyde iki model ayırt edilemez.

**Veri biçimi.** `zaman_s, T_C, P_W, T_amb_C` (P_W = 0, ısıtıcı yok). Arayüzde Deney Doğrulama sekmesi, Termos seçeneği.

**Analiz.** Iki model uydurulur: yalnızca iletim `C dT/dt = -Gc (T-To)` ve iletim + ışınım `C dT/dt = -Gc (T-To) - eA sigma (T^4-To^4)`.
Karşılaştırma ölçütü AIC'dir: uyumu karmaşıklık cezasıyla birlikte puanlar. Fark 10'dan büyükse ışınım bileşeni gerçekten gereklidir; 2'den küçükse
ayırt edilemez. C'yi su kütlesinden (m c_p) ve kabın tahmini ısıl kapasitesinden dar bir aralıkla kısıtlayın (arayüzdeki alt/üst sınır kutuları).

**Deney tasarımı.** Sentetik güç analizi (arayüzde ısı haritası): ışınım yokken yanlış pozitif oranı %0; başlangıç 60 C ve üstünde, makul bir eA için
ışınım %100 yakalanıyor; 35 C başlangıçta neredeyse hiç yakalanmıyor. Yani deneyi mümkün olduğunca sıcak başlatın.

**Raporlarken.** Ölçüm belirsizliği (sensör kalibrasyonu, terazi), tekrarlar arası fark, C varsayımı ve sonucun C aralığına duyarlılığı, oda sıcaklığı
dalgalanması. Sonuçtan çıkan ışınım payı, arayüzde "İletim + ışınım" ısıl modeline f_rad olarak girilip Ay gecesi enerji bütçesine etkisi gösterilebilir
(hipotez H6).

---

# Deney B: ısıtıcılı blok (R ve C ölçümü)


**Neden?** Hassasiyet analizi, sonuçların en çok **yalıtım direnci R** (ve ısıl kapasite C) tarafından belirlendiğini gösteriyor
(ör. R ±%20 → T6'da gece sonu batarya SOC'si ≈ 27 puan değişiyor). R şu an **türetilmedi, kalibre edildi**. Bu deney, modelin
birinci mertebe yapısını (C·dT/dt = P + (T_amb − T)/R) ve R·C ölçeğini **bağımsız bir ölçümle** sınar.

> Bu deney Ay aracını doğrudan doğrulamaz; modelin *yapısını* (tek düğüm, birinci mertebe, doğrusal kayıp) ve parametre
> tahmin yöntemini doğrular. Mutlak R/C değerleri kutuya aittir, araca değil.

## 1. Malzemeler (örnek)
| Parça | Not |
|---|---|
| Metal blok (alüminyum, ~200–500 g) | Isıl kütle; içinde sensör/ısıtıcı için delik |
| Isıtıcı direnç (5–10 W, güç direnci) | **≤ 12 V** besleme; P = V²/R_direnç **ölçülerek** hesaplanmalı |
| Yalıtım kutusu (EPS/ekstrüde köpük) | Duvar kalınlığı ≥ 3 cm; kapak ağzı yalıtımlı |
| 2 × sıcaklık sensörü (DS18B20 / termistör) | Biri blokta, biri kutu dışında (oda) |
| Mikrodenetleyici (Arduino/ESP32) + MOSFET | Isıtıcıyı aç/kapa ve kayıt için (`deney/veri_kaydedici.ino`) |
| Aşırı ısınma sigortası / termal kesici | **Zorunlu güvenlik** |

## 2. Prosedür
1. Sensörleri buzlu su (0 °C) ile kontrol edin; farkı not edin (ölçüm belirsizliği).
2. Düzeneği kurup **oda sıcaklığında dengeye** gelmesini bekleyin (blok ≈ oda).
3. 10 sn aralıkla kayıt başlatın. **Isıtma fazı:** P açık, ~1 saat (veya blok sıcaklığı oda +20 K'e kadar).
4. **Soğuma fazı:** P kapalı, ~1 saat (veya blok oda +3 K'e inene kadar).
5. En az **3 tekrar** yapın; oda sıcaklığı ve kapak konumu aynı kalsın. Tekrarlar arası tam dengeye dönün.

## 3. Veri biçimi (CSV)
```
zaman_s,T_C,P_W,T_amb_C
0,22.01,6.0,22.0
10,22.04,6.0,22.0
...
```
`P_W` her satırda o andaki ısıtıcı gücü (kapalıyken 0). `T_amb_C` isteğe bağlı (yoksa tahmin edilir; ölçülmesi tercih edilir).

## 4. Analiz
Arayüzde **🔬 Deney Doğrulama** sekmesine CSV'yi yükleyin veya:
```python
import pandas as pd
from src.analysis import kutu_deneyi as K
df = pd.read_csv("benim_deneyim.csv")
r = K.uydur(df)                  # R, C, τ ± 1σ, RMSE, R²
cv = K.capraz_dogrulama(df)      # ısıtmadan soğumayı, soğumadan ısıtmayı BAĞIMSIZ tahmin
print(r["R"], r["C"], r["tau_s"], r["rmse"], {k: v["rmse_bagimsiz"] for k, v in cv.items()})
```

## 5. Sonucu nasıl yorumlamalı?
- **RMSE ≈ sensör gürültüsü** ve **bağımsız (çapraz doğrulama) RMSE** da benzerse → birinci mertebe model deneyi iyi açıklıyor.
- Bağımsız RMSE uydurma RMSE'sinden çok büyükse → model yapısı (lumped varsayımı, doğrusal kayıp) yetersiz; **Biot sayısını** kontrol edin
  (Bi = h·L/k < 0,1 olmalı; arayüzde hesaplayıcı var).
- Tekrarlar arası R, C farkı = **tekrarlanabilirlik belirsizliği**; uydurmanın 1σ'sından büyükse onu raporlayın.
- Isıtma ve soğuma fazlarından ayrı ayrı bulunan R değerleri uyuşmuyorsa doğrusal olmayan etkiler (konveksiyon/ışınım) vardır.

## 6. Raporlarken
- Ölçüm belirsizliği bütçesi: sensör kalibrasyonu, ısıtıcı gücü (V ve R ölçümü), oda sıcaklığı dalgalanması, tekrarlanabilirlik.
- Sentetik örnek veriyi (`data/deney/ornek_SENTETIK_kutu_deneyi.csv`) **asla** gerçek sonuç gibi sunmayın.
- Sonuçtan çıkan R·C'yi, modeldeki kalibre değerle **ölçek analizi** yaparak karşılaştırın (R aracın alanı/yalıtımına göre ölçeklenir; doğrudan eşit olması beklenmez).

## 7. Güvenlik
Düşük gerilim (≤ 12 V), sigortalı besleme, aşırı ısınma kesicisi, gözetim altında çalışma, ısıtıcıyı yanıcı yüzeylerden uzak tutma.
