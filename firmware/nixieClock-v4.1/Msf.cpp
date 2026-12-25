#include "Msf.h"
#include "config.h"
#include "Rtc.h"

// ------------------------------- sampling -------------------------------
// Timer 2 looks at the receiver every 2 ms. Five looks make one 10 ms step, with
// a count of 0-5 for how often the carrier was off.

static volatile uint8_t sSteps[64];
static volatile uint8_t sHead = 0, sLooks = 0;
static uint8_t sTail = 0;

ISR(TIMER2_COMPA_vect)
{
  static uint8_t off = 0;
  if (PINC & _BV(PIN_MSF)) off++;
  if (++sLooks < 5) return;
  sLooks = 0;
  sSteps[sHead & 63] = off;
  sHead++;
  off = 0;
}

// ------------------------------- the ticks ------------------------------
// Every second starts with the carrier going off for at least 0.1 s. Adding up
// many seconds step by step makes that edge stand out from any noise.

static uint16_t sFold[100];            // "carrier off" per step of the second, over about a minute
static uint16_t sFoldFull;             // what ten steps would hold if always off
static uint8_t  sFoldStep, sFoldAge;
static bool     sLocked;
static uint8_t  sStep;                 // steps since the start of the second
static uint8_t  sMoved;
static int8_t   sShift;                // how much later the pulses end than expected, in steps

// ------------------------------- the bits -------------------------------
// Each second gives two bits with a confidence from -7 (surely 0) to 7 (surely 1).

static const uint16_t kHistory = 8 * 60;
static uint8_t  sHistory[kHistory];    // A + 8 in the high half, B + 8 in the low half
static uint16_t sNow, sStored;         // newest entry, number of entries
static int16_t  sMinute[60];           // evidence that a minute starts in this slot
static uint8_t  sSumStart, sSumA, sSumB, sSumMark, sSumRest;
static uint16_t sSumOff;
static bool     sWhole;                // the current second was seen from its start

static RadioTime   sTime;
static RadioSecond sSecond;
static bool        sTimeNew, sSecondNew;
static uint16_t    sQuality8;             // average quality x 8

static void forgetBits()
{
  sNow = sStored = 0;
  memset(sMinute, 0, sizeof sMinute);
  sWhole = false;
}

static uint16_t fold(int16_t i) { return sFold[(i + 200) % 100]; }

// Receivers make the pulses longer or shorter. All pulses end at a multiple of
// 0.1 s plus that same error, so look for the common step down.
static void measurePulses(uint8_t start)
{
  int32_t best = INT32_MIN;
  for (int8_t late = -4; late <= 6; late++)
  {
    int32_t drop = 0;
    for (uint8_t end = 10; end <= 30; end += 10)
      for (uint8_t i = 0; i < 3; i++)
        drop += (int32_t)fold(start + end + late - 1 - i) - fold(start + end + late + i);
    if (drop > best) { best = drop; sShift = late - 1; }         // the windows below suit 1 step late
  }
}

static void trackTicks()
{
  // Off during the first 6 steps of a second, on during the 10 before it
  int32_t first = 0, best = INT32_MIN, second = 0;
  uint8_t at = 0;
  for (uint8_t i = 0; i < 6; i++) first += 5 * (int32_t)sFold[i];
  for (uint8_t i = 90; i < 100; i++) first -= 3 * (int32_t)sFold[i];
  for (uint8_t pass = 0; pass < 2; pass++)      // the best edge, then the best one elsewhere
  {
    int32_t edge = first;
    for (uint8_t i = 0; i < 100; i++)
    {
      if (pass == 0) { if (edge > best) { best = edge; at = i; } }
      else
      {
        uint8_t apart = i > at ? i - at : at - i;
        if (apart > 50) apart = 100 - apart;
        if (apart > 12 && edge > second) second = edge;
      }
      edge += 5 * ((int32_t)fold(i + 6) - fold(i)) - 3 * ((int32_t)fold(i) - fold(i - 10));
    }
  }
  if (best * 5 < sFoldFull * 3L || best * 2 < second * 3) return;     // not clear enough
  measurePulses(at);

  uint8_t step = (100 - at) % 100;              // where in the second we are now
  if (!sLocked)
  {
    sLocked = true;
    sStep = step;
    sMoved = 0;
    forgetBits();
    return;
  }
  int8_t ahead = (int8_t)((sStep + 150 - step) % 100) - 50;
  if (ahead > 6 || ahead < -6)
  {
    if (++sMoved >= 8) { sStep = step; sMoved = 0; forgetBits(); }
    return;
  }
  sMoved = 0;
  if (ahead && sStep > 5 && sStep < 94) sStep += ahead > 0 ? -1 : 1;
}

