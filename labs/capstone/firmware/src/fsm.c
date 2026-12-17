#include "fsm.h"
#include <stddef.h>

typedef struct { state_t from; event_t ev; state_t to; } row_t;

static const row_t TABLE[] = {
  { ST_BOOT,       EV_SELFTEST_OK,   ST_CONNECTING },
  { ST_BOOT,       EV_SELFTEST_FAIL, ST_FAULT      },
  { ST_CONNECTING, EV_LINK_UP,       ST_ONLINE     },
  { ST_CONNECTING, EV_LINK_DOWN,     ST_OFFLINE    },
  { ST_CONNECTING, EV_SENSOR_FAIL,   ST_FAULT      },
  { ST_ONLINE,     EV_LINK_DOWN,     ST_OFFLINE    },
  { ST_ONLINE,     EV_SENSOR_FAIL,   ST_FAULT      },
  { ST_ONLINE,     EV_UPDATE_REQ,    ST_UPDATING   },
  { ST_OFFLINE,    EV_RETRY,         ST_CONNECTING },
  { ST_OFFLINE,    EV_SENSOR_FAIL,   ST_FAULT      },
  { ST_FAULT,      EV_SENSOR_OK,     ST_CONNECTING },
  { ST_UPDATING,   EV_UPDATE_OK,     ST_BOOT       },
  { ST_UPDATING,   EV_UPDATE_BAD,    ST_RECOVERY   },
  { ST_RECOVERY,   EV_ROLLED_BACK,   ST_BOOT       },
};

bool fsm_next(state_t now, event_t ev, state_t *next) {
  for (size_t i = 0; i < sizeof TABLE / sizeof TABLE[0]; i++) {
    if (TABLE[i].from == now && TABLE[i].ev == ev) {
      *next = TABLE[i].to;
      return true;
    }
  }
  return false;
}

static const char *const STATES[ST_COUNT] = {
  "BOOT", "CONNECTING", "ONLINE", "OFFLINE", "FAULT", "UPDATING", "RECOVERY" };
static const char *const EVENTS[EV_COUNT] = {
  "SELFTEST_OK", "SELFTEST_FAIL", "LINK_UP", "LINK_DOWN", "RETRY", "SENSOR_FAIL",
  "SENSOR_OK", "UPDATE_REQ", "UPDATE_OK", "UPDATE_BAD", "ROLLED_BACK" };

const char *state_name(state_t s) { return s < ST_COUNT ? STATES[s] : "?"; }
const char *event_name(event_t e) { return e < EV_COUNT ? EVENTS[e] : "?"; }
