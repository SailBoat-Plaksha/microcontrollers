#pragma once
// MESSAGE LED_REQUEST PACKING

#define MAVLINK_MSG_ID_LED_REQUEST 200013


typedef struct __mavlink_led_request_t {
 uint32_t ground_session; /*<  Random per-connection ground session identifier; nonzero.*/
 uint32_t request_id; /*<  Ground request identifier, nonzero, echoed in LED_STATUS.*/
 uint16_t on_ms; /*< [ms] Blink on time, 1..10000. Zero uses 250 ms. Ignored for ON/OFF.*/
 uint16_t off_ms; /*< [ms] Blink off time, 1..10000. Zero uses 250 ms. Ignored for ON/OFF.*/
 uint16_t count; /*<  Number of blink pulses; zero blinks until the next request. Ignored for ON/OFF.*/
 uint8_t target_system; /*<  System ID of the target node.*/
 uint8_t target_component; /*<  Component ID of the target node.*/
 uint8_t led; /*<  LED index on the node. Zero is the board status LED.*/
 uint8_t action; /*<  Requested operation.*/
} mavlink_led_request_t;

#define MAVLINK_MSG_ID_LED_REQUEST_LEN 18
#define MAVLINK_MSG_ID_LED_REQUEST_MIN_LEN 18
#define MAVLINK_MSG_ID_200013_LEN 18
#define MAVLINK_MSG_ID_200013_MIN_LEN 18

#define MAVLINK_MSG_ID_LED_REQUEST_CRC 197
#define MAVLINK_MSG_ID_200013_CRC 197



#if MAVLINK_COMMAND_24BIT
#define MAVLINK_MESSAGE_INFO_LED_REQUEST { \
    200013, \
    "LED_REQUEST", \
    9, \
    {  { "ground_session", NULL, MAVLINK_TYPE_UINT32_T, 0, 0, offsetof(mavlink_led_request_t, ground_session) }, \
         { "request_id", NULL, MAVLINK_TYPE_UINT32_T, 0, 4, offsetof(mavlink_led_request_t, request_id) }, \
         { "on_ms", NULL, MAVLINK_TYPE_UINT16_T, 0, 8, offsetof(mavlink_led_request_t, on_ms) }, \
         { "off_ms", NULL, MAVLINK_TYPE_UINT16_T, 0, 10, offsetof(mavlink_led_request_t, off_ms) }, \
         { "count", NULL, MAVLINK_TYPE_UINT16_T, 0, 12, offsetof(mavlink_led_request_t, count) }, \
         { "target_system", NULL, MAVLINK_TYPE_UINT8_T, 0, 14, offsetof(mavlink_led_request_t, target_system) }, \
         { "target_component", NULL, MAVLINK_TYPE_UINT8_T, 0, 15, offsetof(mavlink_led_request_t, target_component) }, \
         { "led", NULL, MAVLINK_TYPE_UINT8_T, 0, 16, offsetof(mavlink_led_request_t, led) }, \
         { "action", NULL, MAVLINK_TYPE_UINT8_T, 0, 17, offsetof(mavlink_led_request_t, action) }, \
         } \
}
#else
#define MAVLINK_MESSAGE_INFO_LED_REQUEST { \
    "LED_REQUEST", \
    9, \
    {  { "ground_session", NULL, MAVLINK_TYPE_UINT32_T, 0, 0, offsetof(mavlink_led_request_t, ground_session) }, \
         { "request_id", NULL, MAVLINK_TYPE_UINT32_T, 0, 4, offsetof(mavlink_led_request_t, request_id) }, \
         { "on_ms", NULL, MAVLINK_TYPE_UINT16_T, 0, 8, offsetof(mavlink_led_request_t, on_ms) }, \
         { "off_ms", NULL, MAVLINK_TYPE_UINT16_T, 0, 10, offsetof(mavlink_led_request_t, off_ms) }, \
         { "count", NULL, MAVLINK_TYPE_UINT16_T, 0, 12, offsetof(mavlink_led_request_t, count) }, \
         { "target_system", NULL, MAVLINK_TYPE_UINT8_T, 0, 14, offsetof(mavlink_led_request_t, target_system) }, \
         { "target_component", NULL, MAVLINK_TYPE_UINT8_T, 0, 15, offsetof(mavlink_led_request_t, target_component) }, \
         { "led", NULL, MAVLINK_TYPE_UINT8_T, 0, 16, offsetof(mavlink_led_request_t, led) }, \
         { "action", NULL, MAVLINK_TYPE_UINT8_T, 0, 17, offsetof(mavlink_led_request_t, action) }, \
         } \
}
#endif

