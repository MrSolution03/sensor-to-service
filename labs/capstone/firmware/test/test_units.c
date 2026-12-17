/* Unit tests with a fake clock and a fake sensor: no waiting, no hardware. */
#include "app.h"
#include "hal.h"
#include "link.h"
#include <stdio.h>
#include <string.h>

static uint32_t t; static bool ok = true; static char last[LINK_MAX]; static int sent;
uint32_t hal_millis(void) { return t; }
uint32_t hal_random(void) { return 0; }
void hal_write(const char *l) { snprintf(last, sizeof last, "%s", l); sent++; }
void hal_log(const char *m) { (void)m; }
bool hal_sensor_read(int16_t *a, uint16_t *b) { *a = -512; *b = 4000; return ok; }

static int fails, checks;
#define CHECK(c) do { checks++; if (!(c)) { fails++; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)

static void frame(app_t *a, const char *body) {
  char f[LINK_MAX]; link_encode(body, f, sizeof f); app_on_frame(a, f);
}
static void run(app_t *a, uint32_t ms) { for (uint32_t e = t + ms; t != e; t++) app_tick(a); }

int main(void) {
  /* link: round trip, then one damaged character */
  char f[LINK_MAX], b[LINK_MAX];
  CHECK(link_encode("A,12", f, sizeof f) && link_decode(f, b, sizeof b) && !strcmp(b, "A,12"));
  f[3] = '9'; CHECK(!link_decode(f, b, sizeof b));
  CHECK(!link_decode("$*00", b, sizeof b)); CHECK(!link_decode("$A,1*", b, sizeof b));

  /* queue: boundary at exactly full, then one more */
  queue_t q; reading_t r = {0}; queue_init(&q);
  for (r.seq = 1; r.seq <= QUEUE_CAP; r.seq++) queue_push(&q, r);
  CHECK(q.count == QUEUE_CAP && q.dropped == 0);
  queue_push(&q, r); CHECK(q.count == QUEUE_CAP && q.dropped == 1);
  CHECK(queue_peek(&q, &r) && r.seq == 2);
  while (queue_pop(&q)) {} CHECK(!queue_peek(&q, &r));

  /* app: start close to the 32-bit wrap so every timer crosses it */
  app_t a; t = 0xFFFFFFFFu - 1500u;
  app_init(&a, 7, 1000); run(&a, 2);
  CHECK(a.state == ST_CONNECTING && !strncmp(last, "$H,7*", 5));
  frame(&a, "L,1"); CHECK(a.state == ST_ONLINE);
  run(&a, 2); CHECK(!strncmp(last, "$T,7,1,", 7) && strstr(last, ",-512,4000*"));
  frame(&a, "A,99"); CHECK(a.queue.count == 1);      /* wrong ACK changes nothing */
  frame(&a, "A,1");  CHECK(a.queue.count == 0);
  run(&a, 9000); CHECK(a.state != ST_ONLINE);        /* no ACKs: link is declared down */
  uint16_t before = a.queue.count; run(&a, 5000);
  CHECK(a.queue.count > before);                     /* still sampling offline */
  CHECK(a.backoff_ms <= 60000u);
  ok = false; run(&a, 4000); CHECK(a.state == ST_FAULT);
  ok = true;  run(&a, 1001); CHECK(a.state == ST_CONNECTING);
  frame(&a, "U,begin"); CHECK(a.state == ST_CONNECTING && a.rejected_events == 1);
  frame(&a, "L,1"); frame(&a, "U,begin"); CHECK(a.state == ST_UPDATING);
  int s0 = sent; run(&a, 3000); CHECK(sent == s0);   /* silent while updating */
  frame(&a, "U,bad"); CHECK(a.state == ST_RECOVERY);
  run(&a, 1); CHECK(a.state == ST_BOOT);
  printf("%d checks, %d failed\n", checks, fails);
  return fails != 0;
}
