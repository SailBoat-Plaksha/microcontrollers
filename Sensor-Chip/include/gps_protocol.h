#ifndef GPS_PROTOCOL_H
#define GPS_PROTOCOL_H
#include <stdbool.h>
#include <stdint.h>
#define GPS_CONFIGURATION "$PMTK314,0,1,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0*28\r\n$PMTK220,1000*1F\r\n"
#define GPS_STALE_MS 3000u
typedef struct { uint32_t last_valid_ms; bool seen; } gps_activity_t;
bool gps_nmea_valid(const char *sentence);
void gps_activity_observe(gps_activity_t *activity, const char *sentence, uint32_t now);
bool gps_activity_stale(const gps_activity_t *activity, uint32_t now);
#endif