/**
 * @brief Pack a led_request message
 * @param system_id ID of this system
 * @param component_id ID of this component (e.g. 200 for IMU)
 * @param msg The MAVLink message to compress the data into
 *
 * @param ground_session  Random per-connection ground session identifier; nonzero.
 * @param request_id  Ground request identifier, nonzero, echoed in LED_STATUS.
 * @param on_ms [ms] Blink on time, 1..10000. Zero uses 250 ms. Ignored for ON/OFF.
 * @param off_ms [ms] Blink off time, 1..10000. Zero uses 250 ms. Ignored for ON/OFF.
 * @param count  Number of blink pulses; zero blinks until the next request. Ignored for ON/OFF.
 * @param target_system  System ID of the target node.
 * @param target_component  Component ID of the target node.
 * @param led  LED index on the node. Zero is the board status LED.
 * @param action  Requested operation.
 * @return length of the message in bytes (excluding serial stream start sign)
 */
static inline uint16_t mavlink_msg_led_request_pack(uint8_t system_id, uint8_t component_id, mavlink_message_t* msg,
                               uint32_t ground_session, uint32_t request_id, uint16_t on_ms, uint16_t off_ms, uint16_t count, uint8_t target_system, uint8_t target_component, uint8_t led, uint8_t action)
{
#if MAVLINK_NEED_BYTE_SWAP || !MAVLINK_ALIGNED_FIELDS
    char buf[MAVLINK_MSG_ID_LED_REQUEST_LEN];
    _mav_put_uint32_t(buf, 0, ground_session);
    _mav_put_uint32_t(buf, 4, request_id);
    _mav_put_uint16_t(buf, 8, on_ms);
    _mav_put_uint16_t(buf, 10, off_ms);
    _mav_put_uint16_t(buf, 12, count);
    _mav_put_uint8_t(buf, 14, target_system);
    _mav_put_uint8_t(buf, 15, target_component);
    _mav_put_uint8_t(buf, 16, led);
    _mav_put_uint8_t(buf, 17, action);

        memcpy(_MAV_PAYLOAD_NON_CONST(msg), buf, MAVLINK_MSG_ID_LED_REQUEST_LEN);
#else
    mavlink_led_request_t packet;
    packet.ground_session = ground_session;
    packet.request_id = request_id;
    packet.on_ms = on_ms;
    packet.off_ms = off_ms;
    packet.count = count;
    packet.target_system = target_system;
    packet.target_component = target_component;
    packet.led = led;
    packet.action = action;

        memcpy(_MAV_PAYLOAD_NON_CONST(msg), &packet, MAVLINK_MSG_ID_LED_REQUEST_LEN);
#endif

    msg->msgid = MAVLINK_MSG_ID_LED_REQUEST;
    return mavlink_finalize_message(msg, system_id, component_id, MAVLINK_MSG_ID_LED_REQUEST_MIN_LEN, MAVLINK_MSG_ID_LED_REQUEST_LEN, MAVLINK_MSG_ID_LED_REQUEST_CRC);
}

/**
 * @brief Pack a led_request message
 * @param system_id ID of this system
 * @param component_id ID of this component (e.g. 200 for IMU)
 * @param status MAVLink status structure
 * @param msg The MAVLink message to compress the data into
 *
 * @param ground_session  Random per-connection ground session identifier; nonzero.
 * @param request_id  Ground request identifier, nonzero, echoed in LED_STATUS.
 * @param on_ms [ms] Blink on time, 1..10000. Zero uses 250 ms. Ignored for ON/OFF.
 * @param off_ms [ms] Blink off time, 1..10000. Zero uses 250 ms. Ignored for ON/OFF.
 * @param count  Number of blink pulses; zero blinks until the next request. Ignored for ON/OFF.
 * @param target_system  System ID of the target node.
 * @param target_component  Component ID of the target node.
 * @param led  LED index on the node. Zero is the board status LED.
 * @param action  Requested operation.
 * @return length of the message in bytes (excluding serial stream start sign)
 */
