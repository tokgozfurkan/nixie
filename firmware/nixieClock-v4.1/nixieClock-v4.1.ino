/*
  Nixie clock v4.1: four multiplexed IN-12A tubes, set by the MSF radio signal.

  *** THIS BOARD MAKES 200 V, from the moment it has power. *** Link R51 only
  keeps it away from the tubes. See the first power-up steps in README.md.

  Board: MiniCore, ATmega328P, external 16 MHz, BOD 2.7 V, EEPROM retained.
  Only for hardware/v4.1. The pins differ from every earlier version.
*/
#include <avr/wdt.h>
#include "config.h"
#include "Display.h"
#include "HighVoltage.h"
#include "Msf.h"
#include "Rtc.h"

// ------------------------------ safe start ------------------------------

// Runs before anything else after a reset: high voltage off, tubes dark.
void safeStart() __attribute__((naked, used, section(".init3")));
void safeStart()
{
  PORTD = 0;
  DDRD  = ANODE_MASK | _BV(PIN_HV_EN) | _BV(PIN_RED_LED);
  PORTB = 0x3F;                       // decoder code 15, pull-ups on the two spare pins
  DDRB  = BCD_MASK;
  PORTC = _BV(PIN_BUTTON);            // receiver on, green LED off
  DDRC  = _BV(PIN_GREEN_LED) | _BV(PIN_RX_OFF);
  MCUSR = 0;
  wdt_disable();
}

// Start marks below are millis() values, where 0 means "not running"
static uint32_t startMark(uint32_t now) { return now ? now : UINT32_MAX; }

// ------------------------------- the time -------------------------------

static uint32_t utc = 0;              // seconds since 2000, counted from millis()
static uint32_t utcMillis = 0;        // when that second started
static bool     timeIsSet = false;
static uint32_t lastSync = 0;         // UTC of the last radio sync, 0 = none since restart
static bool     radioDisagrees = false, radioSummer = false;
static DateTime local;

static uint32_t toLocal(uint32_t t)
{
  bool summer = radioDisagrees ? radioSummer : ukSummerTime(t);
  return t + (summer ? 3600UL : 0);
}

static void setClock(uint32_t t, uint32_t startedAt)
{
  utc = t;
  utcMillis = startedAt;
  local = fromSeconds(toLocal(utc));
}

static void serviceClock()
{
  bool changed = false;
  while (millis() - utcMillis >= 1000) { utcMillis += 1000; utc++; changed = true; }
  if (changed) local = fromSeconds(toLocal(utc));
}

// ---------------------------- real-time clock ---------------------------

static bool     rtcOk = false;         // seen counting, with a time that can be trusted
static bool     rtcSeeking = true;     // looking for the change of its seconds
static bool     rtcSetPending = false;
static uint32_t rtcSetAt = 0;         // UTC of the last time it was set, for the drift report

// The chip only gives whole seconds, so its time is taken at the moment the
// seconds change. Checked after setting it, and then once a minute. In between,
// the crystal of the microcontroller is accurate enough.
static void serviceRtc()
{
  static uint32_t since = 0;          // start of the search, or of the wait for the next one
  static uint32_t lastPoll = 0, first = 0;
  static bool     haveFirst = false;
  uint32_t now = millis();

  if (rtcSetPending)
  {
    // After a start the first second lasts RTC_START_MS, so start it at
    // 1000 - RTC_START_MS into the current one.
    const uint16_t startAt = 1000 - RTC_START_MS;
    uint32_t part = now - utcMillis;
    if (part < startAt - 40 || part >= startAt - 10) return;
    rtcLoad(utc);
    while (millis() - utcMillis < startAt) {}
    rtcStart();
    rtcSetPending = false;
    rtcSetAt = utc;
    rtcSeeking = true;
    haveFirst = false;
    since = now;
    return;
  }

  if (!rtcSeeking)
  {
    if (now - since < 60000UL) return;
    if (!rtcOk && timeIsSet) { rtcSetPending = true; return; }    // it failed: try to set it going again
    rtcSeeking = true;
    haveFirst = false;
    since = now;
  }
  if (now - lastPoll < 10) return;
  lastPoll = now;

  uint32_t t;
  bool trusted;
  if (rtcRead(t, trusted) && trusted)
  {
    if (!haveFirst) { first = t; haveFirst = true; }
    else if (t != first)
    {
      rtcOk = true;
      timeIsSet = true;
      setClock(t, now);
      rtcSeeking = false;
      since = now;
      return;
    }
  }
  if (now - since > 1500)             // no answer, not counting, or it lost power
  {
    rtcOk = false;
    rtcSeeking = false;
    since = now;
  }
}

