#include <WiFi.h>
#include <HTTPClient.h>
#include "DHT.h"

const char* ssid     = "Lahh";
const char* password = "Sokajaaa";

const char* serverName = "http://10.166.106.38:5000/api/sensor";

#define DHTPIN 5
#define DHTTYPE DHT22
#define PIRPIN 22
#define MQ2PIN 21
#define RELAYPIN 23

DHT dht(DHTPIN, DHTTYPE);
unsigned long waktuLama = 0;
const long jedaKirim = 3000; 

void setup() {
  Serial.begin(115200);
  dht.begin();
  pinMode(PIRPIN, INPUT);
  pinMode(MQ2PIN, INPUT);
  pinMode(RELAYPIN, OUTPUT);
  digitalWrite(RELAYPIN, LOW);

  Serial.print("Menghubungkan ke Wi-Fi: ");
  Serial.println(ssid);
  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("");
  Serial.println("Wi-Fi Terhubung!");
  Serial.print("IP Address ESP32: ");
  Serial.println(WiFi.localIP());
}

void loop() {
  unsigned long waktuSekarang = millis();
  if (waktuSekarang - waktuLama >= jedaKirim) {
    waktuLama = waktuSekarang;

    if (WiFi.status() == WL_CONNECTED) {
      HTTPClient http;

      float suhu = dht.readTemperature();
      float kelembaban = dht.readHumidity();
      int gerakan = digitalRead(PIRPIN);


      int gas_raw_pin = digitalRead(MQ2PIN);
      int gas_terdeteksi = (gas_raw_pin == LOW) ? 1 : 0;

      if (isnan(suhu) || isnan(kelembaban)) {
        suhu = 0.0;
        kelembaban = 0.0;
        Serial.println("WARNING: Gagal membaca DHT22! Cek wiring/pull-up resistor.");
      }

      String jsonData = "{";
      jsonData += "\"suhu\":" + String(suhu, 1) + ",";
      jsonData += "\"hum\":" + String(kelembaban, 1) + ",";
      jsonData += "\"motion\":" + String(gerakan) + ",";
      jsonData += "\"gas_raw\":" + String(gas_terdeteksi);
      jsonData += "}";

      http.begin(serverName);
      http.addHeader("Content-Type", "application/json");

      Serial.print("Mengirim data ke Raspi: ");
      Serial.println(jsonData);

      int httpResponseCode = http.POST(jsonData);

      if (httpResponseCode > 0) {
        String response = http.getString();
        Serial.print("Respon Balik dari Raspi (Kontrol Relay): ");
        Serial.println(response);

        if (response == "KONTROL_ON") {
          digitalWrite(RELAYPIN, HIGH);
        } else if (response == "KONTROL_OFF") {
          digitalWrite(RELAYPIN, LOW);
        }
      } else {
        Serial.print("Error saat kirim POST via Wi-Fi: ");
        Serial.println(httpResponseCode);
      }

      http.end();
    } else {
      Serial.println("Wi-Fi Terputus! Mencoba menyambungkan kembali...");
    }
  }
}