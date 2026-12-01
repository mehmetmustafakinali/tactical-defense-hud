/*
 * ============================================================================
 * OTONOM SAVUNMA & RADAR KOMUTA MERKEZİ (TACTICAL DEFENSE HUD)
 * Donanım: Arduino UNO (Mevcut Pin Yapısı Birebir Korunmuştur)
 * ============================================================================
 * Pin Haritası:
 *   - Pin 2  : Push Buton (Mod Değiştirici - INPUT_PULLUP)
 *   - Pin 3  : HC-SR04 Trig
 *   - Pin 4  : Buzzer
 *   - Pin 5  : HC-SR04 Echo
 *   - Pin 6  : SG90 Servo Motor (Tilt / Yukarı-Aşağı)
 *   - Pin 7  : Joystick SW Butonu (Ateş / Kilit - INPUT_PULLUP)
 *   - Pin A0 : Joystick VRx (Pan / Sağa-Sola)
 *   - Pin A1 : Joystick VRy (Tilt / Yukarı-Aşağı)
 *   - Pin 8,9,10,11 : 28BYJ-48 Step Motor + ULN2003 (Stepper(2048, 8, 10, 9, 11))
 *
 * Seri Port Çıktı Formatı (9600 Baud):
 *   ACI,MESAFE,MOD,SERVO_ACI,ALARM_DURUMU
 *   Örn: 120,24,AUTO,30,2
 *
 * Bilgisayardan Gelen Komutlar (\n ile biten):
 *   - MODE:AUTO
 *   - MODE:MANUAL
 *   - FIRE
 *   - SCAN_SPEED:SLOW
 *   - SCAN_SPEED:FAST
 *   - PAN:LEFT
 *   - PAN:RIGHT
 *   - ALARM_DIST:<cm>
 * ============================================================================
 */

#include <Servo.h>
#include <Stepper.h>

// --- PİN TANIMLAMALARI (KESİNLİKLE DEĞİŞTİRİLMEDİ) ---
const int buttonPin = 2;
const int trigPin   = 3;
const int buzzerPin = 4;
const int echoPin   = 5;
const int servoPin  = 6;
const int joySWPin  = 7;
const int joyXPin   = A0;
const int joyYPin   = A1;

// 28BYJ-48 Step Motor: 2048 adım/tur, IN1=8, IN3=10, IN2=9, IN4=11
Stepper panStepper(2048, 8, 10, 9, 11);
Servo tiltServo;

// --- SİSTEM DURUM DEĞİŞKENLERİ ---
bool otomatikMod = true;       // true: AUTO, false: MANUAL
int taramaAdimi  = 0;          // -512 (0°) ile +512 (180°) arası
int taramaYonu   = 1;          // +1: Sağa, -1: Sola
int taramaHizi   = 16;         // Her döngüdeki adım sayısı (SLOW: 8, NORMAL: 16, FAST: 28)
int servoAci     = 30;         // Anlık servo açısı (0-180)
int alarmMesafesi = 20;        // Kritik tehdit eşiği (cm)
int alarmDurumu  = 0;          // 0: GÜVENLİ, 1: UYARI (35-50), 2: TEHLİKE (20-35), 3: KRİTİK (<20 / FIRE)

// --- BUTON DEBOUNCE & ZAMANLAMA ---
int sonButonDurumu = HIGH;
unsigned long sonButonZamani = 0;
const unsigned long debounceSuresi = 200;

// --- SERİ HABERLEŞME TAMPONU (NON-BLOCKING) ---
String gelenKomut = "";
bool atesTetiklendi = false;
unsigned long atesBitisZamani = 0;
bool pcServoOverride = false;  // Manuel modda PC'den FIRE yapılırsa servoyu koru

// --- MESAFE ÖLÇÜM FONKSİYONU ---
int mesafeOlc() {
  digitalWrite(trigPin, LOW);
  delayMicroseconds(2);
  digitalWrite(trigPin, HIGH);
  delayMicroseconds(10);
  digitalWrite(trigPin, LOW);

  // Maksimum ~200 cm için 12000 us timeout (step motorun takılmaması için)
  long sure = pulseIn(echoPin, HIGH, 15000);
  if (sure == 0) {
    return 100; // Menzil dışı / temiz sektör
  }
  int cm = (int)(sure * 0.034 / 2);
  if (cm <= 0 || cm > 200) {
    return 100;
  }
  return cm;
}

