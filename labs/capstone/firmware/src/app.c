#include "app.h"
#include "hal.h"
#include "link.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CONNECT_TIMEOUT_MS  3000u
#define ACK_TIMEOUT_MS      2000u
#define MAX_SEND_TRIES      3u
#define MAX_SENSOR_FAILS    3u
#define BACKOFF_MIN_MS      1000u
#define BACKOFF_MAX_MS      60000u

static void send_body(const char *body) {
  char frame[LINK_MAX];
  if (link_encode(body, frame, sizeof frame)) hal_write(frame);
  else hal_log("frame too long, not sent");
}

static void on_enter(app_t *a) {
  char b[LINK_MAX];
  switch (a->state) {
    case ST_BOOT:
      a->sensor_fails = 0;
      break;
    case ST_CONNECTING:                       /* say hello, then wait for $L,1 */
      snprintf(b, sizeof b, "H,%lu", (unsigned long)a->boot_id);
      send_body(b);
      break;
    case ST_ONLINE:
      a->backoff_ms = BACKOFF_MIN_MS;
      a->sent_seq = 0;
      break;
    case ST_OFFLINE:                          /* exponential backoff + jitter */
      a->wait_ms = a->backoff_ms + hal_random() % (a->backoff_ms / 2u + 1u);
      a->backoff_ms = a->backoff_ms * 2u > BACKOFF_MAX_MS ? BACKOFF_MAX_MS
                                                          : a->backoff_ms * 2u;
      break;
    default: break;
  }
}

void app_event(app_t *a, event_t ev) {
  state_t next;
  char b[LINK_MAX];
  if (!fsm_next(a->state, ev, &next)) {
    a->rejected_events++;
    snprintf(b, sizeof b, "REJECTED %s in %s", event_name(ev), state_name(a->state));
    hal_log(b);
    return;
  }
  snprintf(b, sizeof b, "%s --%s--> %s", state_name(a->state), event_name(ev),
           state_name(next));
  hal_log(b);
  a->state = next;
  a->state_since = hal_millis();
  on_enter(a);
}

void app_init(app_t *a, uint32_t boot_id, uint32_t sample_ms) {
  memset(a, 0, sizeof *a);
  queue_init(&a->queue);
  a->boot_id = boot_id;
  a->sample_ms = sample_ms;
  a->backoff_ms = BACKOFF_MIN_MS;
  a->state = ST_BOOT;
  a->state_since = hal_millis();
  a->last_sample = a->state_since - sample_ms;   /* sample immediately */
}

static void sample(app_t *a) {
  reading_t r = { .t_ms = hal_millis() };
  if (hal_sensor_read(&r.temp_cC, &r.rh_cpct)) {
    a->sensor_fails = 0;
    if (a->state == ST_FAULT) app_event(a, EV_SENSOR_OK);
    r.seq = ++a->seq;
    queue_push(&a->queue, r);
  } else if (a->state != ST_FAULT && ++a->sensor_fails >= MAX_SENSOR_FAILS) {
    app_event(a, EV_SENSOR_FAIL);
  }
}

static void transmit(app_t *a, uint32_t now) {
  reading_t r;
  char b[LINK_MAX];
  if (a->sent_seq) {                             /* one message is in flight */
    if (now - a->sent_at < ACK_TIMEOUT_MS) return;
    if (++a->send_tries >= MAX_SEND_TRIES) {
      a->send_tries = 0;
      app_event(a, EV_LINK_DOWN);
      return;
    }
  }
  if (!queue_peek(&a->queue, &r)) return;
  /* age, not a date: the device has no real-time clock */
  snprintf(b, sizeof b, "T,%lu,%lu,%lu,%d,%u", (unsigned long)a->boot_id,
           (unsigned long)r.seq, (unsigned long)(now - r.t_ms), r.temp_cC, r.rh_cpct);
  send_body(b);
  a->sent_seq = r.seq;
  a->sent_at = now;
}

void app_tick(app_t *a) {
  uint32_t now = hal_millis();
  uint32_t in_state = now - a->state_since;      /* safe across wrap-around */
  switch (a->state) {
    case ST_BOOT: {
      int16_t t; uint16_t h;
      if (hal_sensor_read(&t, &h)) app_event(a, EV_SELFTEST_OK);
      else app_event(a, EV_SELFTEST_FAIL);
      return;
    }
    case ST_CONNECTING:
      if (in_state >= CONNECT_TIMEOUT_MS) app_event(a, EV_LINK_DOWN);
      break;
    case ST_OFFLINE:
      if (in_state >= a->wait_ms) app_event(a, EV_RETRY);
      break;
    case ST_RECOVERY:                            /* old image is still in place */
      app_event(a, EV_ROLLED_BACK);
      return;
    case ST_UPDATING:
      return;                                    /* no sampling during an update */
    default: break;
  }
  if (now - a->last_sample >= a->sample_ms) {
    a->last_sample = now;
    sample(a);
  }
  if (a->state == ST_ONLINE) transmit(a, now);
}

void app_on_frame(app_t *a, const char *frame) {
  char b[LINK_MAX];
  if (!link_decode(frame, b, sizeof b)) { hal_log("bad frame ignored"); return; }
  if (!strcmp(b, "L,1")) app_event(a, EV_LINK_UP);
  else if (!strcmp(b, "L,0")) app_event(a, EV_LINK_DOWN);
  else if (!strncmp(b, "A,", 2)) {
    uint32_t seq = (uint32_t)strtoul(b + 2, NULL, 10);
    if (a->sent_seq && seq == a->sent_seq) {
      reading_t r;                               /* the head may have been dropped */
      if (queue_peek(&a->queue, &r) && r.seq == seq) queue_pop(&a->queue);
      a->sent_seq = 0;
      a->send_tries = 0;
    }
  }
  else if (!strcmp(b, "U,begin")) app_event(a, EV_UPDATE_REQ);
  else if (!strcmp(b, "U,good"))  app_event(a, EV_UPDATE_OK);
  else if (!strcmp(b, "U,bad"))   app_event(a, EV_UPDATE_BAD);
  else hal_log("unknown command ignored");
}
