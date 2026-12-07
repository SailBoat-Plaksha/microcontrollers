cmake_minimum_required(VERSION 3.14)
if(NOT DEFINED PICO_SDK_PATH AND DEFINED ENV{PICO_SDK_PATH})
  set(PICO_SDK_PATH $ENV{PICO_SDK_PATH})
endif()
if(NOT PICO_SDK_PATH)
  message(FATAL_ERROR "Set PICO_SDK_PATH to build Pico firmware")
endif()
include(${PICO_SDK_PATH}/external/pico_sdk_import.cmake)
project(sensor_mcu C CXX ASM)
set(CMAKE_C_STANDARD 11)
set(SENSOR_I2C i2c0 CACHE STRING "Sensor Pico peripheral I2C instance")
set_property(CACHE SENSOR_I2C PROPERTY STRINGS i2c0 i2c1)
set(SENSOR_I2C_SDA_PIN 0 CACHE STRING "Sensor Pico SDA GPIO")
set(SENSOR_I2C_SCL_PIN 1 CACHE STRING "Sensor Pico SCL GPIO")
set(SENSOR_GPS_UART_TX_PIN 4 CACHE STRING "Sensor GPS UART1 TX GPIO")
set(SENSOR_GPS_UART_RX_PIN 5 CACHE STRING "Sensor GPS UART1 RX GPIO")
set(SENSOR_I2C_ADDRESS 0x0A CACHE STRING "Sensor Pico 7-bit address; match Pi config")
if(NOT SENSOR_I2C MATCHES "^i2c[01]$")
  message(FATAL_ERROR "SENSOR_I2C must be i2c0 or i2c1")
endif()
foreach(pin SENSOR_I2C_SDA_PIN SENSOR_I2C_SCL_PIN)
  if(NOT "${${pin}}" MATCHES "^[0-9]+$" OR ${pin} GREATER 29)
    message(FATAL_ERROR "${pin} must be a GPIO number from 0 to 29")
  endif()
endforeach()
math(EXPR sensor_sda_function "${SENSOR_I2C_SDA_PIN} % 4")
math(EXPR sensor_expected_scl "${SENSOR_I2C_SDA_PIN} + 1")
math(EXPR sensor_address_number "${SENSOR_I2C_ADDRESS}")
if(NOT SENSOR_I2C_SCL_PIN EQUAL sensor_expected_scl OR
   (SENSOR_I2C STREQUAL "i2c0" AND NOT sensor_sda_function EQUAL 0) OR
   (SENSOR_I2C STREQUAL "i2c1" AND NOT sensor_sda_function EQUAL 2))
  message(FATAL_ERROR "SDA/SCL pins must form a pair for the selected I2C instance")
endif()
if(sensor_address_number LESS 3 OR sensor_address_number GREATER 119 OR
   sensor_address_number EQUAL 8 OR sensor_address_number EQUAL 9 OR
   sensor_address_number EQUAL 28 OR sensor_address_number EQUAL 30 OR
   sensor_address_number EQUAL 106 OR sensor_address_number EQUAL 107)
  message(FATAL_ERROR "Sensor address is reserved or conflicts with a boat device")
endif()
if(NOT ((SENSOR_GPS_UART_TX_PIN STREQUAL "4" AND SENSOR_GPS_UART_RX_PIN STREQUAL "5") OR
        (SENSOR_GPS_UART_TX_PIN STREQUAL "8" AND SENSOR_GPS_UART_RX_PIN STREQUAL "9") OR
        (SENSOR_GPS_UART_TX_PIN STREQUAL "20" AND SENSOR_GPS_UART_RX_PIN STREQUAL "21")))
  message(FATAL_ERROR "GPS UART1 needs GP4/5, GP8/9, or GP20/21")
endif()
set(sensor_sd_pins 12 13 14 15)
foreach(pin SENSOR_I2C_SDA_PIN SENSOR_I2C_SCL_PIN)
  if(${pin} EQUAL SENSOR_GPS_UART_TX_PIN OR ${pin} EQUAL SENSOR_GPS_UART_RX_PIN OR
     "${${pin}}" IN_LIST sensor_sd_pins)
    message(FATAL_ERROR "${pin} overlaps the GPS UART or microSD SPI")
  endif()
endforeach()

pico_sdk_init()
include(FetchContent)
FetchContent_Declare(sd_driver
  GIT_REPOSITORY https://github.com/carlk3/no-OS-FatFS-SD-SDIO-SPI-RPi-Pico
  GIT_TAG d5e453404cdbfaa55ab30d285b6ab0b730e84a05)
FetchContent_Declare(minmea
  GIT_REPOSITORY https://github.com/kosma/minmea
  GIT_TAG c43c9e7c5ed788122a9d8a5445679e1594f8a030)
FetchContent_GetProperties(minmea)
if(NOT minmea_POPULATED)
  FetchContent_Populate(minmea)
endif()
FetchContent_MakeAvailable(sd_driver)
add_subdirectory(${sd_driver_SOURCE_DIR}/src sd_driver_lib)
set(gps_dir ${CMAKE_CURRENT_LIST_DIR}/../../../Sensor-Chip)
add_executable(sensor_mcu main.c sensor_node.c mailbox_transport.c sd_logger.c
  gps_fix.c ${gps_dir}/gps.c ${minmea_SOURCE_DIR}/minmea.c)
# Bare-metal newlib uses UTC. Only GGA parsing is used by this firmware.
set_source_files_properties(${minmea_SOURCE_DIR}/minmea.c PROPERTIES COMPILE_DEFINITIONS "timegm=mktime")
target_include_directories(sensor_mcu PRIVATE ${gps_dir}/include ${minmea_SOURCE_DIR})
target_link_libraries(sensor_mcu PRIVATE hardware_uart pico_multicore
  no-OS-FatFS-SD-SDIO-SPI-RPi-Pico)
target_compile_definitions(sensor_mcu PRIVATE PICO_STACK_SIZE=4096 SENSOR_I2C=${SENSOR_I2C}
  SENSOR_I2C_SDA_PIN=${SENSOR_I2C_SDA_PIN} SENSOR_I2C_SCL_PIN=${SENSOR_I2C_SCL_PIN}
  SENSOR_I2C_ADDRESS=${SENSOR_I2C_ADDRESS}
  GPS_UART_TX_PIN=${SENSOR_GPS_UART_TX_PIN} GPS_UART_RX_PIN=${SENSOR_GPS_UART_RX_PIN})
target_include_directories(sensor_mcu PRIVATE include ../../../protocol ../../../protocol/gen/C ../../../protocol/gen/C/arsem_standalone)
target_link_libraries(sensor_mcu PRIVATE pico_stdlib hardware_i2c hardware_gpio pico_i2c_slave)
pico_enable_stdio_usb(sensor_mcu 0)
pico_enable_stdio_uart(sensor_mcu 0)
pico_add_extra_outputs(sensor_mcu)
