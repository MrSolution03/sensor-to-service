// ESP32 version of hal.h (example platform: Arduino-ESP32 core 3.x).
// Setup: run `make esp32` in firmware/. It copies the shared C files next to
// this sketch. The USB serial cable then carries the same frames as the
// simulator, so gateway.py works unchanged with --serial.
// Change SENSOR_DHT22 to 0 for a BME280 on I2C (SDA 21, SCL 22, 3.3 V).
#define SENSOR_DHT22 1
extern "C" {
#include "app.h"
#include "hal.h"
#include "link.h"
}
#if SENSOR_DHT22
#include <DHT.h>                 // library: "DHT sensor library" (Adafruit)
static DHT sensor(15, DHT22);
#else
#include <Adafruit_BME280.h>     // library: "Adafruit BME280 Library"
static Adafruit_BME280 sensor;
#endif

static app_t app;
static bool sensor_ready = false;

extern "C" {
uint32_t hal_millis(void) { return millis(); }
uint32_t hal_random(void) { return esp_random(); }
void hal_write(const char *line) { Serial.println(line); }
void hal_log(const char *msg) { Serial.print("# "); Serial.println(msg); }

bool hal_sensor_read(int16_t *t, uint16_t *h) {
#if !SENSOR_DHT22
  if (!sensor_ready) sensor_ready = sensor.begin(0x76);   // some boards use 0x77
  if (!sensor_ready) return false;
#endif
  float tc = sensor.readTemperature(), rh = sensor.readHumidity();
  if (isnan(tc) || isnan(rh) || tc < -40 || tc > 85 || rh < 0 || rh > 100) return false;
  *t = (int16_t)lroundf(tc * 100);
  *h = (uint16_t)lroundf(rh * 100);
  return true;
}
}

void setup() {
  Serial.begin(115200);
#if SENSOR_DHT22
  sensor.begin();
  delay(2000);                   // the DHT22 needs time after power-up
#endif
  app_init(&app, esp_random() % 1000000 + 1, 10000);   // one reading every 10 s
}

void loop() {
  static char line[LINK_MAX];
  static size_t n = 0;
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\r') continue;
    if (c != '\n') { if (n + 1 < sizeof line) line[n++] = c; continue; }
    line[n] = '\0'; n = 0;
    app_on_frame(&app, line);
  }
  app_tick(&app);
}
