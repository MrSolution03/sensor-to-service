/* Computer version of the HAL plus main(). The "sensor" is a formula and the
   "serial cable" is stdin/stdout, so every value here is SIMULATED.
   Type  sensor off  or  sensor on  to break and repair the fake sensor. */
#define _POSIX_C_SOURCE 200809L
#include "app.h"
#include "hal.h"
#include "link.h"
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

static bool sensor_ok = true;
static uint32_t rng = 1;

uint32_t hal_millis(void) {
  struct timespec ts;
  clock_gettime(CLOCK_MONOTONIC, &ts);
  return (uint32_t)((uint64_t)ts.tv_sec * 1000u + (uint64_t)ts.tv_nsec / 1000000u);
}
uint32_t hal_random(void) {                     /* xorshift: fine for jitter, */
  rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5;  /* never for secrets */
  return rng;
}
void hal_write(const char *line) { puts(line); fflush(stdout); }
void hal_log(const char *msg) { fprintf(stderr, "[%8lu] %s\n", (unsigned long)hal_millis(), msg); }

bool hal_sensor_read(int16_t *t, uint16_t *h) {
  if (!sensor_ok) return false;
  uint32_t ph = (hal_millis() / 1000u) % 120u;  /* slow triangle wave */
  int32_t tri = ph < 60u ? (int32_t)ph : 120 - (int32_t)ph;
  *t = (int16_t)(2200 + tri * 8 + (int32_t)(hal_random() % 11u) - 5);
  *h = (uint16_t)(5500 - tri * 10 + (int32_t)(hal_random() % 21u));
  return true;
}

int main(void) {
  const char *s = getenv("SAMPLE_MS");
  uint32_t sample_ms = s ? (uint32_t)strtoul(s, NULL, 10) : 2000u;
  if (sample_ms < 20u) sample_ms = 20u;
  rng = (uint32_t)time(NULL) ^ ((uint32_t)getpid() << 16);
  if (rng == 0) rng = 1;
  uint32_t boot_id = hal_random() % 1000000u + 1u;

  app_t app;
  app_init(&app, boot_id, sample_ms);
  char line[LINK_MAX]; size_t n = 0; bool skip = false;
  struct pollfd p = { .fd = STDIN_FILENO, .events = POLLIN };
  for (;;) {
    app_tick(&app);
    if (poll(&p, 1, 10) <= 0) continue;
    char c;
    if (read(STDIN_FILENO, &c, 1) <= 0) return 0;   /* gateway closed the cable */
    while (c != '\n') {
      if (n + 1 < sizeof line) line[n++] = c; else skip = true;  /* too long */
      if (poll(&p, 1, 0) <= 0 || read(STDIN_FILENO, &c, 1) <= 0) { c = 0; break; }
    }
    if (c != '\n') continue;
    line[n] = '\0'; n = 0;
    if (skip) { skip = false; hal_log("line too long, ignored"); continue; }
    if (!strcmp(line, "sensor off")) { sensor_ok = false; continue; }
    if (!strcmp(line, "sensor on"))  { sensor_ok = true;  continue; }
    app_on_frame(&app, line);
  }
}
