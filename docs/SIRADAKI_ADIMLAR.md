# Sıradaki üç adım — uygulama rehberi ve kabul ölçütleri

Sıra önemlidir: **3 → 1 → 2** (önce arayüz çalışıyor mu, sonra gerçek veri, deney paralel yürüyebilir).

---
## Adım 3 (önce) — Arayüzün ilk gerçek açılışı (≈ 20 dk)

```bash
cd ay_aviyonik_simulasyon
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python tests/test_models.py && python tests/test_analiz.py     # 38 + 19 test geçmeli
python run_analysis.py --hizli                                  # (≈1 dk) analiz sekmeleri boş kalmasın
streamlit run app.py
```

**Gözle kontrol listesi** (her maddeyi işaretleyin; sorun varsa ekran görüntüsü + terminaldeki hata metni yeterli):
- [ ] Sayfa hatasız açılıyor; üstte "AY AVİYONİK GÖREV KONTROL" başlığı ve görev saati görünüyor.
- [ ] Kenar çubuğunda "VERİ KAYNAĞI: SENTETİK ÖRNEK" uyarısı var (gerçek veri alana kadar doğru olan budur).
- [ ] Görev Kontrol: LED şeridi, alarm banner'ı, 7 KPI kartı, 4 gösterge, 4 satırlı zaman çizelgesi görünüyor.
- [ ] Görev saati kaydırıcısı çalışıyor: imleç (noktalı çizgi) hareket ediyor, kartlar/banner anında değişiyor.
- [ ] Olay = **Radyasyon** seçilince banner kırmızı ve yanıp sönüyor (R2); **Uzun Gece** seçilince güç paneli ve batarya göstergesi çıkıyor.
- [ ] "Model parametreleri — ne olursa?" altında R kaydırıcısını değiştirince sonuçlar yenileniyor; "sıfırla" çalışıyor.
- [ ] "Tüm Senaryoları Karşılaştır" → ısı haritası ve tablo geliyor (15 satır).
- [ ] Hassasiyet / Monte Carlo / Yakınsama / FDIR sekmeleri grafik gösteriyor (boşsa `python run_analysis.py` çalıştırılmamıştır).
- [ ] Deney Doğrulama: "Örnek (SENTETİK) veri" seçiliyken R≈2.0, C≈600 çıkıyor ve sarı "SENTETİK" uyarısı görünüyor.

**Sık hatalar**
| Belirti | Neden / çözüm |
|---|---|
| `ModuleNotFoundError: src` | Komutu proje kök klasöründen çalıştırın |
| Analiz sekmelerinde mavi bilgi kutusu | `python run_analysis.py` (veya `--hizli`) çalıştırın |
| Grafik çizilmiyor / `ValueError: Invalid property` | Plotly sürüm uyumsuzluğu olabilir: hata metnini bana iletin (kod burada gerçek Plotly ile denenemedi) |
| `TypeError ... width` / `use_container_width` uyarısı | Streamlit sürümüne göre `src/ui/compat.py` seçer; metni iletin |
| İlk yükleme yavaş | Normal; sonraki seçimler önbellekten gelir |

---
## Adım 1 — Gerçek veriyle çalıştırma (≈ yarım gün; ağ gerekir)

1. **Otomatik kısımlar** (DONKI olayları, JPL yakın geçişler):
   ```bash
   python download_data.py --nasa-anahtar <kendi_ücretsiz_anahtarınız>   # DEMO_KEY hız sınırına takılabilir
   ```
2. **Diviner (termal):** PDS Geosciences veya Zenodo'daki işlenmiş ekvator verisinden, şu sütunlu bir CSV hazırlayın:
   `lat_deg, local_time_h, tbol_K`. Sonra:
   ```bash
   python download_data.py --diviner-url <URL veya yerel_dosya.csv>
   ```
