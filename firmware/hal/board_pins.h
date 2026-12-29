/*
 * =============================================================================
 * AUTO-GENERATED FILE — DO NOT EDIT MANUALLY!
 * Source of Truth : hardware/wiring.yaml
 * Source SHA-256  : b2d1cd7e9a99a9004e64588728ab63016b09f20ab6fd91b0f4c52921325082dc
 * Revision        : 2026-12-29
 * Regenerate via  : python scripts/generate_all.py
 * =============================================================================
 */

#pragma once

#include <stdint.h>

/* ---- Board Identification ---- */
#define PEARL_TANK_BOARD_NAME       "ESP32-S3-DevKitC-1-N16R8"
#define PEARL_TANK_WIRING_REV       "2026-12-29"

/* ---- Locked GPIO Assignments (from hardware/wiring.yaml) ---- */
#define PIN_I2C_SDA                 8    /* Strict SDA <-> SDA */
#define PIN_I2C_SCL                 9    /* Strict SCL <-> SCL */

#define PIN_ONEWIRE_DS18B20         13    /* Built-in 4.7k pull-up @ 3.3V */

#define PIN_UART1_RX_ULTRASONIC     5   /* Crossed: A02YYUW TX -> GPIO5 */
#define PIN_UART1_TX_ULTRASONIC     6   /* Crossed: GPIO6 -> A02YYUW RX */
#define UART1_ULTRASONIC_BAUD       9600

#define PIN_UART2_TX_RS485          14   /* Auto-direction RS485 TXD */
#define PIN_UART2_RX_RS485          15   /* Auto-direction RS485 RXD */
#define RS485_ORP_BAUD              9600
#define RS485_ORP_SLAVE_ID          1

#define PIN_RELAY_TOPUP_IN1         21  /* Ch1: NO fail-safe (power off = stop) */
#define PIN_RELAY_CIRC_IN2          38  /* Ch2: NC fail-safe (power off = keep running) — WARN: ESP32-S3 v1.1 GPIO38 connects to onboard WS2812 RGB LED; NEVER call neopixelWrite/rgbLedWrite/FastLED! */

/* ---- I2C Devices (3.3V powered, anti-backfeed) ---- */
#define I2C_ADDR_ADS1115            0x48
#define ADS1115_PGA_FULL_SCALE_V    4.096f
#define ADS1115_CH_PH               0
#define ADS1115_CH_TDS              1

#define I2C_ADDR_DS3231             0x68  /* Optional RTC (校網 NTP 亦可用) */

/* ---- pH 2:1 Voltage Divider Calibration ---- */
#define PH_DIVIDER_R_TOP_OHM        10000.0f
#define PH_DIVIDER_R_BOTTOM_OHM     10000.0f
#define PH_VOLTAGE_DIVIDER_GAIN     2.000f   /* Multiply ADS1115 AIN0 reading by 2.0 */

/* ---- Relay Fail-Safe Documentation Constants ---- */
#define RELAY_TOPUP_CONTACT_NO      1   /* Must be wired to NO1 */
#define RELAY_CIRC_CONTACT_NC       1   /* Must be wired to NC2 */

/* ---- Compile-Time Safety Guards: Forbid PSRAM Pins GPIO35/36/37 ---- */
#define _PEARL_IS_FORBIDDEN_GPIO(g) (((g) == 35) || ((g) == 36) || ((g) == 37))

#if _PEARL_IS_FORBIDDEN_GPIO(PIN_I2C_SDA) || _PEARL_IS_FORBIDDEN_GPIO(PIN_I2C_SCL) || \
    _PEARL_IS_FORBIDDEN_GPIO(PIN_ONEWIRE_DS18B20) || \
    _PEARL_IS_FORBIDDEN_GPIO(PIN_UART1_RX_ULTRASONIC) || _PEARL_IS_FORBIDDEN_GPIO(PIN_UART1_TX_ULTRASONIC) || \
    _PEARL_IS_FORBIDDEN_GPIO(PIN_UART2_TX_RS485) || _PEARL_IS_FORBIDDEN_GPIO(PIN_UART2_RX_RS485) || \
    _PEARL_IS_FORBIDDEN_GPIO(PIN_RELAY_TOPUP_IN1) || _PEARL_IS_FORBIDDEN_GPIO(PIN_RELAY_CIRC_IN2)
#error "PSRAM forbidden GPIO (35, 36, or 37) detected in board_pins.h!"
#endif

#if (PIN_RELAY_TOPUP_IN1 == PIN_RELAY_CIRC_IN2)
#error "Relay control pins conflict!"
#endif
