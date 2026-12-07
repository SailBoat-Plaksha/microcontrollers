#include "gps_fix.h"
#include "minmea.h"
#include <math.h>

bool gps_decode_gga(const char *sentence, uint64_t boot_us, mavlink_gps_raw_int_t *fix) {
    struct minmea_sentence_gga gga;
    if (minmea_sentence_id(sentence, true) != MINMEA_SENTENCE_GGA ||
        !minmea_parse_gga(&gga, sentence)) return false;

    *fix = (mavlink_gps_raw_int_t){
        .time_usec = boot_us, .fix_type = 1, .eph = UINT16_MAX,
        .epv = UINT16_MAX, .vel = UINT16_MAX, .cog = UINT16_MAX,
        .satellites_visible = gga.satellites_tracked >= 0 && gga.satellites_tracked < 255
            ? gga.satellites_tracked : 255
    };
    if (gga.fix_quality < 1 || gga.fix_quality > 5) return true;
    double lat = minmea_tocoord(&gga.latitude), lon = minmea_tocoord(&gga.longitude);
    if (!isfinite(lat) || !isfinite(lon) || fabs(lat) > 90 || fabs(lon) > 180) return true;
    fix->lat = lround(lat * 1e7);
    fix->lon = lround(lon * 1e7);
    // GGA alone does not distinguish a 2D from a 3D solution.
    fix->fix_type = 2;
    if (gga.altitude_units == 'M' && gga.altitude.scale)
        fix->alt = minmea_rescale(&gga.altitude, 1000);
    if (gga.hdop.scale) {
        float hdop = minmea_tofloat(&gga.hdop);
        if (hdop >= 0 && hdop < 655.35f) fix->eph = lroundf(hdop * 100);
    }
    return true;
}
