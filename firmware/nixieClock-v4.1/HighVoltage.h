// The 200 V supply: enable pin, voltage measurement and shutdown on faults.
#pragma once
#include <Arduino.h>

enum HvState : uint8_t { HV_OFF, HV_STARTING, HV_ON, HV_FAULT };
enum HvFault : uint8_t { HV_NO_FAULT, HV_TOO_LOW, HV_TOO_HIGH, HV_WONT_TURN_OFF, HV_RAIL_LOW };

void     hvBegin();
void     hvRequest(bool on);
void     hvService();                   // call often
void     hvRetry();                     // clears a low-voltage fault, of the 200 V or the 5 V
bool     hvClearTrip();                 // clears an over-voltage, also in EEPROM. False if there was none
uint8_t  hvReadings();                  // counts averaged readings, proves that the measurement is alive
HvState  hvState();
HvFault  hvFault();
uint16_t hvVolts();
uint16_t hvRail();                      // the 5 V rail in mV, 0 = not calibrated
bool     hvCalibrate(uint16_t volts);   // what a meter on the 200 V shows. False if that can't be right
