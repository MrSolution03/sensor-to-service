/* Two threads add to one counter.  cc -O1 -pthread race.c -o race && ./race
   Add -DUSE_MUTEX to protect the counter. Add -fsanitize=thread to see the report. */
#include <pthread.h>
#include <stdio.h>
#define ROUNDS 1000000

static volatile long counter;          /* volatile does NOT make this safe */
static pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER;

static void *add(void *arg) {
  (void)arg;
  for (int i = 0; i < ROUNDS; i++) {
#ifdef USE_MUTEX
    pthread_mutex_lock(&m);
#endif
    counter = counter + 1;             /* read, add, write: three steps */
#ifdef USE_MUTEX
    pthread_mutex_unlock(&m);
#endif
  }
  return NULL;
}

int main(void) {
  pthread_t a, b;
  pthread_create(&a, NULL, add, NULL);
  pthread_create(&b, NULL, add, NULL);
  pthread_join(a, NULL);
  pthread_join(b, NULL);
  printf("expected %d, got %ld, lost %ld\n", 2 * ROUNDS, counter, 2L * ROUNDS - counter);
  return 0;
}
