#pragma once
// MESSAGE LED_STATUS PACKING

#define MAVLINK_MSG_ID_LED_STATUS 200014


typedef struct __mavlink_led_status_t {
 uint32_t ground_session; /*<  ground_session from the request.*/
 uint32_t request_id; /*<  request_id from the request.*/
 uint32_t boot_id; /*<  Boot identity of the reporting node.*/
 uint16_t on_ms; /*< [ms] Active blink on time; zero when not blinking.*/
 uint16_t off_ms; /*< [ms] Active blink off time; zero when not blinking.*/
 uint16_t count_remaining; /*<  Blink pulses still to run; zero for continuous or not blinking.*/
 uint8_t led; /*<  LED index from the request.*/
 uint8_t action; /*<  LED operation now in effect.*/
 uint8_t result; /*<  Outcome of the request.*/
 uint8_t target_system; /*<  System ID of the originating ground client.*/
 uint8_t target_component; /*<  Component ID of the originating ground client.*/
} mavlink_led_status_t;

#define MAVLINK_MSG_ID_LED_STATUS_LEN 23
#define MAVLINK_MSG_ID_LED_STATUS_MIN_LEN 23
#define MAVLINK_MSG_ID_200014_LEN 23
#define MAVLINK_MSG_ID_200014_MIN_LEN 23

#define MAVLINK_MSG_ID_LED_STATUS_CRC 178
#define MAVLINK_MSG_ID_200014_CRC 178



#if MAVLINK_COMMAND_24BIT
#define MAVLINK_MESSAGE_INFO_LED_STATUS { \
    200014, \
    "LED_STATUS", \
    11, \
    {  { "ground_session", NULL, MAVLINK_TYPE_UINT32_T, 0, 0, offsetof(mavlink_led_status_t, ground_session) }, \
         { "request_id", NULL, MAVLINK_TYPE_UINT32_T, 0, 4, offsetof(mavlink_led_status_t, request_id) }, \
         { "boot_id", NULL, MAVLINK_TYPE_UINT32_T, 0, 8, offsetof(mavlink_led_status_t, boot_id) }, \
         { "on_ms", NULL, MAVLINK_TYPE_UINT16_T, 0, 12, offsetof(mavlink_led_status_t, on_ms) }, \
         { "off_ms", NULL, MAVLINK_TYPE_UINT16_T, 0, 14, offsetof(mavlink_led_status_t, off_ms) }, \
         { "count_remaining", NULL, MAVLINK_TYPE_UINT16_T, 0, 16, offsetof(mavlink_led_status_t, count_remaining) }, \
         { "led", NULL, MAVLINK_TYPE_UINT8_T, 0, 18, offsetof(mavlink_led_status_t, led) }, \
         { "action", NULL, MAVLINK_TYPE_UINT8_T, 0, 19, offsetof(mavlink_led_status_t, action) }, \
         { "result", NULL, MAVLINK_TYPE_UINT8_T, 0, 20, offsetof(mavlink_led_status_t, result) }, \
         { "target_system", NULL, MAVLINK_TYPE_UINT8_T, 0, 21, offsetof(mavlink_led_status_t, target_system) }, \
         { "target_component", NULL, MAVLINK_TYPE_UINT8_T, 0, 22, offsetof(mavlink_led_status_t, target_component) }, \
         } \
}
#else
#define MAVLINK_MESSAGE_INFO_LED_STATUS { \
    "LED_STATUS", \
    11, \
    {  { "ground_session", NULL, MAVLINK_TYPE_UINT32_T, 0, 0, offsetof(mavlink_led_status_t, ground_session) }, \
         { "request_id", NULL, MAVLINK_TYPE_UINT32_T, 0, 4, offsetof(mavlink_led_status_t, request_id) }, \
         { "boot_id", NULL, MAVLINK_TYPE_UINT32_T, 0, 8, offsetof(mavlink_led_status_t, boot_id) }, \
         { "on_ms", NULL, MAVLINK_TYPE_UINT16_T, 0, 12, offsetof(mavlink_led_status_t, on_ms) }, \
         { "off_ms", NULL, MAVLINK_TYPE_UINT16_T, 0, 14, offsetof(mavlink_led_status_t, off_ms) }, \
         { "count_remaining", NULL, MAVLINK_TYPE_UINT16_T, 0, 16, offsetof(mavlink_led_status_t, count_remaining) }, \
         { "led", NULL, MAVLINK_TYPE_UINT8_T, 0, 18, offsetof(mavlink_led_status_t, led) }, \
         { "action", NULL, MAVLINK_TYPE_UINT8_T, 0, 19, offsetof(mavlink_led_status_t, action) }, \
         { "result", NULL, MAVLINK_TYPE_UINT8_T, 0, 20, offsetof(mavlink_led_status_t, result) }, \
         { "target_system", NULL, MAVLINK_TYPE_UINT8_T, 0, 21, offsetof(mavlink_led_status_t, target_system) }, \
         { "target_component", NULL, MAVLINK_TYPE_UINT8_T, 0, 22, offsetof(mavlink_led_status_t, target_component) }, \
         } \
}
#endif