// ------------------------------ the message -----------------------------
// Minute N carries the time at the start of minute N + 1.

static uint8_t bcd(uint8_t v) { return (v / 10) << 4 | (v % 10); }

// Confidence of a bit: second i of the minute that started 'back' minutes ago
static int8_t bitOf(uint8_t s, uint8_t back, uint8_t i, bool b)
{
  int16_t ago = (int16_t)s - i + 60 * back;
  if (ago < 0 || ago >= (int16_t)sStored) return 0;
  int16_t at = (int16_t)sNow - ago;
  uint8_t v = sHistory[at < 0 ? at + kHistory : at];
  return (int8_t)(b ? v & 15 : v >> 4) - 8;
}

struct Found { uint8_t value; int16_t margin; };

// The value of a BCD field that fits best, and how far it beats the runner-up
static Found findField(uint8_t s, uint8_t minutes, uint8_t from, uint8_t bits, uint8_t low, uint8_t high)
{
  int16_t sum[8], best = INT16_MIN, second = INT16_MIN;
  Found f = {0, 0};
  for (uint8_t i = 0; i < bits; i++)
  {
    sum[i] = 0;
    for (uint8_t k = 0; k < minutes; k++) sum[i] += bitOf(s, k, from + i, false);
  }
  for (uint8_t v = low; v <= high; v++)
  {
    int16_t fit = 0;
    uint8_t mask = 1 << (bits - 1), code = bcd(v);
    for (uint8_t i = 0; i < bits; i++, mask >>= 1) fit += (code & mask) ? sum[i] : -sum[i];
    if (fit > best) { second = best; best = fit; f.value = v; }
    else if (fit > second) second = fit;
  }
  f.margin = best - second;
  return f;
}

// The minute differs in every frame, so all frames are lined up for each candidate
static Found findMinute(uint8_t s)
{
  int16_t fit[60];
  memset(fit, 0, sizeof fit);
  for (uint8_t k = 0; k < 8; k++)
  {
    int8_t bit[7];
    uint8_t any = 0;
    for (uint8_t i = 0; i < 7; i++) { bit[i] = bitOf(s, k, 45 + i, false); any |= bit[i]; }
    if (!any) continue;
    for (uint8_t m = 0; m < 60; m++)
    {
      uint8_t code = bcd(m >= k ? m - k : m + 60 - k), mask = 0x40;
      for (uint8_t i = 0; i < 7; i++, mask >>= 1) fit[m] += (code & mask) ? bit[i] : -bit[i];
    }
  }
  int16_t best = INT16_MIN, second = INT16_MIN;
  Found f = {0, 0};
  for (uint8_t m = 0; m < 60; m++)
  {
    if (fit[m] > best) { second = best; best = fit[m]; f.value = m; }
    else if (fit[m] > second) second = fit[m];
  }
  f.margin = best - second;
  return f;
}

static int16_t sFits, sAll;            // evidence that agrees with the result, and all evidence
static uint16_t sBits;                 // number of bits it came from

static void compare(uint8_t s, uint8_t back, uint8_t from, uint8_t bits, uint8_t code)
{
  for (uint8_t mask = 1 << (bits - 1); mask; mask >>= 1, from++)
  {
    int8_t v = bitOf(s, back, from, false);
    sFits += (code & mask) ? v : -v;
    sAll  += v < 0 ? -v : v;
    if (s + 60 * back >= from && s + 60 * back - from < (int16_t)sStored) sBits++;
  }
}

static int16_t parityFits(uint8_t s, uint8_t back, uint8_t i, uint8_t code1, uint8_t code2 = 0)
{
  int8_t v = bitOf(s, back, i, true);
  return __builtin_parity(code1 ^ code2) ? -v : v;               // odd parity
}