// --- ÖZEL LAZER / SİREN ATEŞ SESİ EFEKTİ ---
void lazerAtesSesi() {
  // Taktiksel kilitlenme & lazer darbe sesi
  for (int f = 2800; f >= 900; f -= 190) {
    tone(buzzerPin, f, 12);
    delay(14);
  }
  for (int i = 0; i < 2; i++) {
    tone(buzzerPin, 2400, 35);
    delay(45);
    tone(buzzerPin, 1600, 35);
    delay(45);
  }
  noTone(buzzerPin);
}

// --- BİLGİSAYARDAN GELEN KOMUTLARI İŞLE ---
void komutIsle(String cmd) {
  cmd.trim();
  if (cmd.length() == 0) return;

  if (cmd == "MODE:AUTO") {
    otomatikMod = true;
    pcServoOverride = false;
    tone(buzzerPin, 1500, 70);
  }
  else if (cmd == "MODE:MANUAL") {
    otomatikMod = false;
    pcServoOverride = false;
    tone(buzzerPin, 1000, 70);
  }
  else if (cmd == "FIRE") {
    atesTetiklendi = true;
    atesBitisZamani = millis() + 1200;
    pcServoOverride = true;
    servoAci = 150;
    tiltServo.write(servoAci);
    lazerAtesSesi();
  }
  else if (cmd == "SCAN_SPEED:SLOW") {
    taramaHizi = 8;
    panStepper.setSpeed(8);
    tone(buzzerPin, 1200, 40);
  }
  else if (cmd == "SCAN_SPEED:FAST") {
    taramaHizi = 28;
    panStepper.setSpeed(14);
    tone(buzzerPin, 1800, 40);
  }
  else if (cmd == "SCAN_SPEED:NORMAL") {
    taramaHizi = 16;
    panStepper.setSpeed(11);
  }
  else if (cmd == "PAN:LEFT") {
    otomatikMod = false;
    int adim = -24;
    if (taramaAdimi + adim >= -512) {
      panStepper.step(adim);
      taramaAdimi += adim;
    } else if (taramaAdimi > -512) {
      int kalan = -512 - taramaAdimi;
      panStepper.step(kalan);
      taramaAdimi = -512;
    }
  }
  else if (cmd == "PAN:RIGHT") {
    otomatikMod = false;
    int adim = 24;
    if (taramaAdimi + adim <= 512) {
      panStepper.step(adim);
      taramaAdimi += adim;
    } else if (taramaAdimi < 512) {
      int kalan = 512 - taramaAdimi;
      panStepper.step(kalan);
      taramaAdimi = 512;
    }
  }
  else if (cmd.startsWith("ALARM_DIST:")) {
    int yeniEsik = cmd.substring(11).toInt();
    if (yeniEsik >= 5 && yeniEsik <= 80) {
      alarmMesafesi = yeniEsik;
      tone(buzzerPin, 1600, 40);
    }
  }
}

void seriPortDinle() {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      if (gelenKomut.length() > 0) {
        komutIsle(gelenKomut);
        gelenKomut = "";
      }
    } else {
      if (gelenKomut.length() < 40) {
        gelenKomut += c;
      }
    }
  }
}

void setup() {
  Serial.begin(9600);
  gelenKomut.reserve(40);

  pinMode(buttonPin, INPUT_PULLUP);
  pinMode(trigPin, OUTPUT);
  pinMode(echoPin, INPUT);
  pinMode(buzzerPin, OUTPUT);
  pinMode(joySWPin, INPUT_PULLUP);

  tiltServo.attach(servoPin);
  tiltServo.write(servoAci);

  panStepper.setSpeed(11);

  // Başlangıç onay sesi
  tone(buzzerPin, 1200, 80);
  delay(100);
  tone(buzzerPin, 1800, 80);
}