static inline uint16_t mavlink_msg_led_request_pack_status(uint8_t system_id, uint8_t component_id, mavlink_status_t *_status, mavlink_message_t* msg,
                               uint32_t ground_session, uint32_t request_id, uint16_t on_ms, uint16_t off_ms, uint16_t count, uint8_t target_system, uint8_t target_component, uint8_t led, uint8_t action)
{
#if MAVLINK_NEED_BYTE_SWAP || !MAVLINK_ALIGNED_FIELDS
    char buf[MAVLINK_MSG_ID_LED_REQUEST_LEN];
    _mav_put_uint32_t(buf, 0, ground_session);
    _mav_put_uint32_t(buf, 4, request_id);
    _mav_put_uint16_t(buf, 8, on_ms);
    _mav_put_uint16_t(buf, 10, off_ms);
    _mav_put_uint16_t(buf, 12, count);
    _mav_put_uint8_t(buf, 14, target_system);
    _mav_put_uint8_t(buf, 15, target_component);
    _mav_put_uint8_t(buf, 16, led);
    _mav_put_uint8_t(buf, 17, action);

        memcpy(_MAV_PAYLOAD_NON_CONST(msg), buf, MAVLINK_MSG_ID_LED_REQUEST_LEN);
#else
    mavlink_led_request_t packet;
    packet.ground_session = ground_session;
    packet.request_id = request_id;
    packet.on_ms = on_ms;
    packet.off_ms = off_ms;
    packet.count = count;
    packet.target_system = target_system;
    packet.target_component = target_component;
    packet.led = led;
    packet.action = action;

        memcpy(_MAV_PAYLOAD_NON_CONST(msg), &packet, MAVLINK_MSG_ID_LED_REQUEST_LEN);
#endif

    msg->msgid = MAVLINK_MSG_ID_LED_REQUEST;
#if MAVLINK_CRC_EXTRA
    return mavlink_finalize_message_buffer(msg, system_id, component_id, _status, MAVLINK_MSG_ID_LED_REQUEST_MIN_LEN, MAVLINK_MSG_ID_LED_REQUEST_LEN, MAVLINK_MSG_ID_LED_REQUEST_CRC);
#else
    return mavlink_finalize_message_buffer(msg, system_id, component_id, _status, MAVLINK_MSG_ID_LED_REQUEST_MIN_LEN, MAVLINK_MSG_ID_LED_REQUEST_LEN);
#endif
}

/**
 * @brief Pack a led_request message on a channel
 * @param system_id ID of this system
 * @param component_id ID of this component (e.g. 200 for IMU)
 * @param chan The MAVLink channel this message will be sent over
 * @param msg The MAVLink message to compress the data into
 * @param ground_session  Random per-connection ground session identifier; nonzero.
 * @param request_id  Ground request identifier, nonzero, echoed in LED_STATUS.
 * @param on_ms [ms] Blink on time, 1..10000. Zero uses 250 ms. Ignored for ON/OFF.
 * @param off_ms [ms] Blink off time, 1..10000. Zero uses 250 ms. Ignored for ON/OFF.
 * @param count  Number of blink pulses; zero blinks until the next request. Ignored for ON/OFF.
 * @param target_system  System ID of the target node.
 * @param target_component  Component ID of the target node.
 * @param led  LED index on the node. Zero is the board status LED.
 * @param action  Requested operation.
 * @return length of the message in bytes (excluding serial stream start sign)
 */
static inline uint16_t mavlink_msg_led_request_pack_chan(uint8_t system_id, uint8_t component_id, uint8_t chan,
                               mavlink_message_t* msg,
                                   uint32_t ground_session,uint32_t request_id,uint16_t on_ms,uint16_t off_ms,uint16_t count,uint8_t target_system,uint8_t target_component,uint8_t led,uint8_t action)
{
#if MAVLINK_NEED_BYTE_SWAP || !MAVLINK_ALIGNED_FIELDS
    char buf[MAVLINK_MSG_ID_LED_REQUEST_LEN];
    _mav_put_uint32_t(buf, 0, ground_session);
    _mav_put_uint32_t(buf, 4, request_id);
    _mav_put_uint16_t(buf, 8, on_ms);
    _mav_put_uint16_t(buf, 10, off_ms);
    _mav_put_uint16_t(buf, 12, count);
    _mav_put_uint8_t(buf, 14, target_system);
    _mav_put_uint8_t(buf, 15, target_component);
    _mav_put_uint8_t(buf, 16, led);
    _mav_put_uint8_t(buf, 17, action);

        memcpy(_MAV_PAYLOAD_NON_CONST(msg), buf, MAVLINK_MSG_ID_LED_REQUEST_LEN);
#else
    mavlink_led_request_t packet;
    packet.ground_session = ground_session;
    packet.request_id = request_id;
    packet.on_ms = on_ms;
    packet.off_ms = off_ms;
    packet.count = count;
    packet.target_system = target_system;
    packet.target_component = target_component;
    packet.led = led;
    packet.action = action;

        memcpy(_MAV_PAYLOAD_NON_CONST(msg), &packet, MAVLINK_MSG_ID_LED_REQUEST_LEN);
#endif

    msg->msgid = MAVLINK_MSG_ID_LED_REQUEST;
    return mavlink_finalize_message_chan(msg, system_id, component_id, chan, MAVLINK_MSG_ID_LED_REQUEST_MIN_LEN, MAVLINK_MSG_ID_LED_REQUEST_LEN, MAVLINK_MSG_ID_LED_REQUEST_CRC);
}

