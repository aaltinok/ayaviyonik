# Araştırma sorusu ve hipotezler

## Ana araştırma sorusu

Havasız ortamda, vakumla yalıtılmış küçük bir elektronik bölmenin gece boyunca hayatta kalma enerjisini hangi fiziksel süreçler belirler; bu süreçler laboratuvarda ölçülebilir mi ve ölçülen değerler uyarı sisteminin kararlarını nasıl değiştirir?

## Arka plan

- Ay'da bir gece yaklaşık 354 saat sürer ve yüzey sıcaklığı yaklaşık 95-100 K'e düşer.
- Havasız ortamda bir cisim ısıyı yalnızca iletimle (temas) ve ışınımla (ısı ışınları) kaybeder; konveksiyon yoktur.
- Elektroniği çalışır sıcaklıkta tutmak için ısıtıcı ve batarya gerekir; harcanan enerji ısı kaybının büyüklüğüne bağlıdır.
- Güneş patlamalarında yüksek enerjili protonlar gelir; kalkan kalınlığı dozu azaltır ama protonun enerjisine göre farklı.

Her hipotez, ölçülebilir bir tahmin ve onu çürütecek bir ölçüt içerir (çürütülebilirlik ilkesi). Model tahminleri, simülasyonun kendi varsayımlarına koşulludur; yalnızca deney ve bağımsız veri hipotezi sınar.

## H1: Isı kaybında ışınımın payı ölçülebilir mi? (Deney)

**Gözlem ve fiziksel gerekçe.** Stefan-Boltzmann yasasına göre ışınım gücü T'nin dördüncü kuvvetiyle artar; iletim ise sıcaklık farkıyla doğru orantılıdır. Sıcaklık farkı büyüdükçe ışınımın payı büyümelidir.

**Sıfır hipotezi (H0).** Vakumlu kabın ısı kaybı yalnızca iletimledir: Q = G (T - To).

**Alternatif hipotez (H1).** Işınım anlamlıdır: Q = G (T - To) + eA sigma (T^4 - To^4), eA > 0.

**Ölçülebilir tahmin.** Başlangıç sıcaklığı 60 C ve üstü olan soğuma eğrisinde doğrusal model sistematik artık bırakır ve AIC farkı 10'u aşar; 35 C başlangıçta iki model ayırt edilemez.

**Çürütme ölçütü.** AIC farkı 2'nin altında kalır ve eA tahmininin belirsizliği 0'ı içerirse H1 reddedilir: ışınım bu kapta ihmal edilebilir.