/**
 * @brief Pack a led_status message
 * @param system_id ID of this system
 * @param component_id ID of this component (e.g. 200 for IMU)
 * @param msg The MAVLink message to compress the data into
 *
 * @param ground_session  ground_session from the request.
 * @param request_id  request_id from the request.
 * @param boot_id  Boot identity of the reporting node.
 * @param on_ms [ms] Active blink on time; zero when not blinking.
 * @param off_ms [ms] Active blink off time; zero when not blinking.
 * @param count_remaining  Blink pulses still to run; zero for continuous or not blinking.
 * @param led  LED index from the request.
 * @param action  LED operation now in effect.
 * @param result  Outcome of the request.
 * @param target_system  System ID of the originating ground client.
 * @param target_component  Component ID of the originating ground client.
 * @return length of the message in bytes (excluding serial stream start sign)
 */
static inline uint16_t mavlink_msg_led_status_pack(uint8_t system_id, uint8_t component_id, mavlink_message_t* msg,
                               uint32_t ground_session, uint32_t request_id, uint32_t boot_id, uint16_t on_ms, uint16_t off_ms, uint16_t count_remaining, uint8_t led, uint8_t action, uint8_t result, uint8_t target_system, uint8_t target_component)
{
#if MAVLINK_NEED_BYTE_SWAP || !MAVLINK_ALIGNED_FIELDS
    char buf[MAVLINK_MSG_ID_LED_STATUS_LEN];
    _mav_put_uint32_t(buf, 0, ground_session);
    _mav_put_uint32_t(buf, 4, request_id);
    _mav_put_uint32_t(buf, 8, boot_id);
    _mav_put_uint16_t(buf, 12, on_ms);
    _mav_put_uint16_t(buf, 14, off_ms);
    _mav_put_uint16_t(buf, 16, count_remaining);
    _mav_put_uint8_t(buf, 18, led);
    _mav_put_uint8_t(buf, 19, action);
    _mav_put_uint8_t(buf, 20, result);
    _mav_put_uint8_t(buf, 21, target_system);
    _mav_put_uint8_t(buf, 22, target_component);

        memcpy(_MAV_PAYLOAD_NON_CONST(msg), buf, MAVLINK_MSG_ID_LED_STATUS_LEN);
#else
    mavlink_led_status_t packet;
    packet.ground_session = ground_session;
    packet.request_id = request_id;
    packet.boot_id = boot_id;
    packet.on_ms = on_ms;
    packet.off_ms = off_ms;
    packet.count_remaining = count_remaining;
    packet.led = led;
    packet.action = action;
    packet.result = result;
    packet.target_system = target_system;
    packet.target_component = target_component;

        memcpy(_MAV_PAYLOAD_NON_CONST(msg), &packet, MAVLINK_MSG_ID_LED_STATUS_LEN);
#endif

    msg->msgid = MAVLINK_MSG_ID_LED_STATUS;
    return mavlink_finalize_message(msg, system_id, component_id, MAVLINK_MSG_ID_LED_STATUS_MIN_LEN, MAVLINK_MSG_ID_LED_STATUS_LEN, MAVLINK_MSG_ID_LED_STATUS_CRC);
}

