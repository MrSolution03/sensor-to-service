/* Device state machine. The table here must match model/device_fsm.json;
   tests/test_fsm_conformance.py checks that it does. */
#ifndef FSM_H
#define FSM_H
#include <stdbool.h>

typedef enum { ST_BOOT, ST_CONNECTING, ST_ONLINE, ST_OFFLINE, ST_FAULT,
               ST_UPDATING, ST_RECOVERY, ST_COUNT } state_t;

typedef enum { EV_SELFTEST_OK, EV_SELFTEST_FAIL, EV_LINK_UP, EV_LINK_DOWN,
               EV_RETRY, EV_SENSOR_FAIL, EV_SENSOR_OK, EV_UPDATE_REQ,
               EV_UPDATE_OK, EV_UPDATE_BAD, EV_ROLLED_BACK, EV_COUNT } event_t;

/* Returns true and writes *next if the event is allowed in this state.
   Returns false and leaves *next alone if it is not. */
bool fsm_next(state_t now, event_t ev, state_t *next);
const char *state_name(state_t s);
const char *event_name(event_t e);
#endif