/**
 * @brief Encode a led_request struct
 *
 * @param system_id ID of this system
 * @param component_id ID of this component (e.g. 200 for IMU)
 * @param msg The MAVLink message to compress the data into
 * @param led_request C-struct to read the message contents from
 */
static inline uint16_t mavlink_msg_led_request_encode(uint8_t system_id, uint8_t component_id, mavlink_message_t* msg, const mavlink_led_request_t* led_request)
{
    return mavlink_msg_led_request_pack(system_id, component_id, msg, led_request->ground_session, led_request->request_id, led_request->on_ms, led_request->off_ms, led_request->count, led_request->target_system, led_request->target_component, led_request->led, led_request->action);
}

/**
 * @brief Encode a led_request struct on a channel
 *
 * @param system_id ID of this system
 * @param component_id ID of this component (e.g. 200 for IMU)
 * @param chan The MAVLink channel this message will be sent over
 * @param msg The MAVLink message to compress the data into
 * @param led_request C-struct to read the message contents from
 */
static inline uint16_t mavlink_msg_led_request_encode_chan(uint8_t system_id, uint8_t component_id, uint8_t chan, mavlink_message_t* msg, const mavlink_led_request_t* led_request)
{
    return mavlink_msg_led_request_pack_chan(system_id, component_id, chan, msg, led_request->ground_session, led_request->request_id, led_request->on_ms, led_request->off_ms, led_request->count, led_request->target_system, led_request->target_component, led_request->led, led_request->action);
}

/**
 * @brief Encode a led_request struct with provided status structure
 *
 * @param system_id ID of this system
 * @param component_id ID of this component (e.g. 200 for IMU)
 * @param status MAVLink status structure
 * @param msg The MAVLink message to compress the data into
 * @param led_request C-struct to read the message contents from
 */
static inline uint16_t mavlink_msg_led_request_encode_status(uint8_t system_id, uint8_t component_id, mavlink_status_t* _status, mavlink_message_t* msg, const mavlink_led_request_t* led_request)
{
    return mavlink_msg_led_request_pack_status(system_id, component_id, _status, msg,  led_request->ground_session, led_request->request_id, led_request->on_ms, led_request->off_ms, led_request->count, led_request->target_system, led_request->target_component, led_request->led, led_request->action);
}

/**
 * @brief Send a led_request message
 * @param chan MAVLink channel to send the message
 *
 * @param ground_session  Random per-connection ground session identifier; nonzero.
 * @param request_id  Ground request identifier, nonzero, echoed in LED_STATUS.
 * @param on_ms [ms] Blink on time, 1..10000. Zero uses 250 ms. Ignored for ON/OFF.
 * @param off_ms [ms] Blink off time, 1..10000. Zero uses 250 ms. Ignored for ON/OFF.
 * @param count  Number of blink pulses; zero blinks until the next request. Ignored for ON/OFF.
 * @param target_system  System ID of the target node.
 * @param target_component  Component ID of the target node.
 * @param led  LED index on the node. Zero is the board status LED.
 * @param action  Requested operation.
 */
#ifdef MAVLINK_USE_CONVENIENCE_FUNCTIONS

