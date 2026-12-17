CC     ?= cc
CFLAGS ?= -std=c11 -Wall -Wextra -Wconversion -O1 -g -fsanitize=address,undefined
CORE    = src/app.c src/fsm.c src/queue.c src/link.c
HDR     = $(wildcard src/*.h)

all: build/device build/fsm_cli
build/device:  $(CORE) src/hal_host.c $(HDR) | build
	$(CC) $(CFLAGS) -Isrc $(CORE) src/hal_host.c -o $@
build/fsm_cli: test/fsm_cli.c src/fsm.c $(HDR) | build
	$(CC) $(CFLAGS) -Isrc test/fsm_cli.c src/fsm.c -o $@
build/units:   test/test_units.c $(CORE) $(HDR) | build
	$(CC) $(CFLAGS) -Isrc test/test_units.c $(CORE) -o $@
test: build/units
	./build/units
build:
	mkdir -p build
esp32: # copy the shared C files next to the Arduino sketch
	cp src/app.[ch] src/fsm.[ch] src/queue.[ch] src/link.[ch] src/hal.h esp32/
clean:
	rm -rf build esp32/*.c esp32/*.h
.PHONY: all test clean esp32