// --------------------------------- radio --------------------------------

static uint32_t rxRestartAt = 0;      // 0 = receiver running normally

// Switching the receiver off and on makes it adapt to the signal in a few seconds.
// It needs this after power-up too, otherwise that can take minutes.
static void restartReceiver()
{
  PORTC |= _BV(PIN_RX_OFF);
  rxRestartAt = startMark(millis());
}

static void print2(uint8_t v)
{
  if (v < 10) Serial.print('0');
  Serial.print(v);
}

static void printTime(uint32_t t)
{
  DateTime d = fromSeconds(t);
  Serial.print(F("20")); print2(d.year);
  Serial.print('-'); print2(d.month);
  Serial.print('-'); print2(d.day);
  Serial.print(' '); print2(d.hour);
  Serial.print(':'); print2(d.minute);
  Serial.print(':'); print2(d.second);
}

// Compares the clock with the radio about once a minute
static void serviceRadio()
{
  static uint32_t lastUsed = 0;
  uint32_t now = millis();
  if (rxRestartAt && now - rxRestartAt > 1000) { PORTC &= ~_BV(PIN_RX_OFF); rxRestartAt = 0; }

  RadioTime r;
  if (!msfTake(r) || (lastUsed && now - lastUsed < 60000UL)) return;

  // How far the clock is ahead of the radio, now
  int32_t seconds = (int32_t)(utc - r.utc), error = 0;
  bool farOut = seconds > 86400L || seconds < -86400L;
  if (!farOut) error = seconds * 1000L + (int32_t)(now - utcMillis) - (int32_t)(now - r.startedAt);
  if (timeIsSet && !r.strong && (farOut || labs(error) > TRUST_MS)) return;

  lastUsed = startMark(now);
  radioSummer = r.summer;
  radioDisagrees = radioSummer != ukSummerTime(r.utc);

  Serial.print(F("Radio: ")); printTime(r.utc + (r.summer ? 3600UL : 0));
  if (timeIsSet)
  {
    Serial.print(F(", clock was "));
    if (farOut) Serial.print(F("days")); else { Serial.print(error); Serial.print(F(" ms")); }
    Serial.print(F(" out"));
    if (rtcSetAt && !farOut) { Serial.print(F(", set ")); Serial.print((utc - rtcSetAt) / 60); Serial.print(F(" min ago")); }
  }
  Serial.println();

  if (!timeIsSet || !rtcOk || farOut || labs(error) > RTC_ERROR_MS || utc - rtcSetAt > RESYNC_S)
  {
    setClock(r.utc, r.startedAt);
    serviceClock();
    rtcSetPending = true;
  }
  timeIsSet = true;
  lastSync = r.utc;
}

// ----------------------------- quiet listening --------------------------

// The 200 V converter and the tube scan can drown the radio signal. When a
// sync is overdue, listen for a while with both switched off.
static bool     quiet = false;
static bool     silent = false;       // the night version: LEDs and clock chip are quiet too
static uint32_t quietChanged = 0;     // start or end of the last quiet time
static uint32_t quietSync = 0;
static bool     settled = false;

