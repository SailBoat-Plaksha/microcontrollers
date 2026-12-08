#ifndef SENSOR_NODE_H
#define SENSOR_NODE_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "mavlink.h"

#define SENSOR_FRAME_BYTES 64u
#define SENSOR_QUEUE_CAPACITY 8u
#define SENSOR_CACHE_CAPACITY 8u
/* Sensor NODE_HEALTH.fault_flags (sensor-local meaning):
 * bit0 SD storage offline, bit1 log loss since boot, bit2 GPS stale (>3 s). */
#define SENSOR_HEALTH_SD_OFFLINE 0x1u
#define SENSOR_HEALTH_LOG_LOSS   0x2u
#define SENSOR_HEALTH_GPS_STALE  0x4u

typedef uint32_t (*sensor_clock_fn)(void *context);
typedef struct {
    sensor_clock_fn clock_ms;
    void *clock_context;
    uint32_t boot_id;
    uint8_t i2c_address;
    uint8_t sda_pin, scl_pin;
} sensor_config_t;
typedef struct {
    uint8_t frames[SENSOR_QUEUE_CAPACITY][SENSOR_FRAME_BYTES];
    uint8_t tx_kind[SENSOR_QUEUE_CAPACITY];
    uint8_t head, count;
    uint32_t dependency_drops, result_drops, telemetry_coalesced;
    uint32_t malformed, rejected, timeouts;
    uint16_t storage_faults;
    bool gps_stale;  /* reported as SENSOR_HEALTH_GPS_STALE */
    void (*log_sample)(const mavlink_message_t *message);
} sensor_node_t;

void sensor_node_init(sensor_node_t *node, const sensor_config_t *config);
void sensor_node_publish_gps(sensor_node_t *node, const mavlink_gps_raw_int_t *fix);
void sensor_node_tick(sensor_node_t *node);
bool sensor_node_receive(sensor_node_t *node, const uint8_t frame[SENSOR_FRAME_BYTES]);
/* Local Pi-facing API; session zero is reserved for this board-only route. */
bool sensor_node_request_local(sensor_node_t *node, uint32_t request_id,
                               uint16_t timeout_ms, uint16_t max_age_ms);
bool sensor_node_take_tx(sensor_node_t *node, uint8_t frame[SENSOR_FRAME_BYTES]);
uint32_t sensor_node_now(const sensor_node_t *node);
/* Board status LED for LED_REQUEST led 0; call after sensor_node_init. */
void sensor_node_attach_led(void (*set)(void *context, bool on), void *context);
#endif
