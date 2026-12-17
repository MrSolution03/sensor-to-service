// Scan the I2C bus, then ask the chip who it is.
#include <Wire.h>

bool readReg(uint8_t addr, uint8_t reg, uint8_t *out) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;   // no ACK
  if (Wire.requestFrom((int)addr, 1) != 1) return false;
  *out = (uint8_t)Wire.read();
  return true;
}

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22, 100000);          // SDA, SCL, 100 kHz
}

void loop() {
  int found = 0;
  for (uint8_t a = 0x08; a <= 0x77; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) { Serial.printf("ACK from 0x%02X\n", a); found++; }
  }
  if (!found) Serial.println("no device answered: check power, SDA, SCL, GND");
  uint8_t id;
  if (readReg(0x68, 0x75, &id)) Serial.printf("WHO_AM_I = 0x%02X\n", id);
  delay(3000);
}