/**
 * @brief Pack a led_status message
 * @param system_id ID of this system
 * @param component_id ID of this component (e.g. 200 for IMU)
 * @param status MAVLink status structure
 * @param msg The MAVLink message to compress the data into
 *
 * @param ground_session  ground_session from the request.
 * @param request_id  request_id from the request.
 * @param boot_id  Boot identity of the reporting node.
 * @param on_ms [ms] Active blink on time; zero when not blinking.
 * @param off_ms [ms] Active blink off time; zero when not blinking.
 * @param count_remaining  Blink pulses still to run; zero for continuous or not blinking.
 * @param led  LED index from the request.
 * @param action  LED operation now in effect.
 * @param result  Outcome of the request.
 * @param target_system  System ID of the originating ground client.
 * @param target_component  Component ID of the originating ground client.
 * @return length of the message in bytes (excluding serial stream start sign)
 */
static inline uint16_t mavlink_msg_led_status_pack_status(uint8_t system_id, uint8_t component_id, mavlink_status_t *_status, mavlink_message_t* msg,
                               uint32_t ground_session, uint32_t request_id, uint32_t boot_id, uint16_t on_ms, uint16_t off_ms, uint16_t count_remaining, uint8_t led, uint8_t action, uint8_t result, uint8_t target_system, uint8_t target_component)
{
#if MAVLINK_NEED_BYTE_SWAP || !MAVLINK_ALIGNED_FIELDS
    char buf[MAVLINK_MSG_ID_LED_STATUS_LEN];
    _mav_put_uint32_t(buf, 0, ground_session);
    _mav_put_uint32_t(buf, 4, request_id);
    _mav_put_uint32_t(buf, 8, boot_id);
    _mav_put_uint16_t(buf, 12, on_ms);
    _mav_put_uint16_t(buf, 14, off_ms);
    _mav_put_uint16_t(buf, 16, count_remaining);
    _mav_put_uint8_t(buf, 18, led);
    _mav_put_uint8_t(buf, 19, action);
    _mav_put_uint8_t(buf, 20, result);
    _mav_put_uint8_t(buf, 21, target_system);
    _mav_put_uint8_t(buf, 22, target_component);

        memcpy(_MAV_PAYLOAD_NON_CONST(msg), buf, MAVLINK_MSG_ID_LED_STATUS_LEN);
#else
    mavlink_led_status_t packet;
    packet.ground_session = ground_session;
    packet.request_id = request_id;
    packet.boot_id = boot_id;
    packet.on_ms = on_ms;
    packet.off_ms = off_ms;
    packet.count_remaining = count_remaining;
    packet.led = led;
    packet.action = action;
    packet.result = result;
    packet.target_system = target_system;
    packet.target_component = target_component;

        memcpy(_MAV_PAYLOAD_NON_CONST(msg), &packet, MAVLINK_MSG_ID_LED_STATUS_LEN);
#endif

    msg->msgid = MAVLINK_MSG_ID_LED_STATUS;
#if MAVLINK_CRC_EXTRA
    return mavlink_finalize_message_buffer(msg, system_id, component_id, _status, MAVLINK_MSG_ID_LED_STATUS_MIN_LEN, MAVLINK_MSG_ID_LED_STATUS_LEN, MAVLINK_MSG_ID_LED_STATUS_CRC);
#else
    return mavlink_finalize_message_buffer(msg, system_id, component_id, _status, MAVLINK_MSG_ID_LED_STATUS_MIN_LEN, MAVLINK_MSG_ID_LED_STATUS_LEN);
#endif
}