static void startQuiet(bool night = false)
{
  quiet = true;
  silent = night;
  quietChanged = millis();
  quietSync = lastSync;
  if (!msfLocked() && millis() > 60000UL) restartReceiver();
  settled = false;
  Serial.println(F("Listening to the radio with the tubes off"));
}

static void endQuiet()
{
  quiet = silent = false;
  quietChanged = millis();
}

static void serviceQuiet()
{
  uint32_t since = millis() - quietChanged;
  if (quiet)
  {
    if (!settled && since > SETTLE_MS)
    {
      settled = true;
      if (msfQuality() < 90) msfRestart();          // drop what the tubes disturbed
    }
    if (lastSync != quietSync || since > (silent ? NIGHT_MAX_MS : QUIET_MAX_MS)
        || (since > NO_SIGNAL_MS && !msfLocked())) endQuiet();
  }
  else if (!timeIsSet)
  {
    if (since > QUIET_GAP_MS) startQuiet();
  }
  else if (local.hour == NIGHT_HOUR && local.minute == NIGHT_MINUTE && since > QUIET_GAP_MS
           && (!lastSync || utc - lastSync > NIGHT_AFTER_S)) startQuiet(true);
}

// --------------------------------- tubes --------------------------------

static uint32_t sweepStart = 0;       // 0 = not running
static uint32_t exerciseStart = 0;
static uint32_t dateStart = 0;

static void serviceTubes()
{
  uint32_t now = millis();
  static bool wasOn = false;
  bool on = hvState() == HV_ON;
  if (on && !wasOn && !sweepStart) sweepStart = startMark(now);
  wasOn = on;

  if (sweepStart)                     // 0 to 9 on all tubes, each time they come on
  {
    uint8_t digit = (now - sweepStart) / 180;
    if (now - sweepStart < 1800) { displayShow(digit, digit, digit, digit); return; }
    sweepStart = 0;
  }
  if (!exerciseStart && timeIsSet && local.hour < EXERCISE_UNTIL
      && local.minute == EXERCISE_MINUTE && local.second == EXERCISE_SECOND) exerciseStart = startMark(now);
  if (exerciseStart)
  {
    uint32_t t = now - exerciseStart;
    if (t < EXERCISE_MS)
    {
      uint8_t step = (t / 70) % 10;
      displayShow(step, (step + 3) % 10, (step + 6) % 10, (step + 9) % 10);
      return;
    }
    exerciseStart = 0;
  }
  if (dateStart)
  {
    if (now - dateStart < DATE_SHOW_MS)
    {
      displayShow(local.day / 10, local.day % 10, local.month / 10, local.month % 10);
      return;
    }
    dateStart = 0;
  }
  if (!timeIsSet && now % 1000 >= 700) displayShow(BLANK, BLANK, BLANK, BLANK);   // blinking = not set
  else displayShow(local.hour / 10, local.hour % 10, local.minute / 10, local.minute % 10);
}

// ----------------------------- button and LEDs --------------------------

static void serviceButton()
{
  static bool     last = false, down = false, handled = false;
  static uint32_t changed = 0;
  uint32_t now = millis();
  bool pressed = !(PINC & _BV(PIN_BUTTON));
  if (pressed != last) { last = pressed; changed = now; }
  if (pressed != down && now - changed > 30)      // steady for 30 ms, so not a spike or a bounce
  {
    down = pressed;
    if (down) handled = false;
    else if (!handled)
    {
      if (quiet) endQuiet();
      else if (exerciseStart) exerciseStart = 0;
      else if (timeIsSet) dateStart = startMark(now);
    }
  }
  if (down && !handled && now - changed > LONG_PRESS_MS) { handled = true; startQuiet(); }
}

// Red LED: number of blinks = what is wrong. Dark = all well.
static uint8_t problem()
{
  switch (hvFault())
  {
    case HV_TOO_LOW:       return 2;
    case HV_TOO_HIGH:      return 3;
    case HV_WONT_TURN_OFF: return 4;
    case HV_RAIL_LOW:      return 6;
    default: break;
  }
  if (!timeIsSet) return 1;
  if (!rtcOk && !rtcSeeking && !rtcSetPending) return 5;
  return 0;
}

