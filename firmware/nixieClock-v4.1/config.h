// Pins and settings for the nixie clock v4.1 board.
#pragma once
#include <Arduino.h>

// ------------------------------- settings -------------------------------

const uint32_t SERIAL_BAUD = 115200;

// Display: each tube gets one slot in turn, 125 times a second. The slot is not
// exactly 2000 us, because then a harmonic of the scan would land on 60 kHz, right
// on the radio signal. With 2002 us the nearest ones are 60 Hz away from it.
const uint16_t SLOT_US = 2002;
const uint16_t DARK_US = 202;    // no tube on between two tubes. Raise it if digits ghost, or to dim the tubes

// High voltage, in volts. The measurement is relative to the 5 V rail. Once calibrated
// (command v) the firmware measures that rail too. Until then it assumes 5.00 V.
const uint16_t HV_READY_V     = 170;    // tubes are switched on above this
const uint16_t HV_LOW_V       = 150;    // running below this for HV_LOW_MS is a fault
const uint16_t HV_TRIP_V      = 235;    // shut down at once above this (C9 and C10 are rated 250 V)
const uint16_t HV_SAFE_V      = 30;     // "discharged" in serial messages
const uint16_t HV_START_MS    = 500;    // time allowed to reach HV_READY_V
const uint16_t HV_LOW_MS      = 200;
const uint16_t HV_RETRY_MS    = 10000;  // wait before trying again after a low-voltage fault
const uint8_t  HV_MAX_TRIES   = 3;
const uint32_t HV_STALE_US    = 100000; // off when the measurement has not delivered for this long
const uint16_t HV_REAL_V      = 215;    // checked 15 ms after a shutdown: below this only the 5 V rail had dropped.
                                        // Between 200 V and HV_TRIP_V, both less the 3 % that has drained by then
const uint16_t HV_RAIL_MIN_MV = 4000;   // the shutdown limit doesn't follow the rail below this

// An over-voltage is remembered in EEPROM, so a restart or a new plug doesn't switch a
// broken supply on again. Wait before saving it: when the clock is unplugged, the 5 V
// reference falls first and the 200 V looks too high for some milliseconds.
const uint16_t HV_SAVE_MS     = 500;
const uint16_t HV_SAVE_AT     = 16;     // EEPROM address. Not EEMEM: an upload would overwrite it
const uint8_t  HV_SAVE_MARK   = 0xA5;

// The rail is measured with the chip's own reference. It is stable, but differs from
// chip to chip, so it is calibrated with a meter on the 200 V and kept in EEPROM.
const uint16_t HV_REF_AT      = 18;     // EEPROM address, 2 bytes
const uint16_t HV_REF_MIN_MV  = 1000;   // limits from the data sheet. Outside them it is not calibrated
const uint16_t HV_REF_MAX_MV  = 1200;

// Radio
const uint16_t RTC_ERROR_MS   = 250;                  // correct the clock when it is this far out
const uint32_t RESYNC_S       = 24UL * 3600UL;        // ... and at least this often
const uint16_t TRUST_MS       = 30000;                // a bigger correction needs twice the evidence. Drift stays
                                                      // below this for weeks, misread bits are always a minute or more
const uint32_t QUIET_MAX_MS   = 15UL * 60UL * 1000UL; // longest time with the tubes off for better reception
const uint32_t QUIET_GAP_MS   = 5UL * 60UL * 1000UL;  // tubes on between tries while the time is not set
const uint32_t NO_SIGNAL_MS   = 90UL * 1000UL;        // stop earlier than that when there is nothing to hear
const uint16_t SETTLE_MS      = 3000;                 // the 200 V has drained and the receiver is ready

// Night silence: if the radio didn't set the clock for a day, everything that makes
// noise is switched off until it does. That takes about 65 s with a clear signal.
const uint8_t  NIGHT_HOUR     = 3;
const uint8_t  NIGHT_MINUTE   = 1;
const uint32_t NIGHT_AFTER_S  = 23UL * 3600UL;        // 23 h, so that last night's sync counts as a day ago
const uint32_t NIGHT_MAX_MS   = 10UL * 60UL * 1000UL; // longest time, for a noisy signal

// Cycle through all digits, because ones that are never lit go patchy. It runs just
// before every hour from midnight to EXERCISE_UNTIL. Make it longer if digits do go
// patchy, but it has to end before the hour does.
const uint8_t  EXERCISE_UNTIL  = 6;
const uint8_t  EXERCISE_MINUTE = 59;
const uint8_t  EXERCISE_SECOND = 45;
const uint16_t EXERCISE_MS     = 13000;

const uint16_t DATE_SHOW_MS   = 4000;   // short button press
const uint16_t LONG_PRESS_MS  = 2000;   // long press: listen to the radio with the tubes off

// --------------------------------- pins ---------------------------------
// From hardware/v4.1. Written with direct port access, because the display
// interrupt shares port D with the high-voltage enable.

// Port B, low nibble: K155ID1 inputs. PB0 = C, PB1 = B, PB2 = D, PB3 = A
const uint8_t BCD_MASK = 0x0F;

// Port D
const uint8_t PIN_ANODE_N1 = PD3;
const uint8_t PIN_ANODE_N2 = PD5;
const uint8_t PIN_ANODE_N3 = PD6;
const uint8_t PIN_ANODE_N4 = PD2;
const uint8_t ANODE_MASK   = _BV(PIN_ANODE_N1) | _BV(PIN_ANODE_N2) | _BV(PIN_ANODE_N3) | _BV(PIN_ANODE_N4);
const uint8_t PIN_HV_EN    = PD4;       // high = 200 V on
const uint8_t PIN_RED_LED  = PD7;

// Port C
const uint8_t PIN_BUTTON    = PC0;      // to ground
const uint8_t PIN_GREEN_LED = PC1;
const uint8_t PIN_RX_OFF    = PC2;      // receiver PDN, low = receiving
const uint8_t PIN_MSF       = PC3;      // receiver /OUT, high while the carrier is off

const uint8_t HV_ADC_CHANNEL  = 6;      // through 2 x 1M over 22k
const uint8_t REF_ADC_CHANNEL = 14;     // the chip's own 1.1 V reference
const uint8_t HV_DIVIDER      = 92;     // (2 M + 22 k) / 22 k
