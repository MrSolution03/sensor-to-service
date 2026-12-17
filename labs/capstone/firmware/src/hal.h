/* Hardware abstraction layer: the ONLY functions that touch the outside world.
   hal_host.c implements them on a computer, esp32/ implements them on a board. */
#ifndef HAL_H
#define HAL_H
#include <stdbool.h>
#include <stdint.h>

uint32_t hal_millis(void);                 /* uptime in ms, wraps after ~49.7 days */
uint32_t hal_random(void);
void     hal_write(const char *line);      /* send one line to the gateway */
void     hal_log(const char *msg);         /* human-readable debug output */
/* Returns false if the sensor did not answer or the value is impossible. */
bool     hal_sensor_read(int16_t *temp_cC, uint16_t *rh_cpct);
#endif
