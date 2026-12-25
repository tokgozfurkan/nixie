#include "Display.h"
#include "config.h"

// Digit to port B low nibble. Both the decoder inputs and the tube wiring are
// permuted on this board. Digits 0-9 need decoder codes 3 0 8 7 1 6 5 4 2 9,
// and the code bits A B C D sit on PB3 PB1 PB0 PB2. The last entry is code 15,
// which turns every cathode off.
static const uint8_t kCode[11] = {0xA, 0x0, 0x4, 0xB, 0x8, 0x3, 0x9, 0x1, 0x2, 0xC, 0xF};
static const uint8_t kDark = 0xF;

static const uint8_t kAnode[4] = {_BV(PIN_ANODE_N1), _BV(PIN_ANODE_N2), _BV(PIN_ANODE_N3), _BV(PIN_ANODE_N4)};

static volatile uint8_t sCode[4] = {kDark, kDark, kDark, kDark};
static volatile bool    sLit = false;
static volatile uint8_t sTube = 0;
static volatile uint8_t sTicks = 0;

static_assert(DARK_US >= 100 && DARK_US <= SLOT_US - 50, "at least 100 us dark between tubes, and some light");

// No ghosting: an anode driver needs some microseconds to switch off, and the tube
// a few more to go dark. Until then the old digit stays selected, so the last
// light still comes from the right digit. Changing or blanking it at once would
// spread that light over other digits.

// Start of the dark time: only the anode goes off.
ISR(TIMER1_COMPA_vect)
{
  PORTD &= ~ANODE_MASK;
  TIFR1 = _BV(OCF1B);       // drop a late "light up" from the slot that just ended
  sTube = (sTube + 1) & 3;
  sTicks++;
}

// End of the dark time: select the next digit first, then its anode.
ISR(TIMER1_COMPB_vect)
{
  uint8_t code = sLit ? sCode[sTube] : kDark;
  PORTB = (PORTB & ~BCD_MASK) | code;
  if (code != kDark) PORTD |= kAnode[sTube];
}

void displayBegin()
{
  noInterrupts();
  TCCR1A = 0;
  TCCR1B = _BV(WGM12) | _BV(CS11);            // count to OCR1A, 0.5 us per step
  TCNT1  = 0;
  OCR1A  = SLOT_US * 2 - 1;
  OCR1B  = DARK_US * 2;
  TIFR1  = _BV(OCF1A) | _BV(OCF1B);
  TIMSK1 = _BV(OCIE1A) | _BV(OCIE1B);
  interrupts();
}

void displayShow(uint8_t n1, uint8_t n2, uint8_t n3, uint8_t n4)
{
  const uint8_t digit[4] = {n1, n2, n3, n4};
  for (uint8_t i = 0; i < 4; i++) sCode[i] = kCode[digit[i] <= BLANK ? digit[i] : BLANK];
}

void displayLit(bool on)
{
  noInterrupts();
  sLit = on;
  if (!on) PORTD &= ~ANODE_MASK;
  interrupts();
}

uint8_t displayTicks() { return sTicks; }
