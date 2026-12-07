#pragma once
#include <stdbool.h>
#include "mavlink.h"

bool gps_decode_gga(const char *sentence, uint64_t boot_us, mavlink_gps_raw_int_t *fix);
