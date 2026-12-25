// PCF8563 real-time clock, kept in UTC. Times are seconds since 2000-01-01.
#pragma once
#include <Arduino.h>

struct DateTime { uint8_t year, month, day, hour, minute, second; };  // year 0-99 = 2000-2099

uint32_t toSeconds(const DateTime &t);
DateTime fromSeconds(uint32_t s);
uint8_t  weekday(uint32_t s);           // 0 = Sunday
bool     isValid(const DateTime &t);
bool     ukSummerTime(uint32_t utc);    // last Sunday of March to last Sunday of October, 01:00 UTC

void rtcBegin();
bool rtcRead(uint32_t &utc, bool &trusted);   // trusted = the clock has not lost power
bool rtcLoad(uint32_t utc);                   // stops the clock and loads it
bool rtcStart();                              // starts it: the first second ends RTC_START_MS later
const uint16_t RTC_START_MS = 508;
