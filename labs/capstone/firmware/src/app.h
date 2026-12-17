#ifndef APP_H
#define APP_H
#include "fsm.h"
#include "queue.h"

typedef struct {
  state_t  state;
  queue_t  queue;
  uint32_t boot_id, seq;
  uint32_t sample_ms;                 /* how often to sample */
  uint32_t last_sample, state_since;
  uint32_t backoff_ms, wait_ms;       /* reconnect delay: base and with jitter */
  uint32_t sent_seq, sent_at;         /* message waiting for an ACK; 0 = none */
  uint8_t  send_tries, sensor_fails;
  uint32_t rejected_events;
} app_t;

void app_init(app_t *a, uint32_t boot_id, uint32_t sample_ms);
void app_tick(app_t *a);                       /* call often; never blocks */
void app_on_frame(app_t *a, const char *frame);/* a line came from the gateway */
void app_event(app_t *a, event_t ev);
#endif