// s = number of the second that just ended. Returns true if the time is sure.
static bool decode(uint8_t s, RadioTime &r)
{
  const int16_t kMargin = 9, kParity = 5;                        // one clean bit gives 14 and 7
  Found minute = findMinute(s);
  if (minute.margin < kMargin) return false;

  // Only minutes of the same hour, or the same day, can vote for the hour or date
  uint8_t m = minute.value, inHour = m < 7 ? m + 1 : 8;
  Found hour = findField(s, inHour, 39, 6, 0, 23);
  if (hour.margin < kMargin) return false;
  uint8_t inDay = hour.value ? 8 : inHour;
  Found year  = findField(s, inDay, 17, 8, 0, 99);  if (year.margin  < kMargin) return false;
  Found month = findField(s, inDay, 25, 5, 1, 12);  if (month.margin < kMargin) return false;
  Found day   = findField(s, inDay, 30, 6, 1, 31);  if (day.margin   < kMargin) return false;
  Found week  = findField(s, inDay, 36, 3, 0, 6);   if (week.margin  < kMargin) return false;
  int16_t margin = min(min(min(minute.margin, hour.margin), min(year.margin, month.margin)), min(day.margin, week.margin));

  DateTime d = {year.value, month.value, day.value, hour.value, m, 0};
  if (!isValid(d)) return false;
  uint32_t civil = toSeconds(d);
  if (weekday(civil) != week.value) return false;

  // Everything received has to agree with the result, not just the winning bits
  uint8_t y = bcd(year.value), mo = bcd(month.value), dd = bcd(day.value), h = bcd(hour.value);
  int16_t p1 = 0, p2 = 0, p3 = 0, p4 = 0, summer = 0;
  sFits = sAll = sBits = 0;
  for (uint8_t k = 0; k < 8; k++)
  {
    uint8_t mm = bcd(m >= k ? m - k : m + 60 - k);
    compare(s, k, 45, 7, mm);
    compare(s, k, 52, 8, 0x7E);
    if (k < inHour)
    {
      compare(s, k, 39, 6, h);
      p4 += parityFits(s, k, 57, h, mm);
      summer += bitOf(s, k, 58, true);
    }
    if (k < inDay)
    {
      compare(s, k, 17, 8, y);
      compare(s, k, 25, 5, mo);
      compare(s, k, 30, 6, dd);
      compare(s, k, 36, 3, week.value);
      p1 += parityFits(s, k, 54, y);
      p2 += parityFits(s, k, 55, mo, dd);
      p3 += parityFits(s, k, 56, week.value);
    }
  }
  int16_t parity = min(min(p1, p2), min(p3, p4));
  uint8_t agree = sFits <= 0 ? 0 : (uint32_t)sFits * 100 / sAll;
  if (agree < 75) return false;
  int16_t extra = 100 - agree;                                   // the noisier, the more evidence it takes
  int16_t flag = summer < 0 ? -summer : summer;
  r.strong = margin >= 2 * kMargin + extra && parity >= 2 * kParity + extra / 2;
  // One minute is enough only if nearly every bit was clear. Two disturbed bits can
  // still pass the parity check, so otherwise two minutes have to agree.
  bool clear = (uint32_t)sAll * 100 >= sBits * 7UL * 96;
  if (!clear && !r.strong) return false;
  if (margin < kMargin + extra || parity < kParity + extra / 2 || flag < kParity + extra / 2) return false;

  // The summer time flag is a single bit. If it contradicts the calendar rule, wait
  // until four clean minutes say so.
  r.summer = summer > 0;
  uint32_t utc = civil - (r.summer ? 3600UL : 0);
  if (r.summer != ukSummerTime(utc) && flag < 28) return false;

  r.utc = utc - 60 + s;
  return true;
}

// ------------------------------ one second ------------------------------

static int8_t confidence(int8_t value, int16_t weight)           // value -30..30, weight 0..200
{
  int16_t v = value * weight;                                    // up to 6000
  return (v + (v < 0 ? -428 : 428)) / 857;                       // -7..7
}

