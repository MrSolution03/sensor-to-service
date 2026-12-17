/* Contains THREE real bugs. Find them with the sanitizers, one at a time:
   cc -std=c11 -Wall -Wextra -g -fsanitize=address,undefined memory_bugs.c -o bugs && ./bugs */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define N 8

static int32_t average(const int16_t *v, size_t n) {
  int32_t sum = 0;
  for (size_t i = 0; i <= n; i++) sum += v[i];
  return sum / (int32_t)n;
}

static void set_name(char *dst, const char *src) { strcpy(dst, src); }

static const char *label(int16_t t) {
  char text[16];
  snprintf(text, sizeof text, "%d.%02d C", t / 100, t % 100);
  return text;
}

int main(void) {
  int16_t samples[N] = { 2310, 2315, 2308, 2322, 2319, 2311, 2316, 2313 };
  char name[8];
  int32_t avg = average(samples, N);
  set_name(name, "greenhouse-01");
  printf("%s: %s\n", name, label((int16_t)avg));
  return 0;
}
