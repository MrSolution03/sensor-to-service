// Button with an interrupt. The ISR only counts; the loop does the thinking.
const int LED = 25, BUTTON = 27;
const uint32_t STABLE_MS = 20;

volatile uint32_t edges = 0;           // volatile: changed behind the compiler's back

void IRAM_ATTR onEdge() { edges = edges + 1; }

void setup() {
  Serial.begin(115200);
  pinMode(LED, OUTPUT);
  pinMode(BUTTON, INPUT_PULLUP);       // not pressed = HIGH, pressed = LOW
  attachInterrupt(digitalPinToInterrupt(BUTTON), onEdge, CHANGE);
}

void loop() {
  static int stable = HIGH, previous = HIGH;
  static uint32_t changed = 0, presses = 0;
  static bool led = false;
  int raw = digitalRead(BUTTON);
  uint32_t now = millis();
  if (raw != previous) { previous = raw; changed = now; }
  if (raw != stable && now - changed >= STABLE_MS) {
    stable = raw;
    if (stable == LOW) {
      led = !led;
      digitalWrite(LED, led);
      Serial.printf("press %lu, raw edges so far %lu\n", (unsigned long)++presses, (unsigned long)edges);
    }
  }
}