static void serviceLeds()
{
  static uint8_t  step = 0, code = 0;
  static uint32_t last = 0;
  if (silent) { PORTC &= ~_BV(PIN_GREEN_LED); PORTD &= ~_BV(PIN_RED_LED); return; }
  if (PINC & _BV(PIN_MSF)) PORTC |= _BV(PIN_GREEN_LED); else PORTC &= ~_BV(PIN_GREEN_LED);
  if (millis() - last < 250) return;
  last = millis();
  if (step == 0) code = problem();
  if (!(step & 1) && step < code * 2) PORTD |= _BV(PIN_RED_LED); else PORTD &= ~_BV(PIN_RED_LED);
  if (++step >= code * 2 + 5) step = 0;
}

// -------------------------------- upkeep --------------------------------

// Everything that must go on even while a serial command is busy
static void upkeep()
{
  static uint8_t lastTicks = 0, lastReadings = 0;
  static bool    reported = false;
  uint8_t ticks = displayTicks(), readings = hvReadings();
  if (ticks != lastTicks && readings != lastReadings)           // only while both interrupts run
  {
    lastTicks = ticks;
    lastReadings = readings;
    wdt_reset();
  }

  hvService();
  msfService();
  serviceClock();
  serviceLeds();
  if (hvFault() == HV_NO_FAULT) reported = false;
  else if (!reported)
  {
    reported = true;
    Serial.print(F("*** HIGH VOLTAGE FAULT: "));
    switch (hvFault())
    {
      case HV_TOO_LOW:  Serial.println(F("too low")); break;
      case HV_TOO_HIGH: Serial.println(F("too high. It stays off, even after a restart. Find the cause, then type: clear")); break;
      case HV_RAIL_LOW: Serial.println(F("the 5 V rail drops too low. Try another USB supply or cable")); break;
      default:          Serial.println(F("still there although it is switched off. Unplug the board")); break;
    }
  }
}

// ---------------------------- serial commands ---------------------------

static bool keyPressed()
{
  if (!Serial.available()) return false;
  while (Serial.available()) Serial.read();
  return true;
}

// Returns true if a key stopped the wait
static bool waitFor(uint32_t ms)
{
  uint32_t start = millis();
  while (millis() - start < ms) { upkeep(); if (keyPressed()) return true; }
  return false;
}

static bool turnOnHv()
{
  hvRetry();
  hvRequest(true);
  uint32_t start = millis();
  while (hvState() != HV_ON && hvState() != HV_FAULT && millis() - start < 2000) upkeep();
  return hvState() == HV_ON;
}

static void turnOffHv()
{
  hvRequest(false);
  uint32_t start = millis();
  do upkeep(); while (hvVolts() > HV_SAFE_V && millis() - start < 10000);
  Serial.print(F("High voltage off, now ")); Serial.print(hvVolts()); Serial.println(F(" V"));
}

static void printVoltages()
{
  Serial.print(F("High voltage ")); Serial.print(hvVolts()); Serial.print(F(" V, "));
  Serial.println(hvState() == HV_ON ? F("on") : hvState() == HV_FAULT ? F("FAULT") : F("off"));
  Serial.print(F("5 V rail     "));
  uint16_t rail = hvRail();
  if (rail) { Serial.print(rail / 1000); Serial.print('.'); print2(rail % 1000 / 10); Serial.println(F(" V")); }
  else Serial.println(F("unknown, assuming 5.00 V. Type v to calibrate"));
}