/**
 * @brief Pack a led_status message on a channel
 * @param system_id ID of this system
 * @param component_id ID of this component (e.g. 200 for IMU)
 * @param chan The MAVLink channel this message will be sent over
 * @param msg The MAVLink message to compress the data into
 * @param ground_session  ground_session from the request.
 * @param request_id  request_id from the request.
 * @param boot_id  Boot identity of the reporting node.
 * @param on_ms [ms] Active blink on time; zero when not blinking.
 * @param off_ms [ms] Active blink off time; zero when not blinking.
 * @param count_remaining  Blink pulses still to run; zero for continuous or not blinking.
 * @param led  LED index from the request.
 * @param action  LED operation now in effect.
 * @param result  Outcome of the request.
 * @param target_system  System ID of the originating ground client.
 * @param target_component  Component ID of the originating ground client.
 * @return length of the message in bytes (excluding serial stream start sign)
 */
static inline uint16_t mavlink_msg_led_status_pack_chan(uint8_t system_id, uint8_t component_id, uint8_t chan,
                               mavlink_message_t* msg,
                                   uint32_t ground_session,uint32_t request_id,uint32_t boot_id,uint16_t on_ms,uint16_t off_ms,uint16_t count_remaining,uint8_t led,uint8_t action,uint8_t result,uint8_t target_system,uint8_t target_component)
{
#if MAVLINK_NEED_BYTE_SWAP || !MAVLINK_ALIGNED_FIELDS
    char buf[MAVLINK_MSG_ID_LED_STATUS_LEN];
    _mav_put_uint32_t(buf, 0, ground_session);
    _mav_put_uint32_t(buf, 4, request_id);
    _mav_put_uint32_t(buf, 8, boot_id);
    _mav_put_uint16_t(buf, 12, on_ms);
    _mav_put_uint16_t(buf, 14, off_ms);
    _mav_put_uint16_t(buf, 16, count_remaining);
    _mav_put_uint8_t(buf, 18, led);
    _mav_put_uint8_t(buf, 19, action);
    _mav_put_uint8_t(buf, 20, result);
    _mav_put_uint8_t(buf, 21, target_system);
    _mav_put_uint8_t(buf, 22, target_component);

        memcpy(_MAV_PAYLOAD_NON_CONST(msg), buf, MAVLINK_MSG_ID_LED_STATUS_LEN);
#else
    mavlink_led_status_t packet;
    packet.ground_session = ground_session;
    packet.request_id = request_id;
    packet.boot_id = boot_id;
    packet.on_ms = on_ms;
    packet.off_ms = off_ms;
    packet.count_remaining = count_remaining;
    packet.led = led;
    packet.action = action;
    packet.result = result;
    packet.target_system = target_system;
    packet.target_component = target_component;

        memcpy(_MAV_PAYLOAD_NON_CONST(msg), &packet, MAVLINK_MSG_ID_LED_STATUS_LEN);
#endif

    msg->msgid = MAVLINK_MSG_ID_LED_STATUS;
    return mavlink_finalize_message_chan(msg, system_id, component_id, chan, MAVLINK_MSG_ID_LED_STATUS_MIN_LEN, MAVLINK_MSG_ID_LED_STATUS_LEN, MAVLINK_MSG_ID_LED_STATUS_CRC);
}

/**
 * @brief Encode a led_status struct
 *
 * @param system_id ID of this system
 * @param component_id ID of this component (e.g. 200 for IMU)
 * @param msg The MAVLink message to compress the data into
 * @param led_status C-struct to read the message contents from
 */
static inline uint16_t mavlink_msg_led_status_encode(uint8_t system_id, uint8_t component_id, mavlink_message_t* msg, const mavlink_led_status_t* led_status)
{
    return mavlink_msg_led_status_pack(system_id, component_id, msg, led_status->ground_session, led_status->request_id, led_status->boot_id, led_status->on_ms, led_status->off_ms, led_status->count_remaining, led_status->led, led_status->action, led_status->result, led_status->target_system, led_status->target_component);
}

/**
 * @brief Encode a led_status struct on a channel
 *
 * @param system_id ID of this system
 * @param component_id ID of this component (e.g. 200 for IMU)
 * @param chan The MAVLink channel this message will be sent over
 * @param msg The MAVLink message to compress the data into
 * @param led_status C-struct to read the message contents from
 */