static inline void mavlink_msg_led_request_send(mavlink_channel_t chan, uint32_t ground_session, uint32_t request_id, uint16_t on_ms, uint16_t off_ms, uint16_t count, uint8_t target_system, uint8_t target_component, uint8_t led, uint8_t action)
{
#if MAVLINK_NEED_BYTE_SWAP || !MAVLINK_ALIGNED_FIELDS
    char buf[MAVLINK_MSG_ID_LED_REQUEST_LEN];
    _mav_put_uint32_t(buf, 0, ground_session);
    _mav_put_uint32_t(buf, 4, request_id);
    _mav_put_uint16_t(buf, 8, on_ms);
    _mav_put_uint16_t(buf, 10, off_ms);
    _mav_put_uint16_t(buf, 12, count);
    _mav_put_uint8_t(buf, 14, target_system);
    _mav_put_uint8_t(buf, 15, target_component);
    _mav_put_uint8_t(buf, 16, led);
    _mav_put_uint8_t(buf, 17, action);

    _mav_finalize_message_chan_send(chan, MAVLINK_MSG_ID_LED_REQUEST, buf, MAVLINK_MSG_ID_LED_REQUEST_MIN_LEN, MAVLINK_MSG_ID_LED_REQUEST_LEN, MAVLINK_MSG_ID_LED_REQUEST_CRC);
#else
    mavlink_led_request_t packet;
    packet.ground_session = ground_session;
    packet.request_id = request_id;
    packet.on_ms = on_ms;
    packet.off_ms = off_ms;
    packet.count = count;
    packet.target_system = target_system;
    packet.target_component = target_component;
    packet.led = led;
    packet.action = action;

    _mav_finalize_message_chan_send(chan, MAVLINK_MSG_ID_LED_REQUEST, (const char *)&packet, MAVLINK_MSG_ID_LED_REQUEST_MIN_LEN, MAVLINK_MSG_ID_LED_REQUEST_LEN, MAVLINK_MSG_ID_LED_REQUEST_CRC);
#endif
}

/**
 * @brief Send a led_request message
 * @param chan MAVLink channel to send the message
 * @param struct The MAVLink struct to serialize
 */
static inline void mavlink_msg_led_request_send_struct(mavlink_channel_t chan, const mavlink_led_request_t* led_request)
{
#if MAVLINK_NEED_BYTE_SWAP || !MAVLINK_ALIGNED_FIELDS
    mavlink_msg_led_request_send(chan, led_request->ground_session, led_request->request_id, led_request->on_ms, led_request->off_ms, led_request->count, led_request->target_system, led_request->target_component, led_request->led, led_request->action);
#else
    _mav_finalize_message_chan_send(chan, MAVLINK_MSG_ID_LED_REQUEST, (const char *)led_request, MAVLINK_MSG_ID_LED_REQUEST_MIN_LEN, MAVLINK_MSG_ID_LED_REQUEST_LEN, MAVLINK_MSG_ID_LED_REQUEST_CRC);
#endif
}

#if MAVLINK_MSG_ID_LED_REQUEST_LEN <= MAVLINK_MAX_PAYLOAD_LEN
/*
  This variant of _send() can be used to save stack space by reusing
  memory from the receive buffer.  The caller provides a
  mavlink_message_t which is the size of a full mavlink message. This
  is usually the receive buffer for the channel, and allows a reply to an
  incoming message with minimum stack space usage.
 */
static inline void mavlink_msg_led_request_send_buf(mavlink_message_t *msgbuf, mavlink_channel_t chan,  uint32_t ground_session, uint32_t request_id, uint16_t on_ms, uint16_t off_ms, uint16_t count, uint8_t target_system, uint8_t target_component, uint8_t led, uint8_t action)
{
#if MAVLINK_NEED_BYTE_SWAP || !MAVLINK_ALIGNED_FIELDS
    char *buf = (char *)msgbuf;
    _mav_put_uint32_t(buf, 0, ground_session);
    _mav_put_uint32_t(buf, 4, request_id);
    _mav_put_uint16_t(buf, 8, on_ms);
    _mav_put_uint16_t(buf, 10, off_ms);
    _mav_put_uint16_t(buf, 12, count);
    _mav_put_uint8_t(buf, 14, target_system);
    _mav_put_uint8_t(buf, 15, target_component);
    _mav_put_uint8_t(buf, 16, led);
    _mav_put_uint8_t(buf, 17, action);

    _mav_finalize_message_chan_send(chan, MAVLINK_MSG_ID_LED_REQUEST, buf, MAVLINK_MSG_ID_LED_REQUEST_MIN_LEN, MAVLINK_MSG_ID_LED_REQUEST_LEN, MAVLINK_MSG_ID_LED_REQUEST_CRC);
#else
    mavlink_led_request_t *packet = (mavlink_led_request_t *)msgbuf;
    packet->ground_session = ground_session;
    packet->request_id = request_id;
    packet->on_ms = on_ms;
    packet->off_ms = off_ms;
    packet->count = count;
    packet->target_system = target_system;
    packet->target_component = target_component;
    packet->led = led;
    packet->action = action;

    _mav_finalize_message_chan_send(chan, MAVLINK_MSG_ID_LED_REQUEST, (const char *)packet, MAVLINK_MSG_ID_LED_REQUEST_MIN_LEN, MAVLINK_MSG_ID_LED_REQUEST_LEN, MAVLINK_MSG_ID_LED_REQUEST_CRC);
#endif
}
#endif

