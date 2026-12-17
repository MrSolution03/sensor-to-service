/* Reads event numbers, prints the state after each one. Used by pytest to
   compare this C table with model/device_fsm.json. */
#include "fsm.h"
#include <stdio.h>
#include <string.h>
int main(void) {
  char w[40]; state_t s = ST_BOOT;
  while (scanf("%39s", w) == 1) {
    int e = 0;
    while (e < EV_COUNT && strcmp(w, event_name((event_t)e))) e++;
    if (!strcmp(w, "RESET")) { s = ST_BOOT; puts("BOOT"); continue; }
    if (e == EV_COUNT) { puts("UNKNOWN"); continue; }
    if (fsm_next(s, (event_t)e, &s)) puts(state_name(s)); else puts("REJECTED");
  }
  return 0;
}
