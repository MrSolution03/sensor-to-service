/* Serial frame format:  $<body>*<checksum in hex>
   The checksum is the XOR of every byte of the body. It catches accidental
   corruption. It is NOT a security feature: anybody can compute it. */
#ifndef LINK_H
#define LINK_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#define LINK_MAX 96

uint8_t link_checksum(const char *body, size_t len);
/* Writes "$body*XX" into out. Returns false if it does not fit. */
bool link_encode(const char *body, char *out, size_t cap);
/* Checks the frame and copies the body out. Returns false on any damage. */
bool link_decode(const char *frame, char *body, size_t cap);
#endif