static inline uint16_t mavlink_msg_led_status_encode_chan(uint8_t system_id, uint8_t component_id, uint8_t chan, mavlink_message_t* msg, const mavlink_led_status_t* led_status)
{
    return mavlink_msg_led_status_pack_chan(system_id, component_id, chan, msg, led_status->ground_session, led_status->request_id, led_status->boot_id, led_status->on_ms, led_status->off_ms, led_status->count_remaining, led_status->led, led_status->action, led_status->result, led_status->target_system, led_status->target_component);
}

/**
 * @brief Encode a led_status struct with provided status structure
 *
 * @param system_id ID of this system
 * @param component_id ID of this component (e.g. 200 for IMU)
 * @param status MAVLink status structure
 * @param msg The MAVLink message to compress the data into
 * @param led_status C-struct to read the message contents from
 */
static inline uint16_t mavlink_msg_led_status_encode_status(uint8_t system_id, uint8_t component_id, mavlink_status_t* _status, mavlink_message_t* msg, const mavlink_led_status_t* led_status)
{
    return mavlink_msg_led_status_pack_status(system_id, component_id, _status, msg,  led_status->ground_session, led_status->request_id, led_status->boot_id, led_status->on_ms, led_status->off_ms, led_status->count_remaining, led_status->led, led_status->action, led_status->result, led_status->target_system, led_status->target_component);
}

/**
 * @brief Send a led_status message
 * @param chan MAVLink channel to send the message
 *
 * @param ground_session  ground_session from the request.
 * @param request_id  request_id from the request.
 * @param boot_id  Boot identity of the reporting node.
 * @param on_ms [ms] Active blink on time; zero when not blinking.
 * @param off_ms [ms] Active blink off time; zero when not blinking.
 * @param count_remaining  Blink pulses still to run; zero for continuous or not blinking.
 * @param led  LED index from the request.
 * @param action  LED operation now in effect.
 * @param result  Outcome of the request.
 * @param target_system  System ID of the originating ground client.
 * @param target_component  Component ID of the originating ground client.
 */
#ifdef MAVLINK_USE_CONVENIENCE_FUNCTIONS

static inline void mavlink_msg_led_status_send(mavlink_channel_t chan, uint32_t ground_session, uint32_t request_id, uint32_t boot_id, uint16_t on_ms, uint16_t off_ms, uint16_t count_remaining, uint8_t led, uint8_t action, uint8_t result, uint8_t target_system, uint8_t target_component)
{
#if MAVLINK_NEED_BYTE_SWAP || !MAVLINK_ALIGNED_FIELDS
    char buf[MAVLINK_MSG_ID_LED_STATUS_LEN];
    _mav_put_uint32_t(buf, 0, ground_session);
    _mav_put_uint32_t(buf, 4, request_id);
    _mav_put_uint32_t(buf, 8, boot_id);
    _mav_put_uint16_t(buf, 12, on_ms);
    _mav_put_uint16_t(buf, 14, off_ms);
    _mav_put_uint16_t(buf, 16, count_remaining);
    _mav_put_uint8_t(buf, 18, led);
    _mav_put_uint8_t(buf, 19, action);
    _mav_put_uint8_t(buf, 20, result);
    _mav_put_uint8_t(buf, 21, target_system);
    _mav_put_uint8_t(buf, 22, target_component);

    _mav_finalize_message_chan_send(chan, MAVLINK_MSG_ID_LED_STATUS, buf, MAVLINK_MSG_ID_LED_STATUS_MIN_LEN, MAVLINK_MSG_ID_LED_STATUS_LEN, MAVLINK_MSG_ID_LED_STATUS_CRC);
#else
    mavlink_led_status_t packet;
    packet.ground_session = ground_session;
    packet.request_id = request_id;
    packet.boot_id = boot_id;
    packet.on_ms = on_ms;
    packet.off_ms = off_ms;
    packet.count_remaining = count_remaining;
    packet.led = led;
    packet.action = action;
    packet.result = result;
    packet.target_system = target_system;
    packet.target_component = target_component;

    _mav_finalize_message_chan_send(chan, MAVLINK_MSG_ID_LED_STATUS, (const char *)&packet, MAVLINK_MSG_ID_LED_STATUS_MIN_LEN, MAVLINK_MSG_ID_LED_STATUS_LEN, MAVLINK_MSG_ID_LED_STATUS_CRC);
#endif
}

