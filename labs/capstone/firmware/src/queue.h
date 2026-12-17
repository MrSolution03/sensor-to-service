/* Fixed-size store-and-forward queue. No malloc: memory use is known at
   compile time. When full, the OLDEST reading is dropped and counted. */
#ifndef QUEUE_H
#define QUEUE_H
#include <stdbool.h>
#include <stdint.h>
#define QUEUE_CAP 64u

typedef struct {
  uint32_t seq;        /* counts up from 1 after each boot */
  uint32_t t_ms;       /* uptime when sampled, milliseconds */
  int16_t  temp_cC;    /* hundredths of a degree Celsius: 2345 = 23.45 C */
  uint16_t rh_cpct;    /* hundredths of a percent: 5510 = 55.10 %RH */
} reading_t;

typedef struct {
  reading_t buf[QUEUE_CAP];
  uint16_t head, count;
  uint32_t dropped;
} queue_t;

void queue_init(queue_t *q);
void queue_push(queue_t *q, reading_t r);
bool queue_peek(const queue_t *q, reading_t *out);
bool queue_pop(queue_t *q);
#endif