static void voltageTest()
{
  Serial.println(F("200 V test: off, then on for 10 s with the tubes dark. Any key stops."));
  delay(20);
  keyPressed();                                     // rest of the command line
  displayShow(BLANK, BLANK, BLANK, BLANK);
  turnOffHv();
  uint32_t start = millis();
  bool ok = turnOnHv();
  Serial.print(F("Above ")); Serial.print(HV_READY_V); Serial.print(F(" V after "));
  if (ok) { Serial.print(millis() - start); Serial.println(F(" ms")); } else Serial.println(F("...never"));
  uint16_t low = 999, high = 0;
  for (uint8_t i = 0; ok && i < 20; i++)
  {
    if (waitFor(500)) { Serial.println(F("Stopped")); return; }
    uint16_t v = hvVolts();
    Serial.print(v); Serial.println(F(" V"));
    if (v < low) low = v;
    if (v > high) high = v;
    if (hvState() != HV_ON) ok = false;
  }
  Serial.println(ok && low >= 180 && high <= 220 ? F("OK") : F("NOT OK, it should stay between 180 and 220 V"));
}

// Makes the voltage measurement independent of the 5 V rail
static void calibrate()
{
  Serial.println(F("Calibration: the 200 V goes on with the tubes dark. Don't connect a meter now, only before power-up."));
  delay(20);
  keyPressed();
  displayShow(BLANK, BLANK, BLANK, BLANK);
  bool on = turnOnHv() && !waitFor(2000);
  if (on) Serial.println(F("Type what the meter on TP1 shows, for example 199"));
  uint16_t volts = 0;
  uint8_t digits = 0;
  uint32_t start = millis();
  while (on && digits < 3 && millis() - start < 60000UL)
  {
    upkeep();
    on = hvState() == HV_ON;
    int c = Serial.read();
    if (c >= '0' && c <= '9') { volts = volts * 10 + (c - '0'); digits++; }
    else if (c > ' ') break;
  }
  if (on && digits == 3 && hvCalibrate(volts)) { Serial.println(F("Calibrated:")); printVoltages(); }
  else Serial.println(F("Nothing changed. The 200 V has to be on, and the number has to fit"));
}

static void tubeTest()
{
  Serial.println(F("Each tube shows 0 to 9 in turn, starting on the left. Any key stops."));
  delay(20);
  keyPressed();
  displayShow(BLANK, BLANK, BLANK, BLANK);
  bool go = turnOnHv();
  for (uint8_t tube = 0; go && tube < 4; tube++)
    for (uint8_t digit = 0; go && digit < 10; digit++)
    {
      Serial.print(F("Tube ")); Serial.print(tube + 1); Serial.print(F(" shows ")); Serial.println(digit);
      displayShow(tube == 0 ? digit : BLANK, tube == 1 ? digit : BLANK, tube == 2 ? digit : BLANK, tube == 3 ? digit : BLANK);
      go = !waitFor(800) && hvState() == HV_ON;
    }
  Serial.println(F("Done"));
}

static void radioMonitor()
{
  Serial.println(F("Radio for 2 minutes, any key stops. Carrier off for about 100, 200 or 300 ms, and 500 once a minute."));
  delay(20);
  keyPressed();
  uint32_t start = millis();
  while (millis() - start < 120000UL && !keyPressed())
  {
    upkeep();
    RadioSecond r;
    if (!msfSecond(r)) continue;
    Serial.print(r.offMs); Serial.print(F(" ms, quality ")); Serial.print(r.quality); Serial.print(F(" %, second "));
    if (r.second == 255) Serial.println('?');
    else { Serial.print(r.second); Serial.print(F(", bits ")); Serial.print(r.a); Serial.println(r.b); }
  }
  Serial.println(F("Done"));
}