/**
 * @brief Send a led_status message
 * @param chan MAVLink channel to send the message
 * @param struct The MAVLink struct to serialize
 */
static inline void mavlink_msg_led_status_send_struct(mavlink_channel_t chan, const mavlink_led_status_t* led_status)
{
#if MAVLINK_NEED_BYTE_SWAP || !MAVLINK_ALIGNED_FIELDS
    mavlink_msg_led_status_send(chan, led_status->ground_session, led_status->request_id, led_status->boot_id, led_status->on_ms, led_status->off_ms, led_status->count_remaining, led_status->led, led_status->action, led_status->result, led_status->target_system, led_status->target_component);
#else
    _mav_finalize_message_chan_send(chan, MAVLINK_MSG_ID_LED_STATUS, (const char *)led_status, MAVLINK_MSG_ID_LED_STATUS_MIN_LEN, MAVLINK_MSG_ID_LED_STATUS_LEN, MAVLINK_MSG_ID_LED_STATUS_CRC);
#endif
}

#if MAVLINK_MSG_ID_LED_STATUS_LEN <= MAVLINK_MAX_PAYLOAD_LEN
/*
  This variant of _send() can be used to save stack space by reusing
  memory from the receive buffer.  The caller provides a
  mavlink_message_t which is the size of a full mavlink message. This
  is usually the receive buffer for the channel, and allows a reply to an
  incoming message with minimum stack space usage.
 */
static inline void mavlink_msg_led_status_send_buf(mavlink_message_t *msgbuf, mavlink_channel_t chan,  uint32_t ground_session, uint32_t request_id, uint32_t boot_id, uint16_t on_ms, uint16_t off_ms, uint16_t count_remaining, uint8_t led, uint8_t action, uint8_t result, uint8_t target_system, uint8_t target_component)
{
#if MAVLINK_NEED_BYTE_SWAP || !MAVLINK_ALIGNED_FIELDS
    char *buf = (char *)msgbuf;
    _mav_put_uint32_t(buf, 0, ground_session);
    _mav_put_uint32_t(buf, 4, request_id);
    _mav_put_uint32_t(buf, 8, boot_id);
    _mav_put_uint16_t(buf, 12, on_ms);
    _mav_put_uint16_t(buf, 14, off_ms);
    _mav_put_uint16_t(buf, 16, count_remaining);
    _mav_put_uint8_t(buf, 18, led);
    _mav_put_uint8_t(buf, 19, action);
    _mav_put_uint8_t(buf, 20, result);
    _mav_put_uint8_t(buf, 21, target_system);
    _mav_put_uint8_t(buf, 22, target_component);

    _mav_finalize_message_chan_send(chan, MAVLINK_MSG_ID_LED_STATUS, buf, MAVLINK_MSG_ID_LED_STATUS_MIN_LEN, MAVLINK_MSG_ID_LED_STATUS_LEN, MAVLINK_MSG_ID_LED_STATUS_CRC);
#else
    mavlink_led_status_t *packet = (mavlink_led_status_t *)msgbuf;
    packet->ground_session = ground_session;
    packet->request_id = request_id;
    packet->boot_id = boot_id;
    packet->on_ms = on_ms;
    packet->off_ms = off_ms;
    packet->count_remaining = count_remaining;
    packet->led = led;
    packet->action = action;
    packet->result = result;
    packet->target_system = target_system;
    packet->target_component = target_component;

    _mav_finalize_message_chan_send(chan, MAVLINK_MSG_ID_LED_STATUS, (const char *)packet, MAVLINK_MSG_ID_LED_STATUS_MIN_LEN, MAVLINK_MSG_ID_LED_STATUS_LEN, MAVLINK_MSG_ID_LED_STATUS_CRC);
#endif
}
#endif

