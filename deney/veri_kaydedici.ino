// Kutu deneyi veri kaydedici (Arduino).  UYARI: Bu taslak bu çalışmada DONANIMDA TEST EDİLMEDİ; kendi donanımınızda,
// düşük gerilimde ve gözetim altında doğrulayın. Gerekli kütüphaneler: OneWire, DallasTemperature.
// Bağlantı: DS18B20'ler (blok + oda) tek veri hattında D2 (4.7 kΩ pull-up). Isıtıcı: D3 -> mantık seviyesi MOSFET.
// Çıktı (seri, 115200): zaman_s,T_C,P_W,T_amb_C   -> bir CSV dosyasına kaydedin.
#include <OneWire.h>
#include <DallasTemperature.h>

const int PIN_SENSOR = 2;
const int PIN_ISITICI = 3;
const float ISITICI_W = 6.0;              // ÖLÇTÜĞÜNÜZ V^2/R değerini yazın
const unsigned long ISITMA_MS = 3600000UL; // 1 saat ısıtma
const unsigned long TOPLAM_MS = 7200000UL; // toplam 2 saat (1 sa soğuma)
const unsigned long ORNEK_MS = 10000UL;    // 10 sn
const float EMNIYET_C = 80.0;              // yazılım emniyeti (donanım kesici de kullanın!)

OneWire oneWire(PIN_SENSOR);
DallasTemperature sensorler(&oneWire);
unsigned long t0, sonOrnek;

void setup() {
  Serial.begin(115200);
  pinMode(PIN_ISITICI, OUTPUT);
  digitalWrite(PIN_ISITICI, LOW);
  sensorler.begin();
  Serial.println("zaman_s,T_C,P_W,T_amb_C");
  t0 = millis();
  sonOrnek = t0 - ORNEK_MS;
}

void loop() {
  unsigned long simdi = millis();
  if (simdi - sonOrnek < ORNEK_MS) return;
  sonOrnek = simdi;
  unsigned long gecen = simdi - t0;
  sensorler.requestTemperatures();
  float tBlok = sensorler.getTempCByIndex(0);   // 0: blok, 1: oda (ilk çalıştırmada adresleri kontrol edin)
  float tOda = sensorler.getTempCByIndex(1);
  bool ac = (gecen < ISITMA_MS) && (tBlok < EMNIYET_C);
  digitalWrite(PIN_ISITICI, ac ? HIGH : LOW);
  Serial.print(gecen / 1000.0, 0); Serial.print(',');
  Serial.print(tBlok, 3); Serial.print(',');
  Serial.print(ac ? ISITICI_W : 0.0, 2); Serial.print(',');
  Serial.println(tOda, 3);
  if (gecen >= TOPLAM_MS) { digitalWrite(PIN_ISITICI, LOW); while (true) {} }
}
