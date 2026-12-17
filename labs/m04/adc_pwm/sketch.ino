// Potentiometer (0 to 3.3 V) controls LED brightness.
// GPIO34 is input-only and on ADC1. Arduino-ESP32 core 3.x API.
const int LED = 25, POT = 34;

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);            // 0 .. 4095
  ledcAttach(LED, 5000, 8);            // 5 kHz PWM, duty 0 .. 255
}

void loop() {
  uint32_t sum = 0;
  for (int i = 0; i < 16; i++) sum += analogRead(POT);   // average 16 samples
  uint32_t raw = sum / 16;
  uint32_t mv = raw * 3300UL / 4095UL; // ideal formula, not calibrated
  uint32_t duty = raw * 255UL / 4095UL;
  ledcWrite(LED, duty);
  Serial.printf("raw=%lu  ideal=%lu mV  duty=%lu/255\n",
                (unsigned long)raw, (unsigned long)mv, (unsigned long)duty);
  delay(250);                          // acceptable here: nothing else to do
}