#endif

// MESSAGE LED_REQUEST UNPACKING


/**
 * @brief Get field ground_session from led_request message
 *
 * @return  Random per-connection ground session identifier; nonzero.
 */
static inline uint32_t mavlink_msg_led_request_get_ground_session(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint32_t(msg,  0);
}

/**
 * @brief Get field request_id from led_request message
 *
 * @return  Ground request identifier, nonzero, echoed in LED_STATUS.
 */
static inline uint32_t mavlink_msg_led_request_get_request_id(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint32_t(msg,  4);
}

/**
 * @brief Get field on_ms from led_request message
 *
 * @return [ms] Blink on time, 1..10000. Zero uses 250 ms. Ignored for ON/OFF.
 */
static inline uint16_t mavlink_msg_led_request_get_on_ms(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint16_t(msg,  8);
}

/**
 * @brief Get field off_ms from led_request message
 *
 * @return [ms] Blink off time, 1..10000. Zero uses 250 ms. Ignored for ON/OFF.
 */
static inline uint16_t mavlink_msg_led_request_get_off_ms(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint16_t(msg,  10);
}

/**
 * @brief Get field count from led_request message
 *
 * @return  Number of blink pulses; zero blinks until the next request. Ignored for ON/OFF.
 */
static inline uint16_t mavlink_msg_led_request_get_count(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint16_t(msg,  12);
}

/**
 * @brief Get field target_system from led_request message
 *
 * @return  System ID of the target node.
 */
static inline uint8_t mavlink_msg_led_request_get_target_system(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint8_t(msg,  14);
}

/**
 * @brief Get field target_component from led_request message
 *
 * @return  Component ID of the target node.
 */
static inline uint8_t mavlink_msg_led_request_get_target_component(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint8_t(msg,  15);
}

/**
 * @brief Get field led from led_request message
 *
 * @return  LED index on the node. Zero is the board status LED.
 */
static inline uint8_t mavlink_msg_led_request_get_led(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint8_t(msg,  16);
}

/**
 * @brief Get field action from led_request message
 *
 * @return  Requested operation.
 */
static inline uint8_t mavlink_msg_led_request_get_action(const mavlink_message_t* msg)
{
    return _MAV_RETURN_uint8_t(msg,  17);
}

/**
 * @brief Decode a led_request message into a struct
 *
 * @param msg The message to decode
 * @param led_request C-struct to decode the message contents into
 */
static inline void mavlink_msg_led_request_decode(const mavlink_message_t* msg, mavlink_led_request_t* led_request)
{
#if MAVLINK_NEED_BYTE_SWAP || !MAVLINK_ALIGNED_FIELDS
    led_request->ground_session = mavlink_msg_led_request_get_ground_session(msg);
    led_request->request_id = mavlink_msg_led_request_get_request_id(msg);
    led_request->on_ms = mavlink_msg_led_request_get_on_ms(msg);
    led_request->off_ms = mavlink_msg_led_request_get_off_ms(msg);
    led_request->count = mavlink_msg_led_request_get_count(msg);
    led_request->target_system = mavlink_msg_led_request_get_target_system(msg);
    led_request->target_component = mavlink_msg_led_request_get_target_component(msg);
    led_request->led = mavlink_msg_led_request_get_led(msg);
    led_request->action = mavlink_msg_led_request_get_action(msg);
#else
        uint8_t len = msg->len < MAVLINK_MSG_ID_LED_REQUEST_LEN? msg->len : MAVLINK_MSG_ID_LED_REQUEST_LEN;
        memset(led_request, 0, MAVLINK_MSG_ID_LED_REQUEST_LEN);
    memcpy(led_request, _MAV_PAYLOAD(msg), len);
#endif
}
