#include <avr/eeprom.h>
#include "HighVoltage.h"
#include "config.h"
#include "Display.h"

// The ADC runs continuously, one reading every 104 us. If the feedback ever
// fails, the supply can climb from 200 V to 250 V in about 2.5 ms, so the
// over-voltage check is done here in the interrupt and not in the main loop.
//
// All readings are relative to the 5 V rail. If it drops, the 200 V looks too high. To
// tell the two apart, the ADC also reads the chip's own reference: after every 64
// readings while the 200 V is off, but only after every 1024 while it is on, because
// nobody watches the 200 V for those 0.6 ms.
static const uint8_t kMuxHv  = _BV(REFS0) | HV_ADC_CHANNEL;
static const uint8_t kMuxRef = _BV(REFS0) | REF_ADC_CHANNEL;

static volatile uint16_t sTripCount = (uint32_t)HV_TRIP_V * 1024 / (5 * HV_DIVIDER);
static volatile bool     sTripped = false;
static volatile bool     sChecked = false;                // the next two were measured after the trip
static volatile uint16_t sCheckSum64 = 0, sCheckRef16 = 0;
static volatile uint16_t sSum64 = 0;    // sum of the last 64 readings
static volatile uint8_t  sSums = 0;     // counts those sums
static volatile uint16_t sRef16 = 0;    // sum of the last 16 readings of the reference
static volatile uint8_t  sRefs = 0;     // counts those sums

ISR(ADC_vect)
{
  static uint8_t  over = 0, count = 0, blocks = 0, refLeft = 0, pairs = 0;
  static uint16_t sum = 0, ref = 0;
  uint16_t reading = ADC;

  if (refLeft)                          // five readings of the reference: three to settle, then two that count
  {
    if (--refLeft >= 2) return;
    ref += reading;
    if (refLeft == 1) { ADMUX = kMuxHv; return; }         // works one reading late, the next one has started
    pairs++;
    // After a trip: the 200 V in between two looks at the rail, so it doesn't matter if that is still moving
    if (pairs == 2 && sTripped && !sChecked) { sCheckSum64 = sSum64; sCheckRef16 = ref * 4; sChecked = true; }
    if (pairs == 8) { sRef16 = ref; sRefs++; ref = 0; pairs = 0; }
    return;
  }

  if (reading > sTripCount)
  {
    if (++over >= 2)
    {
      PORTD &= ~_BV(PIN_HV_EN);         // first of all off, whatever the reason
      over = 0;
      if (!sTripped) { sTripped = true; ref = 0; pairs = 0; }
    }
  }
  else over = 0;

  sum += reading;
  if (++count == 63)
  {
    if (!(PORTD & _BV(PIN_HV_EN)) || ++blocks >= 16) { blocks = 0; ADMUX = kMuxRef; }
  }
  else if (count == 64)
  {
    sSum64 = sum; sSums++; sum = 0; count = 0;
    if (ADMUX == kMuxRef) refLeft = 5;
  }
}

static bool     sWanted = false;
static HvState  sState = HV_OFF;
static HvFault  sFault = HV_NO_FAULT;
static uint8_t  sTries = 0;
static uint32_t sSince = 0;             // start of the current state
static uint32_t sLastGood = 0;          // last time the voltage was high enough while on
static uint32_t sFreshAt = 0;           // micros() of the last new reading
static uint16_t sReference = 0;         // the chip's own reference in mV, 0 = not calibrated
static uint16_t sRail = 5000;           // mV
static bool     sRailKnown = false;     // measured since the restart

static uint8_t  *const kSaved = (uint8_t *)HV_SAVE_AT;
static uint16_t *const kSavedRef = (uint16_t *)HV_REF_AT;

static uint16_t readShared(volatile uint16_t &v)          // two bytes, written by the interrupt
{
  noInterrupts();
  uint16_t copy = v;
  interrupts();
  return copy;
}

static bool validReference(uint32_t mv) { return mv >= HV_REF_MIN_MV && mv <= HV_REF_MAX_MV; }

static uint16_t railFrom(uint16_t ref16)
{
  if (!sReference || ref16 < 2000) return 5000;           // no such reading below 9 V
  return (uint32_t)sReference * 16384 / ref16;
}

static uint16_t voltsFrom(uint16_t sum64, uint16_t rail)
{
  uint16_t fullScale = ((uint32_t)rail * HV_DIVIDER + 500) / 1000;
  return ((uint32_t)sum64 * fullScale + 32768UL) >> 16;
}

static void updateRail()
{
  sRail = railFrom(readShared(sRef16));
  sRailKnown = true;
  uint16_t rail = max(sRail, HV_RAIL_MIN_MV);
  uint16_t tripCount = HV_TRIP_V * 1024000UL / ((uint32_t)rail * HV_DIVIDER);
  noInterrupts();
  sTripCount = tripCount;
  interrupts();
}

static void rearm()
{
  noInterrupts();
  sTripped = sChecked = false;          // if it is still too high, the next readings set it again
  interrupts();
}

static void enterState(HvState s) { sState = s; sSince = millis(); }

static void off()
{
  displayLit(false);
  PORTD &= ~_BV(PIN_HV_EN);
}

