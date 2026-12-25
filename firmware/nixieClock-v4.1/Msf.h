// Decoder for the MSF 60 kHz time signal (NPL, Anthorn, UK).
//
// It doesn't need a perfect minute. Every second is measured and gets a weight:
// clean ones count fully, disturbed ones little or not at all. The last eight
// minutes are combined, and a time is reported only when it clearly fits better
// than any other. A clean signal needs about a minute, starting anywhere.
// Pulses may be about 25 ms too short to 60 ms too long.
#pragma once
#include <Arduino.h>

struct RadioTime
{
  uint32_t utc;         // seconds since 2000
  uint32_t startedAt;   // millis() when that second started
  bool     summer;      // UK summer time according to the signal
  bool     strong;      // at least twice the evidence normally needed
};

struct RadioSecond      // for the serial monitor
{
  uint16_t offMs;       // how long the carrier was off
  uint8_t  quality;     // 0-100 %
  uint8_t  second;      // 0-59, 255 = not known yet
  bool     a, b;        // the two bits
};

void    msfBegin();
void    msfService();                  // call at least twice a second
void    msfRestart();                  // forget what was received so far
bool    msfTake(RadioTime &r);         // true once for every second with a sure time
bool    msfSecond(RadioSecond &s);     // true once for every second received
bool    msfLocked();                   // the ticks of the signal have been found
uint8_t msfQuality();                  // average, 0-100 %