void loop() {
  // 1. Bilgisayardan gelen komutları bloklamadan oku
  seriPortDinle();

  // 2. Fiziksel Mod Değiştirme Butonu (Pin 2)
  int butonOkuma = digitalRead(buttonPin);
  if (butonOkuma == LOW && sonButonDurumu == HIGH && (millis() - sonButonZamani > debounceSuresi)) {
    otomatikMod = !otomatikMod;
    pcServoOverride = false;
    sonButonZamani = millis();
    tone(buzzerPin, otomatikMod ? 1600 : 1000, 80);
  }
  sonButonDurumu = butonOkuma;

  // 3. Mesafe Ölçümü
  int mesafe = mesafeOlc();

  // 4. Tehdit & Alarm Sınıflandırması
  //    3: Kritik Tehdit (< alarmMesafesi veya Ateş Kilit aktif)
  //    2: Düşman Unsur Yaklaşıyor (alarmMesafesi - 35 cm)
  //    1: Bilinmeyen Cisim (35 - 50 cm)
  //    0: Güvenli (> 50 cm)
  if (atesTetiklendi && millis() < atesBitisZamani) {
    alarmDurumu = 3;
  } else {
    atesTetiklendi = false;
    if (mesafe > 0 && mesafe < alarmMesafesi) {
      alarmDurumu = 3;
    } else if (mesafe >= alarmMesafesi && mesafe <= 35) {
      alarmDurumu = 2;
    } else if (mesafe > 35 && mesafe <= 50) {
      alarmDurumu = 1;
    } else {
      alarmDurumu = 0;
    }
  }

  // 5. Modlara Göre Hareket ve Ses Kontrolü
  if (otomatikMod) {
    if (alarmDurumu == 3) {
      // Kritik Tehdit: Kuleyi durdur, servoyu hedefe kilitle (150°) ve alarm çal
      servoAci = 150;
      tiltServo.write(servoAci);
      tone(buzzerPin, 2000, 60);
    } else {
      // Tarama devam ediyor
      servoAci = 30;
      tiltServo.write(servoAci);

      // Yaklaşan tehdit varsa uyarı sinyali ver
      if (alarmDurumu == 2) {
        tone(buzzerPin, 1350, 25);
      }

      int sonrakiAdim = taramaAdimi + (taramaHizi * taramaYonu);
      if (sonrakiAdim >= 512) {
        int fark = 512 - taramaAdimi;
        panStepper.step(fark);
        taramaAdimi = 512;
        taramaYonu = -1;
      } else if (sonrakiAdim <= -512) {
        int fark = -512 - taramaAdimi;
        panStepper.step(fark);
        taramaAdimi = -512;
        taramaYonu = 1;
      } else {
        panStepper.step(taramaHizi * taramaYonu);
        taramaAdimi = sonrakiAdim;
      }
    }
  } else {
    // MANUEL MOD (Joystick + Bilgisayar Kontrolü)
    int joyX = analogRead(joyXPin);
    int joyY = analogRead(joyYPin);
    int joySW = digitalRead(joySWPin);

    // Joystick X ekseni ile Step Motor Pan kontrolü
    if (joyX < 380 && taramaAdimi > -512) {
      int adim = -16;
      if (taramaAdimi + adim < -512) adim = -512 - taramaAdimi;
      panStepper.step(adim);
      taramaAdimi += adim;
    } else if (joyX > 640 && taramaAdimi < 512) {
      int adim = 16;
      if (taramaAdimi + adim > 512) adim = 512 - taramaAdimi;
      panStepper.step(adim);
      taramaAdimi += adim;
    }

    // Joystick Y ekseni ile Servo Tilt kontrolü
    if (!atesTetiklendi) {
      int yeniServoAci = map(joyY, 0, 1023, 20, 160);
      yeniServoAci = constrain(yeniServoAci, 20, 160);
      if (abs(yeniServoAci - servoAci) > 2 && !pcServoOverride) {
        servoAci = yeniServoAci;
        tiltServo.write(servoAci);
      }
      // Joystick oynatılırsa PC override'ı kaldır
      if (abs(joyY - 512) > 120) {
        pcServoOverride = false;
      }
    }

    // Joystick SW Butonu (Ateş / Kilit)
    if (joySW == LOW) {
      atesTetiklendi = true;
      atesBitisZamani = millis() + 800;
      alarmDurumu = 3;
      servoAci = 150;
      tiltServo.write(servoAci);
      lazerAtesSesi();
    } else if (alarmDurumu == 3) {
      tone(buzzerPin, 2000, 50);
    }
  }

  // 6. Adımı 0-180 dereceye çevir ve seri porttan gönder
  // Format: ACI,MESAFE,MOD,SERVO_ACI,ALARM_DURUMU
  int aci = map(taramaAdimi, -512, 512, 0, 180);
  aci = constrain(aci, 0, 180);

  Serial.print(aci);
  Serial.print(",");
  Serial.print(mesafe);
  Serial.print(",");
  Serial.print(otomatikMod ? "AUTO" : "MANUAL");
  Serial.print(",");
  Serial.print(servoAci);
  Serial.print(",");
  Serial.println(alarmDurumu);

  delay(40);
}