// s20261224183000 = 24 December 2026, 18:30:00 UK time
static void setByHand()
{
  uint8_t digit[14], n = 0;
  uint32_t start = millis();
  while (n < 14 && millis() - start < 1000)
  {
    upkeep();
    int c = Serial.read();
    if (c >= '0' && c <= '9') digit[n++] = c - '0';
  }
  DateTime d = {(uint8_t)(digit[2] * 10 + digit[3]), (uint8_t)(digit[4] * 10 + digit[5]), (uint8_t)(digit[6] * 10 + digit[7]),
                (uint8_t)(digit[8] * 10 + digit[9]), (uint8_t)(digit[10] * 10 + digit[11]), (uint8_t)(digit[12] * 10 + digit[13])};
  if (n < 14 || digit[0] != 2 || digit[1] != 0 || !isValid(d))
  {
    Serial.println(F("Type it like this: s20261224183000"));
    return;
  }
  uint32_t t = toSeconds(d);
  radioDisagrees = false;
  if (ukSummerTime(t - 3600UL)) t -= 3600UL;
  setClock(t, millis());
  timeIsSet = true;
  rtcSetPending = true;
  if (quiet) endQuiet();
  Serial.print(F("Set to ")); printTime(toLocal(utc)); Serial.println();
}

// The whole word, so that a stray key can't switch a broken supply on again
static void clearTrip()
{
  const char *next = "lear";
  uint32_t start = millis();
  while (*next && millis() - start < 1000)
  {
    upkeep();
    int c = Serial.read();
    if (c < 0) continue;
    if (c != *next) break;
    next++;
  }
  if (*next) Serial.println(F("Type it like this: clear"));
  else if (hvClearTrip()) Serial.println(F("Cleared. The 200 V can switch on again, keep your hands off the board"));
  else Serial.println(F("There is no over-voltage to clear"));
}

static void printStatus()
{
  Serial.print(F("UK time      ")); printTime(toLocal(utc)); Serial.println(timeIsSet ? F("") : F(" (not set)"));
  Serial.print(F("RTC chip     ")); Serial.println(rtcOk ? F("ok") : F("no valid time"));
  Serial.print(F("Radio        "));
  if (msfLocked()) { Serial.print(F("quality ")); Serial.print(msfQuality()); Serial.println(F(" %")); }
  else Serial.println(F("no signal"));
  Serial.print(F("Last sync    "));
  if (lastSync) { Serial.print((utc - lastSync) / 60); Serial.println(F(" min ago")); }
  else Serial.println(F("none since restart"));
  printVoltages();
}

static void printHelp()
{
  Serial.println(F("i status   m radio pulses   q listen with the tubes off   s20261224183000 set UK time\r\n"
                   "h 200 V test   t tube test   e exercise the digits   v calibrate   clear after an over-voltage"));
}

static void serviceSerial()
{
  if (!Serial.available()) return;
  switch (Serial.read())
  {
    case 'i': printStatus(); break;
    case 'h': voltageTest(); break;
    case 't': tubeTest(); break;
    case 'm': radioMonitor(); break;
    case 's': setByHand(); break;
    case 'q': startQuiet(); break;
    case 'v': calibrate(); break;
    case 'c': clearTrip(); break;
    case 'e': exerciseStart = startMark(millis()); break;
    case '?': printHelp(); break;
    default: break;                   // line endings
  }
}

// ------------------------------ setup, loop -----------------------------

void setup()
{
  wdt_enable(WDTO_2S);
  Serial.begin(SERIAL_BAUD);
  Serial.println(F("\r\nNixie clock v4.1. Type ? for the commands"));

  displayBegin();
  hvBegin();
  msfBegin();
  rtcBegin();
  restartReceiver();
  local = fromSeconds(0);

  // Show the time as soon as the RTC has it, instead of blinking first
  uint32_t start = millis();
  while (rtcSeeking && millis() - start < 1600) { upkeep(); serviceRtc(); }
  printStatus();
  // With no time to show, go quiet for the radio right after the first digit sweep
  quietChanged = millis() - (timeIsSet ? 0 : QUIET_GAP_MS - 3000UL);
}

void loop()
{
  if (!silent) serviceRtc();
  serviceRadio();
  serviceQuiet();
  hvRequest(!quiet);
  serviceTubes();
  serviceButton();
  serviceSerial();
  upkeep();
}
