#include "sd_logger.h"
#include "ff.h"
#include "hw_config.h"
#include "pico/multicore.h"
#include "pico/util/queue.h"
#include <stdatomic.h>

static spi_t card_spi = {.hw_inst = spi1, .sck_gpio = 14, .mosi_gpio = 15,
                         .miso_gpio = 12, .baud_rate = 4000000};
static sd_spi_if_t card_interface = {.spi = &card_spi, .ss_gpio = 13};
static sd_card_t card = {.type = SD_IF_SPI, .spi_if_p = &card_interface};
size_t sd_get_num(void) { return 1; }
sd_card_t *sd_get_by_num(size_t index) { return index == 0 ? &card : NULL; }

typedef struct { uint8_t bytes[64]; uint16_t length; } log_record_t;
static queue_t records;
static atomic_bool online;
static bool dropped;
static atomic_bool write_failed;
static FATFS volume;
static FIL file;
static uint32_t writer_stack[2048];

static void writer(void) {
    for (;;) {
        if (f_mount(&volume, "", 1) == FR_OK &&
            f_open(&file, "SENSOR.BIN", FA_OPEN_APPEND | FA_WRITE) == FR_OK) {
            atomic_store(&online, true);
            for (;;) {
                log_record_t record;
                UINT written;
                queue_remove_blocking(&records, &record);
                if (f_write(&file, record.bytes, record.length, &written) != FR_OK ||
                    written != record.length || f_sync(&file) != FR_OK) break;
            }
            atomic_store(&write_failed, true);
            atomic_store(&online, false);
            f_close(&file);
        }
        f_unmount("");
        sleep_ms(2000);
    }
}

void sd_logger_start(void) {
    queue_init(&records, sizeof(log_record_t), 32);
    multicore_launch_core1_with_stack(writer, writer_stack, sizeof writer_stack);
}

void sd_logger_record(const mavlink_message_t *message) {
    log_record_t record;
    if (mavlink_msg_get_send_buffer_length(message) > sizeof(record.bytes)) return;
    record.length = mavlink_msg_to_send_buffer(record.bytes, message);
    if (!queue_try_add(&records, &record)) dropped = true;
}

uint16_t sd_logger_faults(void) {
    return (atomic_load(&online) ? 0u : 1u) | ((dropped || atomic_load(&write_failed)) ? 2u : 0u);
}
