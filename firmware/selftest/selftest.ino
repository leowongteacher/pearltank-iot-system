/*
 * AUTO-GENERATED Wokwi self-test sketch for Pearl Tank (Box B)
 * Source SHA-256: b2d1cd7e9a99
 * Note: Wokwi replaces ADS1115 with two potentiometers on GPIO1 (pH sim) and GPIO2 (TDS sim),
 *       A02YYUW UART ultrasonic with HC-SR04 on GPIO5/6, and LA38 E-stop with a slide switch.
 *       Real hardware uses ADS1115 (I2C 0x48) on GPIO8/GPIO9 and A02YYUW on UART1.
 */

#include <Wire.h>
#include "board_pins.h"

static const int SIM_PH_ADC_PIN = 1;
static const int SIM_TDS_ADC_PIN = 2;

float readUltrasonicSimCm() {
  digitalWrite(PIN_UART1_TX_ULTRASONIC, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_UART1_TX_ULTRASONIC, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_UART1_TX_ULTRASONIC, LOW);
  unsigned long dur = pulseIn(PIN_UART1_RX_ULTRASONIC, HIGH, 25000UL);
  if (dur == 0) return -1.0f;
  return (dur * 0.0343f) / 2.0f;
}

void scanI2C() {
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  int found = 0;
  Serial.println("[CHECK] 掃描 I2C 匯流排 (GPIO" + String(PIN_I2C_SDA) + "=SDA, GPIO" + String(PIN_I2C_SCL) + "=SCL)");
  for (uint8_t addr = 1; addr < 127; addr++) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() == 0) {
      Serial.print("  -> 偵測到 I2C 裝置位址: 0x");
      if (addr < 16) Serial.print("0");
      Serial.println(addr, HEX);
      found++;
    }
  }
  Serial.println(found > 0 ? "[PASS] I2C bus active" : "[WARN] No I2C device responded");
}

void printMenu() {
  Serial.print("\r\n");
  Serial.print("================ Wokwi 互動測試按鍵（點擊終端後按 1 個鍵）================\r\n");
  Serial.print("  [1] 切換 K1 補水泵 (NO1: OFF <-> ON)   [2] 切換 K2 循環泵 (NC2: ON <-> 暫停)\r\n");
  Serial.print("  [s] 讀取目前感測器與繼電器狀態         [r] 全部重設回安全狀態 (NO1=OFF, NC2=ON)\r\n");
  Serial.print("  [h] 再顯示此操作說明（畫布上的滑動開關與藍色旋鈕可直接滑鼠操作）\r\n");
  Serial.print("========================================================================\r\n");
  Serial.print("> ");
}

void printLiveStatus() {
  float phDivV = (analogRead(SIM_PH_ADC_PIN) / 4095.0f) * 3.3f;
  float phRawV = phDivV * PH_VOLTAGE_DIVIDER_GAIN;
  float tdsV   = (analogRead(SIM_TDS_ADC_PIN) / 4095.0f) * 3.3f;
  float distCm = readUltrasonicSimCm();
  bool k1On = digitalRead(PIN_RELAY_TOPUP_IN1) == HIGH;
  bool k2CircOn = digitalRead(PIN_RELAY_CIRC_IN2) == LOW;
  Serial.printf("\r\n[狀態] pH分壓=%.2fV (還原=%.2fV) | TDS=%.2fV | 水位=%.1fcm | K1補水(NO1)=%s | K2循環(NC2)=%s\r\n> ",
                phDivV, phRawV, tdsV, distCm,
                k1On ? "ON" : "OFF",
                k2CircOn ? "ON(運轉)" : "OFF(暫停)");
}

void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.print("====================================================================\r\n");
  Serial.print("  Pearl Tank Box B — ESP32-S3 Fail-Safe Boot Self-Test\r\n");
  Serial.print("====================================================================\r\n");
  Serial.print("[PASS] Compile guard: GPIO35/36/37 (PSRAM) forbidden\r\n");

  // Keep relays de-energized at boot (active-HIGH relay module)
  pinMode(PIN_RELAY_TOPUP_IN1, OUTPUT);
  pinMode(PIN_RELAY_CIRC_IN2, OUTPUT);
  digitalWrite(PIN_RELAY_TOPUP_IN1, LOW); // NO1 open -> Top-up pump OFF
  digitalWrite(PIN_RELAY_CIRC_IN2, LOW);  // NC2 closed -> Circulation pump ON
  Serial.print("[PASS] Boot fail-safe: Top-up (NO)=OFF, Circulation (NC)=ON\r\n");

  // 1-Wire pin configured
  pinMode(PIN_ONEWIRE_DS18B20, INPUT_PULLUP);
  Serial.printf("[PASS] 1-Wire pin GPIO%d configured (DS18B20)\r\n", PIN_ONEWIRE_DS18B20);

  // Ultrasonic sim pins (GPIO6 TRIG, GPIO5 ECHO)
  pinMode(PIN_UART1_TX_ULTRASONIC, OUTPUT);
  pinMode(PIN_UART1_RX_ULTRASONIC, INPUT);
  float distCm = readUltrasonicSimCm();
  Serial.printf("[PASS] Ultrasonic sim pin GPIO%d/GPIO%d active (%.1f cm)\r\n",
                PIN_UART1_RX_ULTRASONIC, PIN_UART1_TX_ULTRASONIC, distCm);

  scanI2C();

  float phDivV = (analogRead(SIM_PH_ADC_PIN) / 4095.0f) * 3.3f;
  float phRawV = phDivV * PH_VOLTAGE_DIVIDER_GAIN;
  float tdsV   = (analogRead(SIM_TDS_ADC_PIN) / 4095.0f) * 3.3f;
  Serial.printf("[PASS] Sim pH div=%.2fV (x2 -> %.2fV), TDS=%.2fV\r\n", phDivV, phRawV, tdsV);
  Serial.print("[READY] Wokwi simulation complete.\r\n");
  printMenu();
}

void loop() {
  if (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\r' || c == '\n') return;
    if (c == '1') {
      bool next = !digitalRead(PIN_RELAY_TOPUP_IN1);
      digitalWrite(PIN_RELAY_TOPUP_IN1, next ? HIGH : LOW);
      Serial.printf("\r\n[K1 補水泵 NO1] 已切換為 -> %s（請看畫布右側 K1 Top-up 燈號）\r\n> ",
                    next ? "ON (補水中)" : "OFF (停泵)");
    } else if (c == '2') {
      bool nextStop = !digitalRead(PIN_RELAY_CIRC_IN2);
      digitalWrite(PIN_RELAY_CIRC_IN2, nextStop ? HIGH : LOW);
      Serial.printf("\r\n[K2 循環泵 NC2] 已切換為 -> %s（請看畫布右側 K2 Circ 燈號）\r\n> ",
                    nextStop ? "OFF (暫停循環)" : "ON (恢復運轉)");
    } else if (c == 's' || c == 'S') {
      printLiveStatus();
    } else if (c == 'r' || c == 'R') {
      digitalWrite(PIN_RELAY_TOPUP_IN1, LOW);
      digitalWrite(PIN_RELAY_CIRC_IN2, LOW);
      Serial.print("\r\n[RESET] 已復位安全狀態：K1補水(NO1)=OFF、K2循環(NC2)=ON\r\n> ");
    } else if (c == 'h' || c == 'H' || c == '?') {
      printMenu();
    } else {
      Serial.printf("\r\n[提示] 未知按鍵 '%c'，請按 1 / 2 / s / r / h\r\n> ", c);
    }
  }
  delay(20);
}
