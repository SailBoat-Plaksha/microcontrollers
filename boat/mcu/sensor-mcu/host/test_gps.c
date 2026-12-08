#include "gps_protocol.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void) {
    const char *config = GPS_CONFIGURATION;
    const char *expected[] = {"$PMTK314,0,1,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0*28", "$PMTK220,1000*1F"};
    for (unsigned i = 0; i < 2; i++) {
        const char *end = strstr(config, "\r\n");
        assert(end && (size_t)(end - config) == strlen(expected[i]));
        char line[128]; memcpy(line, config, (size_t)(end - config)); line[end - config] = 0;
        assert(!strcmp(line, expected[i]) && gps_nmea_valid(line));
        config = end + 2;
    }
    assert(!*config);
    gps_activity_t a = {0};
    assert(gps_activity_stale(&a, 0));
    gps_activity_observe(&a, "$PMTK220,1000*1E", 10);
    assert(gps_activity_stale(&a, 10));
    gps_activity_observe(&a, expected[1], UINT32_MAX - 1000u);
    assert(!gps_activity_stale(&a, 1998));
    assert(gps_activity_stale(&a, 1999));
    gps_activity_observe(&a, "$PMTK220,1000*1Fgarbage", 2000);
    assert(gps_activity_stale(&a, 2000));
    gps_activity_observe(&a, expected[0], 2001);
    assert(!gps_activity_stale(&a, 2001));
    puts("GPS configuration and staleness tests: PASS");
}
