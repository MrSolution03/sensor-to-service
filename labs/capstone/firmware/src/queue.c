#include "queue.h"

void queue_init(queue_t *q) { q->head = 0; q->count = 0; q->dropped = 0; }

void queue_push(queue_t *q, reading_t r) {
  if (q->count == QUEUE_CAP) {            /* full: forget the oldest */
    q->head = (uint16_t)((q->head + 1u) % QUEUE_CAP);
    q->count--;
    q->dropped++;
  }
  q->buf[(q->head + q->count) % QUEUE_CAP] = r;
  q->count++;
}

bool queue_peek(const queue_t *q, reading_t *out) {
  if (q->count == 0) return false;
  *out = q->buf[q->head];
  return true;
}

bool queue_pop(queue_t *q) {
  if (q->count == 0) return false;
  q->head = (uint16_t)((q->head + 1u) % QUEUE_CAP);
  q->count--;
  return true;
}
