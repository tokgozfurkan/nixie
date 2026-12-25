# Firmware for the v4.1 board

Shows UK time on the four tubes, sets itself from the MSF radio signal and keeps time in the PCF8563 between syncs.

**Tested only in a simulator so far, not on a real board.**

> **This board makes 200 V as soon as it has power and this firmware.** With R51 open the tubes stay off it, but TP1, C9 and C10 don't. After unplugging, treat the board as live until a meter on TP1 reads below 30 V. The firmware can't replace a hardware cut-off.

## Loading it

In the Arduino IDE, install MiniCore ([how](../../docs/FLASHING.md#arduino-ide-settings)) and choose:

| Setting | Value |
| --- | --- |
| Board | ATmega328 |
| Variant | 328P / 328PA |
| Clock | External 16 MHz |
| BOD | BOD 2.7V |
| EEPROM | EEPROM retained |
| Compiler LTO | LTO enabled |
| Bootloader | Yes (UART0) |

1. **Once per new chip:** connect a USBasp to J2. Power the board from the USBasp or from USB-C, never both. Choose the programmer "USBasp slow", then **Tools > Burn Bootloader**.
2. **Every time after that:** connect USB-C to the computer and press **Upload**.

The serial monitor runs at 115200 baud. Opening it restarts the clock, which is normal.

## First power-up

Start after step 7 of the [assembly order](../../hardware/v4.1/README.md): R51 open, no tubes and no K155ID1.

1. Power the board from a 5 V supply limited to about 200 mA and check the 5 V rail. Read the [USB-C note](../../hardware/v4.1/README.md#open-validation) before connecting a computer.
2. Raise the current limit to about 1 A. The 200 V supply can take 0.6 A while it starts, and a 5 V rail that drops looks like an over-voltage until step 4 is done.
   Unplug, clip a meter to TP1 and GND, on a range above 250 V, and plug in again. Then load the bootloader and the firmware, and keep your hands off the board from here on.
3. Open the serial monitor and type `h`. The 200 V switches off, then on for 10 s, and the voltage is printed twice a second. The meter should show 190–210 V and agree with the printed values within about 5 %.
4. Type `v`, wait for the question and type what the meter shows, in whole volts. This calibrates the voltage measurement, once per board. The clock then prints its 5 V rail, which should be within about 0.2 V of what you measured in step 1.
5. Set the time, for example `s20261224183000`, then type `i`. The clock chip should say `ok`.
6. Type `m` to check the radio. It prints every second: about 100, 200 or 300 ms, and 500 ms once a minute. Type `q` first to see how it is with the 200 V off.
7. Unplug the board and wait until the meter reads below 30 V. Fit R51, the sockets, the K155ID1 and the tubes.
8. Plug it in and type `t`. Each tube shows 0 to 9 in turn, starting on the left. Then the clock runs.

## What the red LED says

It repeats a number of blinks. Dark means all is well.

| Blinks | Meaning | What to do |
| --- | --- | --- |
| 1 | Time not set yet | Wait for the radio, or set it with `s` |
| 2 | 200 V too low | It tries three times, 10 s apart. Then check the supply |
| 3 | 200 V went above 235 V | It stays off, even after unplugging. Follow [After an over-voltage](#after-an-over-voltage) |
| 4 | Still over 60 V, 5 s after switching off | Unplug the board. Check Q1 and U2 |
| 5 | Clock chip doesn't keep time | The clock runs on, but forgets the time without power |
| 6 | 5 V rail dropped too low | It tries three times, 10 s apart. Use a stronger USB supply or another cable |

The green LED follows the radio pulses.

### After an over-voltage

The clock remembers this fault, so that a restart or a new plug doesn't switch a broken supply on again.

1. Unplug the board and wait until a meter on TP1 reads below 30 V.
2. Check the feedback parts: R41, R7, R8, R9 and U2 pin 2. If the board was never [calibrated](#first-power-up), check the USB supply too: without calibration, a 5 V rail below about 4.3 V looks like an over-voltage.
3. Plug the board into a computer, open the serial monitor and type `clear`. The 200 V switches on at once, so keep your hands off the board.
4. Type `h` to test it. If the voltage is still too high, it switches off and remembers the fault again.

## Button

- **Short press:** shows the date for 4 s, day then month.
- **Hold for 2 s:** listens to the radio with the tubes off. Another short press ends it.

## Serial commands

| Command | What it does |
| --- | --- |
| `i` | Status |
| `h` | 200 V test, 10 s, tubes dark |
| `t` | Tube test |
| `m` | Radio signal, second by second, for 2 minutes |
| `q` | Listen to the radio with the tubes off |
| `e` | Cycle all digits now |
| `v` | Calibrate the voltage measurement with a meter on TP1 |
| `clear` | Allow the 200 V again [after an over-voltage](#after-an-over-voltage) |
| `s20261224183000` | Set the UK time: year, month, day, hour, minute, second |
| `?` | List of commands |

## What it does by itself

- **Radio.** With clear reception it sets itself in about a minute. In noise it combines up to 8 minutes, so it takes longer instead of guessing. It needs a clear best answer, matching parity and a weekday that fits the date. If the clock already runs and the radio disagrees by more than 30 s, at least two minutes have to say so.
- **Receiver start.** The receiver is switched off and on at every start. This makes it find the signal in a few seconds instead of minutes.
- **Quiet listening.** The 200 V supply and the tubes may drown the radio signal. While the time isn't set, the tubes go dark after the first digit sweep. They come back once the time is set, after 90 s without a signal, or after 15 minutes at most.
- **Night silence.** If the radio hasn't set the clock for a day, everything that makes noise goes off at 03:01: the 200 V, the tubes, both LEDs and the traffic to the clock chip. It takes about 65 s with a clear signal and up to 10 minutes with a noisy one. Without any signal it stops after 90 s and tries again the next night.
- **Against ghosting.** No tube is on for 0.2 ms between two tubes. The old digit stays selected until its tube is dark, and only then the next digit and the next tube switch on. If you still see faint second digits, raise `DARK_US` in config.h from 202 to 400.
- **Radio-friendly scan.** The tubes scan slightly off 125 Hz. At exactly 125 Hz a harmonic would land on the 60 kHz radio signal.
- **Summer time.** The clock chip runs on UTC, and the hour changes on the right Sunday even without the radio.
- **Digit care.** Digits that are never lit go patchy with time. All digits cycle once at power-up, and for 13 s just before each hour from 00:59 to 05:59. A button press stops it. During the day it never runs.
- **Voltage check.** The 200 V is measured every 0.1 ms and switched off after two readings above 235 V. The measurement is relative to the 5 V rail. Once calibrated, the clock also measures that rail with the chip's own reference and corrects for it. That takes 0.6 ms, about nine times a second.
- **Over-voltage or weak 5 V.** A dropping 5 V rail makes the 200 V look too high. The supply goes off at once in both cases. A calibrated clock then looks again while the capacitors still hold the voltage. If the 200 V was fine, it blinks 6 and tries again after 10 s. Without calibration, every case counts as an over-voltage.
- **Lost measurement.** If the readings stop, the 200 V goes off within about 0.1 s and the board restarts after 2 s.

Brightness (`DARK_US`), limits and times are in [config.h](config.h).

## Testing changes

[test/test.mjs](test/test.mjs) runs the compiled firmware on a simulated board: 46 scenarios with 451 checks, in about a minute and a half. It covers the digit wiring, ghosting, supply faults, a weak 5 V rail, calibration, unplugging, the radio with noise and bursts, the clock chip, clock changes and the button. The supply and radio in it are simple models, so it doesn't replace the steps above.

```
arduino-cli compile --output-dir build -b MiniCore:avr:328:clock=16MHz_external,variant=modelP,BOD=2v7,LTO=Os_flto,bootloader=uart0,eeprom=keep firmware/nixieClock-v4.1
node firmware/nixieClock-v4.1/test/test.mjs build/nixieClock-v4.1.ino.elf
```