**Yöntem.** Sıcak su dolu vakumlu kapta 24 saatlik soğuma, 2 dakikada bir ölçüm, en az 3 tekrar. Modeller AIC ile karşılaştırılır (AIC uyumu karmaşıklık cezasıyla birlikte puanlar; fark 10'dan büyükse karmaşık model gerçekten daha iyidir).

**Karıştırıcı etkenler.** Kapak ve boğaz iletimi, kalan gaz, oda sıcaklığı dalgalanması (ölçülmeli), su kütlesi ve kabın ısıl kapasitesi (C belirsizliği), buharlaşma, sensör kayması.

**Mevcut kanıt.** Güç analizi (sentetik deneyler): başlangıç 35 C iken ışınım ortalama %7 oranında yakalanıyor; 60 C ve üstünde %100. Işınım yokken yanlış pozitif oranı %0. Sonuç: deneyi 60 C üstünde başlatın. (Varsayımlar: gürültü 0,06 K, 24 saat, 2 dk aralık, kabın ısıl kapasitesi ±%8 biliniyor.)

**Durum.** Deney bekleniyor; deney tasarımı güç analiziyle hazır.

## H2: Enerji bütçesi yalıtım ölçümüne ne kadar duyarlı? (Model)

**Gözlem ve fiziksel gerekçe.** Gece boyu ortalama ısıtıcı gücü, bölmenin ısı kaybı eksi iç ısı üretimidir; ısı kaybı yalıtım direncine R bağlıdır.

**Sıfır hipotezi (H0).** Gece sonu batarya şarjı R'deki bağıl belirsizliğe duyarsızdır.

**Alternatif hipotez (H1).** Batarya şarjı R belirsizliğiyle yaklaşık doğrusal değişir; R ölçümü iyileşmeden enerji marjı güvenle belirlenemez.

**Ölçülebilir tahmin.** R'de ± %20 belirsizlik gece sonu şarjı geniş bir aralığa yayar; ± %5 ölçüm belirsizliği bunun yaklaşık dörtte biri kadar.

**Çürütme ölçütü.** Plus/eksi %5 ve ± %20 sonuçları doğrusal ölçeklenmezse (oran 4'e yakın değilse) doğrusal duyarlılık hipotezi reddedilir.

**Yöntem.** Hassasiyet analizi ve Monte Carlo; R, H1 deneyindeki soğuma verisinden ölçülür.

**Karıştırıcı etkenler.** Görüş faktörü F ve ısıl kapasite C de sonucu etkiler (aynı anda belirsizlerse etkiler birleşir).

**Mevcut kanıt.** Modelde R'de ± %20 değişim, T6 gece sonu şarjını 27 puan oynatır; ± %5 ölçüm belirsizliği yaklaşık 7 puan.

**Durum.** Model tahmini hazır; ölçülen R bekleniyor.

## H3: Kalkan dozu üstel mi azaltır? (Model + doğrulama)

**Gözlem ve fiziksel gerekçe.** x g/cm2 kalınlıktaki kalkan, menzili x'ten kısa olan protonları tamamen durdurur. Arkadaki doz, geçen yüksek enerjili kuyruktan gelir.

**Sıfır hipotezi (H0).** Kalkan arkası doz kalınlıkla tek üstel yasayla azalır (ortam ve tayftan bağımsız).

**Alternatif hipotez (H1).** Azalma üstel değildir ve tayf sertliğine (gamma) bağlıdır: sert tayfta (küçük gamma) azalma yavaştır.

**Ölçülebilir tahmin.** Bethe-Bloch ve CSDA ile hesaplanan D(x)/D(0) eğrileri gamma=2,3,4 için belirgin biçimde ayrışır.

**Çürütme ölçütü.** Hesaplanan proton menzilleri NIST PSTAR tablosundan %5'ten fazla sapıyorsa model reddedilir. Gerçek dozlar, CSDA'nın hesaba katmadığı nükleer etkileşim ve ikincil parçacıklar yüzünden bu hesaptan yüksek olur (hesap alt sınırdır).

**Yöntem.** Bethe-Bloch durdurma gücü, CSDA menzili, güç yasası tayf; proton animasyonuyla görselleştirilir.

**Karıştırıcı etkenler.** Saçılma, eğik geliş, ikincil nötronlar ve gama ışınları, tayf biçimi (güç yasası varsayımı).

**Mevcut kanıt.** x = 5 g/cm2 alüminyumda D/D0: gamma=2 için 0.062, gamma=3 için 0.0106, gamma=4 için 0.0018; geçebilen en küçük proton enerjisi 68 MeV. Su menzili: 10 MeV için 0.1212, 100 MeV için 7.711 g/cm2 (PSTAR değerleriyle karşılaştırın). Uyarı: tam taşınım hesabında kan yapıcı organ dozu 5 g/cm2 regolit arkasında sıfır kalkana göre 0,165'e iner (Pak ve Cucinotta 2024); CSDA silikon hesabı çok daha düşük çıkar. Bu farklı bir büyüklüktür, ama CSDA sonuçları mutlak doz tahmini değil alt sınır olarak okunmalıdır.

**Durum.** Hesap hazır; PSTAR değerlerini sizin teyit etmeniz gerekir.

## H4: Eşiğin altında kalan yüksek doz görünmez olabilir mi? (Model (tasarım))

**Gözlem ve fiziksel gerekçe.** Doz hızı alarmı yalnızca o anki hıza bakar; uzun süre eşiğin hemen altında kalan hız, toplamda limiti aşabilir.

**Sıfır hipotezi (H0).** Doz hızı eşiği, 30 günlük limitin aşılmasını da zamanında yakalar.

**Alternatif hipotez (H1).** Hız eşiği sessiz birikimi kaçırır; kayan pencereli birikimli doz izleme gerekir.

**Ölçülebilir tahmin.** Hız eşiğinin altında kalan sabit ek doz altında hız alarmları hiç çalışmaz, birikimli doz alarmı çalışır.

**Çürütme ölçütü.** Hız alarmı, birikimli limit aşılmadan önce çalışırsa H4 reddedilir.

**Yöntem.** R4 senaryosu: 14 gün boyunca hız eşiğinin altında ek doz.

**Karıştırıcı etkenler.** Eşik değerinin seçimi; gerçek ortamda hız dalgalanır.

**Mevcut kanıt.** R4: en yüksek doz hızı 0.91 mSv/sa (eşik altında), 14 günde 305 mSv; birikimli uyarı 138. saatte, limit alarmı 276. saatte.

**Durum.** Model içinde gösterildi (ölçüm gerektirmez).

## H5: Sensör arızası ne zaman fark edilemez? (Model)

**Gözlem ve fiziksel gerekçe.** Model tabanlı gözlemci, ölçüm ile model tahmini arasındaki farka bakar. Sıcaklık değişirken donmuş bir ölçüm hızla çelişir; sıcaklık durağansa çelişki yavaş büyür.

**Sıfır hipotezi (H0).** Takılma arızasının tespit gecikmesi sıcaklığın değişim hızından bağımsızdır.

**Alternatif hipotez (H1).** Tespit gecikmesi |dT/dt| ile ters orantılıdır; durağan rejimde gecikme belirgin uzar.

**Ölçülebilir tahmin.** Gün batımı geçişinde takılma daha erken yakalanır; aydınlık rejimde (durağan) çok daha geç.

**Çürütme ölçütü.** İki rejimde gecikme istatistiksel olarak aynıysa H5 reddedilir.

**Yöntem.** Kalman gözlemcisi ve CUSUM, 150 Monte Carlo koşusu, iki rejim.

**Karıştırıcı etkenler.** Ölçüm gürültüsü, model hatası ve bozucular varsayımdır; gerçek sensör verisiyle yeniden kalibre edilmeli.

**Mevcut kanıt.** Takılma arızası medyan tespit gecikmesi: gün batımı geçişinde 76 dk, aydınlık (durağan) rejimde 202 dk.

**Durum.** Model tahmini hazır; gerçek sensör verisi bekleniyor.

## H6: Işınım payı Ay gecesi enerji bütçesini değiştirir mi? (Model (H1'e bağlı))

**Gözlem ve fiziksel gerekçe.** Işınım T^4 ile azaldığından, aynı referans kayıpla kalibre edilen iki model soğuk ortamda farklı ısı kaybı verir.

**Sıfır hipotezi (H0).** Isı kaybının iletim/ışınım dağılımı gece sonu batarya şarjını değiştirmez.

**Alternatif hipotez (H1).** Işınım payı arttıkça gece sonu şarjı artar (soğuk ortamda ışınım kaybı küçülür).

**Ölçülebilir tahmin.** Işınım payı 0'dan 1'e çıkarken gece sonu şarjı belirgin artar ve yetersiz bataryanın ısıtıcı kilidi daha geç gelir.

**Çürütme ölçütü.** Şarj ışınım payından bağımsız kalırsa H6 reddedilir. H1 deneyi ışınımı sıfır bulursa etki zaten ortadan kalkar.

**Yöntem.** T6/T7 senaryoları, ısıl model seçeneği (iletim + ışınım) ve f_rad taraması.

**Karıştırıcı etkenler.** Kalibrasyon referans noktasının seçimi (sıcaklıklar) sonucu etkiler.

**Mevcut kanıt.** Işınım payı 0 -> 1: T6 gece sonu şarjı 20.6 -> 27.4 %, T7 ısıtıcı kilidi 304. saat -> 330. saat.

**Durum.** Model tahmini hazır; ışınım payı H1 deneyinden gelecek.
