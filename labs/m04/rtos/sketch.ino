// Two FreeRTOS tasks share data through a queue, not through a global variable.
typedef struct { uint32_t n; int16_t temp_cC; } item_t;
QueueHandle_t q;

void sensorTask(void *) {
  uint32_t n = 0;
  for (;;) {
    item_t it = { ++n, (int16_t)(2200 + random(0, 100)) };
    if (xQueueSend(q, &it, 0) != pdTRUE) Serial.println("queue full, reading dropped");
    vTaskDelay(pdMS_TO_TICKS(200));    // sample every 200 ms
  }
}

void uploadTask(void *) {
  item_t it;
  for (;;) {
    if (xQueueReceive(q, &it, portMAX_DELAY) == pdTRUE) {
      Serial.printf("upload #%lu  %d.%02d C  waiting=%u\n", (unsigned long)it.n,
                    it.temp_cC / 100, it.temp_cC % 100, (unsigned)uxQueueMessagesWaiting(q));
      // Every 10th upload is slow, like a weak network.
      vTaskDelay(pdMS_TO_TICKS(it.n % 10 == 0 ? 1500 : 50));
    }
  }
}

void setup() {
  Serial.begin(115200);
  q = xQueueCreate(5, sizeof(item_t));
  xTaskCreate(sensorTask, "sensor", 3072, NULL, 2, NULL);
  xTaskCreate(uploadTask, "upload", 3072, NULL, 1, NULL);
}

void loop() { vTaskDelay(pdMS_TO_TICKS(1000)); }
