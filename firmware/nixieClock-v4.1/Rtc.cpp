#include "Rtc.h"

// ------------------------------- calendar -------------------------------

static uint8_t daysInMonth(uint8_t y, uint8_t m)
{
  if (m == 2) return (y & 3) ? 28 : 29;
  return (m == 4 || m == 6 || m == 9 || m == 11) ? 30 : 31;
}

bool isValid(const DateTime &t)
{
  return t.year <= 99 && t.month >= 1 && t.month <= 12 && t.day >= 1 && t.day <= daysInMonth(t.year, t.month)
      && t.hour <= 23 && t.minute <= 59 && t.second <= 59;
}

uint32_t toSeconds(const DateTime &t)
{
  uint16_t days = t.year * 365U + (t.year + 3) / 4 + t.day - 1;
  for (uint8_t m = 1; m < t.month; m++) days += daysInMonth(t.year, m);
  return ((days * 24UL + t.hour) * 60UL + t.minute) * 60UL + t.second;
}

DateTime fromSeconds(uint32_t s)
{
  DateTime t;
  t.second = s % 60; s /= 60;
  t.minute = s % 60; s /= 60;
  t.hour   = s % 24;
  uint16_t days = s / 24;
  for (t.year = 0; ; t.year++)
  {
    uint16_t n = (t.year & 3) ? 365 : 366;
    if (days < n) break;
    days -= n;
  }
  for (t.month = 1; days >= daysInMonth(t.year, t.month); t.month++) days -= daysInMonth(t.year, t.month);
  t.day = days + 1;
  return t;
}

uint8_t weekday(uint32_t s) { return (s / 86400UL + 6) % 7; }   // 2000-01-01 was a Saturday

bool ukSummerTime(uint32_t utc)
{
  DateTime t = fromSeconds(utc);
  if (t.month < 3 || t.month > 10) return false;
  if (t.month > 3 && t.month < 10) return true;
  DateTime change = {t.year, t.month, 31, 1, 0, 0};             // both months have 31 days
  uint32_t at = toSeconds(change);
  at -= weekday(at) * 86400UL;
  return (t.month == 3) == (utc >= at);
}

// ---------------------------------- I2C ---------------------------------
// The Wire library in MiniCore is built without its timeout, so a stuck bus
// would stop the clock. Only one chip is on this bus, which keeps this short.

static const uint8_t kChip = 0x51 << 1;
static bool busOk = true;

static bool wait()
{
  uint32_t start = micros();
  while (!(TWCR & _BV(TWINT))) if (micros() - start > 1000) return busOk = false;
  return true;
}

static bool send(uint8_t value, uint8_t expectedStatus)
{
  TWDR = value;
  TWCR = _BV(TWINT) | _BV(TWEN);
  return wait() && (TWSR & 0xF8) == expectedStatus;
}

static bool start(uint8_t addressAndDirection)
{
  TWCR = _BV(TWINT) | _BV(TWSTA) | _BV(TWEN);
  if (!wait()) return false;
  uint8_t status = TWSR & 0xF8;
  if (status != 0x08 && status != 0x10) return busOk = false;
  return send(addressAndDirection, (addressAndDirection & 1) ? 0x40 : 0x18);
}

// A reset in the middle of a read can leave the chip holding SDA low. Clock it
// until it lets go, then switch the hardware on again.
static void busBegin()
{
  TWCR = 0;
  PORTC &= ~(_BV(PC4) | _BV(PC5));
  DDRC  &= ~(_BV(PC4) | _BV(PC5));      // both released, R15 and R16 pull them up
  delayMicroseconds(10);
  for (uint8_t i = 0; i < 9 && !(PINC & _BV(PC4)); i++)
  {
    DDRC |= _BV(PC5);  delayMicroseconds(10);
    DDRC &= ~_BV(PC5); delayMicroseconds(10);
  }
  TWSR = 0;
  TWBR = (F_CPU / 100000UL - 16) / 2;   // 100 kHz
  TWCR = _BV(TWEN);
  busOk = true;
}

static bool finish(bool ok)
{
  TWCR = _BV(TWINT) | _BV(TWEN) | _BV(TWSTO);
  uint32_t since = micros();
  while (TWCR & _BV(TWSTO)) if (micros() - since > 1000) { busOk = false; break; }
  if (!busOk) { busBegin(); return false; }
  return ok;
}

static bool writeRegisters(uint8_t reg, const uint8_t *data, uint8_t n)
{
  bool ok = start(kChip) && send(reg, 0x28);
  while (ok && n--) ok = send(*data++, 0x28);
  return finish(ok);
}

static bool writeRegister(uint8_t reg, uint8_t value) { return writeRegisters(reg, &value, 1); }

static bool readRegisters(uint8_t reg, uint8_t *data, uint8_t n)
{
  bool ok = start(kChip) && send(reg, 0x28) && start(kChip | 1);
  while (ok && n--)
  {
    TWCR = _BV(TWINT) | _BV(TWEN) | (n ? _BV(TWEA) : 0);    // refuse after the last byte
    ok = wait();
    *data++ = TWDR;
  }
  return finish(ok);
}

// --------------------------------- chip ---------------------------------

static uint8_t toBcd(uint8_t v)   { return (v / 10) << 4 | (v % 10); }
static uint8_t fromBcd(uint8_t v) { return ((v & 0x0F) > 9 || v > 0x99) ? 255 : (v >> 4) * 10 + (v & 0x0F); }

void rtcBegin()
{
  busBegin();
  writeRegister(0x00, 0);               // run, in case a reset interrupted rtcLoad()
  writeRegister(0x01, 0);               // no alarm or timer interrupts
  writeRegister(0x0D, 0);               // clock output off: it would drain the supercapacitor
}

bool rtcRead(uint32_t &utc, bool &trusted)
{
  uint8_t r[7];
  if (!readRegisters(0x02, r, 7)) return false;
  DateTime t = {fromBcd(r[6]), fromBcd(r[5] & 0x1F), fromBcd(r[3] & 0x3F),
                fromBcd(r[2] & 0x3F), fromBcd(r[1] & 0x7F), fromBcd(r[0] & 0x7F)};
  if (!isValid(t)) return false;
  utc = toSeconds(t);
  trusted = !(r[0] & 0x80);             // VL bit: set when the backup voltage ran out
  return true;
}

bool rtcLoad(uint32_t utc)
{
  if (!writeRegister(0x00, 0x20)) return false;
  DateTime t = fromSeconds(utc);
  const uint8_t r[7] = {toBcd(t.second), toBcd(t.minute), toBcd(t.hour), toBcd(t.day),   // also clears VL
                        weekday(utc), toBcd(t.month), toBcd(t.year)};
  return writeRegisters(0x02, r, 7);
}

bool rtcStart() { return writeRegister(0x00, 0); }
