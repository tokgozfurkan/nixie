# Flashing the signal board

The signal board has no ISP header, no UART header and no auto-reset circuit.
Flash it with an Arduino Nano running the `ArduinoISP` example sketch.

## The chip is an ATmega328P

Despite what `hardware/archive/v1/signal/ordered/BOM_Signal_Stage__20240629.csv` and the header comment in
`firmware/nixieClock/nixieClock.ino` say, the fitted part is a plain
**ATmega328P** (signature `1E 95 0F`), not a 328PB (`1E 95 16`).

Confirmed 2026-08-29: the 328PB variant fails avrdude's signature check, 328P
uploads cleanly. Nothing in the firmware requires the PB.

## Wiring

Target pins are TQFP-32 physical numbers. MOSI/MISO/SCK can be tapped at the
16-pin tube header; RESET has to be found separately.

| Nano | Target        | Pin      |
|------|---------------|----------|
| D13  | SCK  (PB5)    | 17       |
| D12  | MISO (PB4)    | 16       |
| D11  | MOSI (PB3)    | 15       |
| D10  | RESET (PC6)   | 29       |
| 5V   | VCC           | 4, 6     |
| GND  | GND           | 3, 5, 21 |

Note D10 goes to the target's RESET, not to the Nano's own RESET.

## The 10 uF capacitor

Sits between the **Nano's** RESET and GND (+ leg to RESET). It defeats the
Nano's auto-reset so the IDE opening the port can't restart the programmer
mid-session.

- **Removed** while uploading `ArduinoISP` onto the Nano
- **Fitted** while the Nano programs the target

Getting it backwards produces `not in sync` in both directions.

## Arduino IDE settings

MiniCore must be installed. File -> Preferences -> Additional boards manager
URLs:

```
https://mcudude.github.io/MiniCore/package_MCUdude_MiniCore_index.json
```

Then Tools -> Board -> Boards Manager -> "MiniCore by MCUdude" -> Install.

| Setting    | Value             |
|------------|-------------------|
| Board      | ATmega328         |
| Variant    | **328P**          |
| Clock      | External 16 MHz   |
| Programmer | Arduino as ISP    |
| Port       | the Nano's COM port |

Bootloader, BOD, EEPROM and Compiler LTO can stay at their defaults — they only
take effect when burning a bootloader.

Upload with **Sketch -> Upload Using Programmer** (Ctrl+Shift+U).

## Library

`DS3231` by **Andrew Wickert** (NorthernWidget), v1.2.0. Several unrelated
libraries share the name; RTClib and the others compile against a different API.
`Wire` is built in.

## Errors and what they mean

| Message | Cause |
|---|---|
| `programmer urclock ... not in sync` | Used plain Upload instead of Upload Using Programmer |
| `not in sync` when flashing the Nano | 10 uF cap still fitted, or wrong Processor variant for that Nano |
| `no upload port provided` | Tools -> Port not set (Arduino-as-ISP still needs the Nano's port) |
| `expected signature for ATmega328PB is 1E 95 16` | Variant set to 328PB; switch to 328P |
| `Device signature = 0x000000` / `0xffffff` | Wiring or power fault on the ISP link, not a variant problem |
| `Warning: no eeprom data found` | Harmless — the sketch defines no EEPROM contents |

Do not use avrdude's `-F`, and do not Burn Bootloader; the fuses are already
correct (the 16 MHz crystal is confirmed working).