static void fail(HvFault f)
{
  off();
  sFault = f;
  enterState(HV_FAULT);
}

void hvBegin()
{
  PORTD &= ~_BV(PIN_HV_EN);
  DDRD  |= _BV(PIN_HV_EN);
  ADMUX  = kMuxHv;
  ADCSRB = 0;
  ADCSRA = _BV(ADEN) | _BV(ADSC) | _BV(ADATE) | _BV(ADIE) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);
  sFreshAt = micros();
  enterState(HV_OFF);
  uint16_t saved = eeprom_read_word(kSavedRef);
  if (validReference(saved)) sReference = saved;
  if (eeprom_read_byte(kSaved) == HV_SAVE_MARK) { sTripped = true; fail(HV_TOO_HIGH); }
}

void hvRequest(bool on) { sWanted = on; }

uint16_t hvVolts() { return voltsFrom(readShared(sSum64), sRail); }
uint16_t hvRail() { return sReference ? sRail : 0; }

bool hvCalibrate(uint16_t volts)
{
  uint32_t sum = readShared(sSum64), ref = readShared(sRef16);
  if (sState != HV_ON || volts < HV_LOW_V || volts > 250) return false;
  uint32_t reference = volts * 1000UL * ref / (sum * HV_DIVIDER / 4);     // 64 and 16 readings, hence the 4
  if (!validReference(reference)) return false;
  sReference = reference;
  eeprom_update_word(kSavedRef, sReference);
  updateRail();
  return true;
}

void hvService()
{
  uint32_t now = millis();
  static uint8_t lastRefs = 0;
  uint8_t refs = sRefs;
  if (refs != lastRefs) { lastRefs = refs; updateRail(); }
  uint16_t volts = hvVolts();

  // Without readings there is no over-voltage protection, so no 200 V either. The
  // watchdog then restarts the board, which sets the measurement up again.
  static uint8_t lastSums = 0;
  uint8_t sums = sSums;
  if (sums != lastSums) { lastSums = sums; sFreshAt = micros(); }
  else if (sState != HV_FAULT && micros() - sFreshAt > HV_STALE_US)
  {
    if (sState != HV_OFF) { off(); enterState(HV_OFF); }
    return;
  }

  // The interrupt has switched the 200 V off. Was it really too high, or was the 5 V rail
  // too low? The capacitors still hold the voltage, so look again. That takes 15 ms.
  if (sTripped && sFault != HV_TOO_HIGH)
  {
    off();
    if (sReference && !sChecked) return;
    if (!sReference || voltsFrom(sCheckSum64, railFrom(sCheckRef16)) >= HV_REAL_V) fail(HV_TOO_HIGH);
    else { rearm(); fail(HV_RAIL_LOW); }
    return;                             // sSince is newer than now, so no waiting time can be judged this time
  }

  switch (sState)
  {
    case HV_OFF:
      if (volts > 2 * HV_SAFE_V && now - sSince > 5000) { fail(HV_WONT_TURN_OFF); break; }
      if (!sWanted || !sRailKnown) break;           // the first look at the rail takes 60 ms
      sTries++;
      enterState(HV_STARTING);
      noInterrupts();                   // a trip that lands here must win
      if (!sTripped) PORTD |= _BV(PIN_HV_EN);
      interrupts();
      break;

    case HV_STARTING:
      if (!sWanted) { off(); sTries = 0; enterState(HV_OFF); break; }
      if (volts >= HV_READY_V) { sLastGood = now; enterState(HV_ON); displayLit(true); }
      else if (now - sSince > HV_START_MS) fail(HV_TOO_LOW);
      break;

    case HV_ON:
      if (!sWanted) { off(); sTries = 0; enterState(HV_OFF); break; }
      if (volts >= HV_LOW_V) sLastGood = now;
      else if (now - sLastGood > HV_LOW_MS) { fail(HV_TOO_LOW); break; }
      if (now - sSince > 60000UL) sTries = 0;
      break;

    case HV_FAULT:
      // Only a low voltage is worth another try, of the 200 V or the 5 V. The others stay
      // off until somebody has looked at the board. The EEPROM is written only once.
      if (sFault == HV_TOO_HIGH && now - sSince > HV_SAVE_MS) eeprom_update_byte(kSaved, HV_SAVE_MARK);
      if ((sFault == HV_TOO_LOW || sFault == HV_RAIL_LOW) && sTries < HV_MAX_TRIES && now - sSince > HV_RETRY_MS)
      {
        sFault = HV_NO_FAULT;
        enterState(HV_OFF);
      }
      break;
  }
}

void hvRetry()
{
  if (sFault != HV_TOO_LOW && sFault != HV_RAIL_LOW) return;
  sFault = HV_NO_FAULT;
  sTries = 0;
  enterState(HV_OFF);
}

bool hvClearTrip()
{
  if (sFault != HV_TOO_HIGH) return false;
  eeprom_update_byte(kSaved, 0xFF);
  rearm();
  sFault = HV_NO_FAULT;
  sTries = 0;
  enterState(HV_OFF);
  return true;
}

uint8_t hvReadings() { return sSums; }
HvState hvState() { return sState; }
HvFault hvFault() { return sFault; }
