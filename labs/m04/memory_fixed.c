#include <stdint.h>
#include <stdio.h>

#define N 8

static int32_t average(const int16_t *v, size_t n) {
  int32_t sum = 0;
  for (size_t i = 0; i < n; i++) sum += v[i];          /* fix 1: < not <= */
  return sum / (int32_t)n;
}

static void set_name(char *dst, size_t cap, const char *src) {
  snprintf(dst, cap, "%s", src);                       /* fix 2: pass the size */
}

static void label(int16_t t, char *out, size_t cap) {  /* fix 3: caller owns memory */
  snprintf(out, cap, "%d.%02d C", t / 100, t % 100);   /* positive values only */
}

int main(void) {
  int16_t samples[N] = { 2310, 2315, 2308, 2322, 2319, 2311, 2316, 2313 };
  char name[16], text[16];
  set_name(name, sizeof name, "greenhouse-01");
  label((int16_t)average(samples, N), text, sizeof text);
  printf("%s: %s\n", name, text);
  return 0;
}
