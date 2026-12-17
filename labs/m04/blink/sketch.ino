// Blink without delay(): the loop stays free to do other work.
const int LED = 25;                    // example pin for an ESP32 board
const uint32_t PERIOD_MS = 500;
uint32_t last = 0;
bool on = false;

void setup() {
  Serial.begin(115200);
  pinMode(LED, OUTPUT);
  Serial.println("boot");
}

void loop() {
  uint32_t now = millis();
  if (now - last >= PERIOD_MS) {       // subtraction survives the 49.7-day wrap
    last += PERIOD_MS;
    on = !on;
    digitalWrite(LED, on ? HIGH : LOW);
    Serial.printf("%lu ms LED %s\n", (unsigned long)now, on ? "on" : "off");
  }
}
