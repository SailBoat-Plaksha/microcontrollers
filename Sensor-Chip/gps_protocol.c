#include "gps_protocol.h"
#include <stddef.h>

static int hex_value(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    return -1;
}
bool gps_nmea_valid(const char *s) {
    if (!s || *s++ != '$' || !*s || *s == '*') return false;
    uint8_t sum = 0;
    while (*s && *s != '*') {
        if ((unsigned char)*s < 0x20 || (unsigned char)*s > 0x7e) return false;
        sum ^= (uint8_t)*s++;
    }
    if (*s++ != '*' || !s[0] || !s[1]) return false;
    int hi = hex_value(s[0]), lo = hex_value(s[1]);
    return hi >= 0 && lo >= 0 && s[2] == '\0' && sum == (uint8_t)((hi << 4) | lo);
}
void gps_activity_observe(gps_activity_t *a, const char *s, uint32_t now) {
    if (gps_nmea_valid(s)) { a->last_valid_ms = now; a->seen = true; }
}
bool gps_activity_stale(const gps_activity_t *a, uint32_t now) {
    return !a->seen || (uint32_t)(now - a->last_valid_ms) >= GPS_STALE_MS;
}
