#include "link.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

uint8_t link_checksum(const char *body, size_t len) {
  uint8_t x = 0;
  for (size_t i = 0; i < len; i++) x ^= (uint8_t)body[i];
  return x;
}

bool link_encode(const char *body, char *out, size_t cap) {
  int n = snprintf(out, cap, "$%s*%02X", body, link_checksum(body, strlen(body)));
  return n > 0 && (size_t)n < cap;
}

bool link_decode(const char *frame, char *body, size_t cap) {
  if (frame[0] != '$') return false;
  const char *star = strchr(frame, '*');
  if (!star) return false;
  size_t len = (size_t)(star - frame) - 1u;
  if (len == 0 || len >= cap) return false;
  if (strspn(star + 1, "0123456789ABCDEFabcdef") != 2) return false;
  if (strtoul(star + 1, NULL, 16) != link_checksum(frame + 1, len)) return false;
  memcpy(body, frame + 1, len);
  body[len] = '\0';
  return true;
}
