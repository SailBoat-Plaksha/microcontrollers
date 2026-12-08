#include "led_control.h"

#include <string.h>

#define GROUND_SYSTEM 255u
#define GROUND_COMPONENT 190u

static void write_level(led_control_t *led, bool on) {
  led->level = on;
  if (led->set) led->set(led->context, on);
}

static void pack_status(const led_control_t *led, uint32_t session, uint32_t request,
                        uint8_t led_index, uint8_t result, mavlink_message_t *out) {
  bool blinking = led->action == LED_ACTION_BLINK;
  mavlink_msg_led_status_pack(led->system, led->component, out, session, request, led->boot_id,
                              blinking ? led->on_ms : 0, blinking ? led->off_ms : 0,
                              blinking ? led->remaining : 0, led_index, led->action, result,
                              GROUND_SYSTEM, GROUND_COMPONENT);
}

void led_control_init(led_control_t *led, void (*set)(void *, bool), void *context,
                      uint32_t boot_id, uint8_t system, uint8_t component) {
  memset(led, 0, sizeof(*led));
  led->set = set;
  led->context = context;
  led->boot_id = boot_id;
  led->system = system;
  led->component = component;
  led->action = LED_ACTION_OFF;
  write_level(led, false);
}

uint8_t led_control_request(led_control_t *led, const mavlink_led_request_t *r,
                            uint32_t now, mavlink_message_t *reply) {
  /* A retransmitted request is answered again without restarting the sequence. */
  if (led->have_request && r->ground_session == led->session && r->request_id == led->request) {
    pack_status(led, r->ground_session, r->request_id, r->led, LED_RESULT_ACCEPTED, reply);
    return LED_RESULT_ACCEPTED;
  }
  uint16_t on_ms = r->on_ms ? r->on_ms : LED_CONTROL_DEFAULT_MS;
  uint16_t off_ms = r->off_ms ? r->off_ms : LED_CONTROL_DEFAULT_MS;
  if (r->ground_session == 0 || r->request_id == 0 || r->led != 0 ||
      r->action > LED_ACTION_BLINK ||
      (r->action == LED_ACTION_BLINK && (on_ms > LED_CONTROL_MAX_MS || off_ms > LED_CONTROL_MAX_MS))) {
    pack_status(led, r->ground_session, r->request_id, r->led, LED_RESULT_INVALID, reply);
    return LED_RESULT_INVALID;
  }
  led->session = r->ground_session;
  led->request = r->request_id;
  led->have_request = true;
  led->action = r->action;
  led->phase_started = now;
  if (r->action == LED_ACTION_BLINK) {
    led->on_ms = on_ms;
    led->off_ms = off_ms;
    led->remaining = r->count;
    write_level(led, true);
  } else {
    led->on_ms = led->off_ms = led->remaining = 0;
    write_level(led, r->action == LED_ACTION_ON);
  }
  pack_status(led, r->ground_session, r->request_id, r->led, LED_RESULT_ACCEPTED, reply);
  return LED_RESULT_ACCEPTED;
}

bool led_control_tick(led_control_t *led, uint32_t now, mavlink_message_t *done) {
  if (led->action != LED_ACTION_BLINK) return false;
  uint32_t elapsed = now - led->phase_started;
  if (led->level) {
    if (elapsed < led->on_ms) return false;
    led->phase_started += led->on_ms;
    write_level(led, false);
    if (led->remaining && --led->remaining == 0) {
      led->action = LED_ACTION_OFF;
      pack_status(led, led->session, led->request, 0, LED_RESULT_COMPLETED, done);
      return true;
    }
  } else if (elapsed >= led->off_ms) {
    led->phase_started += led->off_ms;
    write_level(led, true);
  }
  return false;
}
