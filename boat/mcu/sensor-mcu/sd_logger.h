#pragma once
#include "mavlink.h"

void sd_logger_start(void);
void sd_logger_record(const mavlink_message_t *message);
uint16_t sd_logger_faults(void);