3. **CRaTER (radyasyon): birim uyarısı!** CRaTER çıktıları **soğurulan doz (Gy/rad, silikon veya doku eşdeğeri)** ve LET spektrumudur,
   **mSv değildir**. Yükleyici `utc, dose_rate_msv_gun` (veya `_msv_sa/_usv_h`) bekler. Dönüşümü siz yapmalısınız:
   H = Q̄ · D. GCR için ölçülmüş ortalama kalite faktörü Q̄ ≈ 4,3 ± 0,7 (Chang'E-4/LND, Zhang vd. 2020) kullanılabilir.
   **Hangi dozu (hangi malzemede) hangi Q̄ ile çevirdiğinizi raporda açıkça yazın**; aksi hâlde sayılar savunulamaz.
   ```bash
   python download_data.py --crater-url <dönüştürülmüş_dosya.csv>
   ```
4. **Doğrulayın:** her dosya yazılmadan önce otomatik doğrulanır; geçerliyse ilgili klasördeki `SENTETIK.flag` silinir.
   Arayüzde kenar çubuğu "GERÇEK NASA/JPL VERİSİ" yazmalıdır. Ayrıca makullük kontrolü:
   - Diviner: ekvator öğle ≈ 390 K, gece ≈ 95 K civarı mı? (Çok farklıysa sütun/birim hatası olabilir.)
   - CRaTER: baz doz hızı mertebesi ≈ 0,05 mSv/sa (güneş çevrimine göre değişir) mi?
5. **Her şeyi yeniden üretin:**
   ```bash
   python run_simulation.py && python run_analysis.py && python tests/test_models.py
   ```

**Beklenmesi gereken (hata değil, bulgu):** kalibre parametreler (R, F, toz β) sentetik veriye göre ayarlanmıştı; gerçek Diviner eğrisiyle bazı
senaryolar **Tutarlılık** sütununda ✘ olabilir. Bu durumda (a) parametreyi yeniden kalibre edin ve nedenini yazın ya da (b) sonucu
olduğu gibi raporlayın. **Plan beklentisine uydurmak için veriyi değil, parametreyi/gerekçeyi değiştirin.**

**Kayıt altına alın:** her veri setinin kaynağı, indirme tarihi, sürümü/DOI'si ve dosya özeti (`sha256sum`); `docs/PARAMETRE_TABLOSU.md`
içinde ilgili satırların sınıfını SENTETİK → ÖLÇÜM'e çevirin (`src/config/provenance.py`).

---
## Adım 2 — Termos deneyi (H1) ve ısıtıcılı blok (≈ 1–2 gün; malzeme gerekir)

Önce `docs/DENEY_PROTOKOLU.md` içindeki Deney A (termos, sıcak su, ısıtıcı gerekmez). Başlangıç sıcaklığı 60 C ve üstü olmalı.

Ayrıntı: `docs/DENEY_PROTOKOLU.md`. Özet:
1. Düzeneği kurun (metal blok + ≤12 V ısıtıcı direnç + yalıtım kutusu + 2 sensör + **termal kesici**); sensörleri buzlu suyla kontrol edin.
2. 10 sn aralıkla kayıt: ~1 sa ısıtma + ~1 sa soğuma; **en az 3 tekrar**. (`deney/veri_kaydedici.ino` donanımda test edilmedi; önce düşük riskle deneyin.)
3. CSV (`zaman_s, T_C, P_W [, T_amb_C]`) → arayüzde **Deney Doğrulama → CSV yükle**.
4. **Kabul ölçütleri:**
   - Uydurma RMSE ≈ sensör gürültüsü (örn. 0,1–0,3 K);
   - **Çapraz doğrulama** (ısıtmadan soğumayı tahmin) RMSE'si uydurma RMSE'sinin kabaca ≤ 2 katı;
   - Biot sayısı < 0,1;
   - Tekrarlar arası R ve C farkı raporlanmış.
5. Sonucu raporlarken: bu deney **modelin yapısını** (birinci mertebe, doğrusal kayıp) ve parametre tahmin yöntemini doğrular; kutunun R·C'si
   aracın R·C'si değildir. Ölçek analizini ve ölçüm belirsizlik bütçesini yazın. Sentetik örnek veriyi **asla** gerçek sonuç gibi sunmayın.

---
## Bitti sayılması için
- [ ] Arayüz hatasız açıldı, kontrol listesi tamamlandı.
- [ ] Dört veri kaynağı da GERÇEK görünüyor; birim dönüşümü ve sürümler kayıt altında.
- [ ] `run_simulation.py`, `run_analysis.py`, testler gerçek veriyle yeniden çalıştırıldı; Tutarlılık ✘'leri açıklandı.
- [ ] Kutu deneyi 3 tekrar; kabul ölçütleri sağlandı veya sağlanmadıysa nedeni tartışıldı.
- [ ] Rapor, tüm bunları "yapıldı / yapılmadı" olarak dürüstçe yansıtıyor (`Bilimsel Durum` sekmesi ile tutarlı).
