#ifndef ARSEM_LED_CONTROL_H
#define ARSEM_LED_CONTROL_H

/* Board indicator LED driven by LED_REQUEST. Pure logic: the caller supplies
 * the GPIO write and the clock, so the same code runs on both Picos and on
 * the host test harnesses. */

#include <stdbool.h>
#include <stdint.h>

#include "mavlink.h"

#define LED_CONTROL_DEFAULT_MS 250u
#define LED_CONTROL_MAX_MS 10000u

typedef struct {
  void (*set)(void *context, bool on);
  void *context;
  uint32_t boot_id;
  uint8_t system, component;   /* identity used in LED_STATUS */
  uint8_t action;              /* LED_ACTION now in effect */
  uint16_t on_ms, off_ms, remaining;
  bool level;
  uint32_t phase_started;
  /* Last accepted request, for duplicate replay and the completion report. */
  uint32_t session, request;
  bool have_request;
} led_control_t;

void led_control_init(led_control_t *led, void (*set)(void *, bool), void *context,
                      uint32_t boot_id, uint8_t system, uint8_t component);

/* Apply one LED_REQUEST (already checked to come from the Pi) and pack the
 * LED_STATUS reply into *reply. Returns the LED_RESULT value. */
uint8_t led_control_request(led_control_t *led, const mavlink_led_request_t *request,
                            uint32_t now_ms, mavlink_message_t *reply);

/* Advance blinking. Returns true and packs *done when a finite blink
 * sequence just finished (LED_RESULT_COMPLETED). */
bool led_control_tick(led_control_t *led, uint32_t now_ms, mavlink_message_t *done);

#endif
