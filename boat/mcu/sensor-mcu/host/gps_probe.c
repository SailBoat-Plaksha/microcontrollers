/* Emit the same zero-padded mailbox bytes and SD frames as the sensor node. */
#include "../gps_fix.h"
#include "sensor_node.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static uint8_t logged[64];
static uint16_t length;
static void log_sample(const mavlink_message_t *message) {
    length = mavlink_msg_to_send_buffer(logged, message);
}

int main(void) {
    char sentence[128];
    sensor_node_t node;
    sensor_node_init(&node, NULL);
    node.log_sample = log_sample;
    while (fgets(sentence, sizeof sentence, stdin)) {
        mavlink_gps_raw_int_t fix;
        if (!gps_decode_gga(sentence, 123456, &fix)) continue;
        sensor_node_publish_gps(&node, &fix);
        uint8_t mailbox[SENSOR_FRAME_BYTES];
        assert(sensor_node_take_tx(&node, mailbox));
        assert(length <= sizeof mailbox && memcmp(logged, mailbox, length) == 0);
        if (fwrite(mailbox, 1, sizeof mailbox, stdout) != sizeof mailbox) return 1;
    }
    return 0;
}