#endif

// MESSAGE LED_STATUS UNPACKING


/**
 * @brief Get field ground_session from led_status message
 *
 * @return  ground_session from the request.
 */
static inline uint32_t mavlink_msg_led_status_get_ground_session(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint32_t(msg,  0);
}

/**
 * @brief Get field request_id from led_status message
 *
 * @return  request_id from the request.
 */
static inline uint32_t mavlink_msg_led_status_get_request_id(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint32_t(msg,  4);
}

/**
 * @brief Get field boot_id from led_status message
 *
 * @return  Boot identity of the reporting node.
 */
static inline uint32_t mavlink_msg_led_status_get_boot_id(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint32_t(msg,  8);
}

/**
 * @brief Get field on_ms from led_status message
 *
 * @return [ms] Active blink on time; zero when not blinking.
 */
static inline uint16_t mavlink_msg_led_status_get_on_ms(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint16_t(msg,  12);
}

/**
 * @brief Get field off_ms from led_status message
 *
 * @return [ms] Active blink off time; zero when not blinking.
 */
static inline uint16_t mavlink_msg_led_status_get_off_ms(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint16_t(msg,  14);
}

/**
 * @brief Get field count_remaining from led_status message
 *
 * @return  Blink pulses still to run; zero for continuous or not blinking.
 */
static inline uint16_t mavlink_msg_led_status_get_count_remaining(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint16_t(msg,  16);
}

/**
 * @brief Get field led from led_status message
 *
 * @return  LED index from the request.
 */
static inline uint8_t mavlink_msg_led_status_get_led(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint8_t(msg,  18);
}

/**
 * @brief Get field action from led_status message
 *
 * @return  LED operation now in effect.
 */
static inline uint8_t mavlink_msg_led_status_get_action(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint8_t(msg,  19);
}

/**
 * @brief Get field result from led_status message
 *
 * @return  Outcome of the request.
 */
static inline uint8_t mavlink_msg_led_status_get_result(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint8_t(msg,  20);
}

/**
 * @brief Get field target_system from led_status message
 *
 * @return  System ID of the originating ground client.
 */
static inline uint8_t mavlink_msg_led_status_get_target_system(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint8_t(msg,  21);
}

/**
 * @brief Get field target_component from led_status message
 *
 * @return  Component ID of the originating ground client.
 */
static inline uint8_t mavlink_msg_led_status_get_target_component(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint8_t(msg,  22);
}

/**
 * @brief Decode a led_status message into a struct
 *
 * @param msg The message to decode
 * @param led_status C-struct to decode the message contents into
 */
static inline void mavlink_msg_led_status_decode(const mavlink_message_t* msg, mavlink_led_status_t* led_status)
{
#if MAVLINK_NEED_BYTE_SWAP || !MAVLINK_ALIGNED_FIELDS
    led_status->ground_session = mavlink_msg_led_status_get_ground_session(msg);
    led_status->request_id = mavlink_msg_led_status_get_request_id(msg);
    led_status->boot_id = mavlink_msg_led_status_get_boot_id(msg);
    led_status->on_ms = mavlink_msg_led_status_get_on_ms(msg);
    led_status->off_ms = mavlink_msg_led_status_get_off_ms(msg);
    led_status->count_remaining = mavlink_msg_led_status_get_count_remaining(msg);
    led_status->led = mavlink_msg_led_status_get_led(msg);
    led_status->action = mavlink_msg_led_status_get_action(msg);
    led_status->result = mavlink_msg_led_status_get_result(msg);
    led_status->target_system = mavlink_msg_led_status_get_target_system(msg);
    led_status->target_component = mavlink_msg_led_status_get_target_component(msg);
#else
        uint8_t len = msg->len < MAVLINK_MSG_ID_LED_STATUS_LEN? msg->len : MAVLINK_MSG_ID_LED_STATUS_LEN;
        memset(led_status, 0, MAVLINK_MSG_ID_LED_STATUS_LEN);
    memcpy(led_status, _MAV_PAYLOAD(msg), len);
#endif
}