static void endSecond(uint32_t startedAt)
{
  // A good second is off at the start (40 looks) and on in the second half (200)
  int16_t weight = sSumStart * 5 - sSumRest;
  if (weight < 0) weight = 0;
  int8_t a = confidence(2 * sSumA - 30, weight);
  int8_t b = confidence(2 * sSumB - 30, weight);
  int8_t mark = confidence((int8_t)sSumMark - 30, weight);
  if (sStored) sQuality8 += weight / 2 - sQuality8 / 8;
  else sQuality8 = weight * 4;

  sNow = sNow + 1 == kHistory ? 0 : sNow + 1;
  if (sStored < kHistory) sStored++;
  sHistory[sNow] = (a + 8) << 4 | (b + 8);

  // Does a minute start here? It begins with 0.5 s off, after the bits 01111110.
  int16_t fits = 3 * mark;
  for (uint8_t i = 1; i <= 8; i++)
  {
    int8_t v = bitOf(i, 0, 0, false);
    fits += (i == 1 || i == 8) ? -v : v;
  }
  uint8_t slot = sNow % 60;
  sMinute[slot] += fits - (sMinute[slot] >> 3);

  int16_t best = INT16_MIN, second = INT16_MIN;
  uint8_t at = 0;
  for (uint8_t i = 0; i < 60; i++)
  {
    if (sMinute[i] > best) { second = best; best = sMinute[i]; at = i; }
    else if (sMinute[i] > second) second = sMinute[i];
  }
  bool known = best >= 30 && best - second >= 25;
  uint8_t s = (slot + 60 - at) % 60;

  sSecond.offMs = sSumOff * 2;
  sSecond.quality = weight / 2;
  sSecond.second = known ? s : 255;
  sSecond.a = a > 0;
  sSecond.b = b > 0;
  sSecondNew = true;

  if (known && decode(s, sTime)) { sTime.startedAt = startedAt; sTimeNew = true; }
}

static void step(uint8_t off, uint32_t endedAt)
{
  sFold[sFoldStep] += off * 16 - (sFold[sFoldStep] >> 6);
  if (++sFoldStep == 100)
  {
    sFoldStep = 0;
    sFoldFull += 800 - (sFoldFull >> 6);
    if (sFoldAge < 255) sFoldAge++;
    if (sFoldAge >= 3) trackTicks();
  }
  if (!sLocked) return;

  if (sStep == 0) { sSumStart = sSumA = sSumB = sSumMark = sSumRest = sSumOff = 0; sWhole = true; }
  static int8_t shift = 0;
  if (sStep == 0) shift = sShift;
  int8_t at = sStep - shift;
  if (sStep < 55) sSumOff += off;
  if      (sStep >= 1  && sStep <= 8)  sSumStart += off;
  else if (at >= 13 && at <= 18) sSumA += off;                   // still off here: 0.2 s or longer
  else if (at >= 23 && at <= 28) sSumB += off;                   // 0.3 s, or a second short pulse
  else if (at >= 35 && at <= 46) sSumMark += off;                // 0.5 s: a minute starts
  else if (sStep >= 55 && sStep <= 94) sSumRest += off;
  if (sStep == 95 && sWhole) endSecond(endedAt - 960);
  if (++sStep == 100) sStep = 0;
}

// ------------------------------- interface ------------------------------

void msfBegin()
{
  forgetBits();
  TCCR2B = 0;
  TCCR2A = _BV(WGM21);
  TCNT2  = 0;
  OCR2A  = 249;                        // 16 MHz / 128 / 250 = 500 Hz
  TIFR2  = _BV(OCF2A);
  TIMSK2 = _BV(OCIE2A);
  TCCR2B = _BV(CS22) | _BV(CS20);
}

void msfRestart()
{
  sTail = sHead;
  sLocked = false;
  sFoldStep = sFoldAge = 0;
  sFoldFull = 0;
  memset(sFold, 0, sizeof sFold);
  sQuality8 = 0;
}

void msfService()
{
  for (;;)
  {
    noInterrupts();
    uint8_t waiting = sHead - sTail, looks = sLooks;
    uint32_t now = millis();
    interrupts();
    if (!waiting) return;
    if (waiting > 64) { msfRestart(); return; }     // fell behind: the place in the second is lost
    uint8_t off = sSteps[sTail & 63];
    sTail++;
    step(off, now - (waiting - 1) * 10 - looks * 2);
  }
}

bool msfTake(RadioTime &r)
{
  if (!sTimeNew) return false;
  sTimeNew = false;
  r = sTime;
  return true;
}

bool msfSecond(RadioSecond &s)
{
  if (!sSecondNew) return false;
  sSecondNew = false;
  s = sSecond;
  return true;
}

bool    msfLocked()  { return msfQuality() >= 10; }
uint8_t msfQuality() { return sLocked ? sQuality8 / 8 : 0; }
