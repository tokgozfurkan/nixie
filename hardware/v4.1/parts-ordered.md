# Parts ordered for v4.1

What was bought in December 2026, and where each part goes. The orders cover **two finished boards**.
Match the number on the bag with the first column.

| Order | Date | What arrives |
| --- | --- | --- |
| JLCPCB | 22 December 2026 | 5 boards: 2 with the small parts already fitted, 3 bare |
| LCSC | 23 December 2026 | 6 kinds of part, one bag each |
| AliExpress | 23 December 2026 | 5 orders, which may come separately |

## Loose parts to solder by hand

"Back" is the side away from the tubes. The [README](README.md#assembly-and-checks) has the soldering order.

| Label on the bag | What it is | Goes to | Side | Per board | Ordered | Left over |
| --- | --- | --- | --- | --- | --- | --- |
| LCSC **C84681**, CH340C | USB-to-serial chip | U1 | Back | 1 | 2 | 0 |
| LCSC **C32713014**, TYPE-C 16P LTH15.0 | USB-C socket, 15 mm tall | J1 | Back | 1 | 2 | 0 |
| LCSC **C126818**, 1206L110THYR | Resettable fuse, 1.1 A | F1 | Back | 1 | 10 | 8 |
| LCSC **C32713283**, PZ2.54-2x3P | 2 × 3 pin header for programming | J2 | Back | 1 | 10 | 8 |
| LCSC **C385827**, S108520017 | 6-way lead, 300 mm, for the radio receiver | J3 | Tube side | 1 | 2 | 0 |
| LCSC **C42431808**, PH2.54-1X4P | 1 × 4 pin header, only if the receiver lead should unplug | J3 | Tube side | 0 or 1 | 20 | 18 or more |
| AliExpress, **EECS0HD224H** | Supercapacitor, 0.22 F 5.5 V, keeps the time when unplugged | C21 | Back | 1 | 5 | 3 |
| AliExpress, **DIP-16 socket** | Socket for the K155ID1 | U5 | Tube side | 1 | 10 | 8 |

- **No spares** of U1, J1 or the receiver lead. Take extra care with J1, the hardest one to solder.
- **C21:** check that the pins are 10 mm apart and that + and − are the right way round before soldering.
- **Receiver lead:** cut off one of the two plugs. Only four of the six wires are used. The connections are under
  [Firmware connections](README.md#firmware-connections).

## Tools and case parts

All from AliExpress.

| Item | Used for | Per clock | Ordered |
| --- | --- | --- | --- |
| USBasp programmer with 10-to-6-pin adapter | Programming the ATmega328P through J2 | One for all | 1 set |
| Brass M3 × 6 mm screws | Holding the board on its standoffs | 4 | 20 |
| Black rubber feet, 15 × 12 × 8 mm | Under the case | 4 | 8 |

**Not in these orders:** M3 standoffs, threaded inserts, grub screws, and the wood screws for the case. They wait for the
v4.1 case design. The [v3 list](../archive/v3/case/README.md) is a starting point.

## From your own stock

These were not ordered. The quantities are what two boards need. **Count them before starting**, because the stock
has not been checked.

| Part | What it is | Goes to | Side | Per board | For two |
| --- | --- | --- | --- | --- | --- |
| IN-12A | Nixie tube | N1–N4 | Tube side | 4 | 8 |
| 1 mm pin sockets | Tube contacts, 11 per tube (leave the decimal point hole empty) | N1–N4 | Tube side | 44 | 88 |
| K155ID1 | Tube driver chip, plugs into the DIP-16 socket | U5 | Tube side | 1 | 2 |
| LT3757 | 200 V supply controller | U2 | Tube side | 1 | 2 |
| Coilcraft DA2032-AL | Transformer | T1 | Back | 1 | 2 |
| IRLR3110Z | Power transistor | Q1 | Tube side | 1 | 2 |
| FM31X224K251EEG | Capacitor, 220 nF 250 V, 1206 | C9, C10 | Tube side | 2 | 4 |
| CR-06JL7----0R | 0 Ω link, 1206, connects 200 V to the display. **Fit after the 200 V test** | R51 | Tube side | 1 | 2 |
| ATmega328P-AU | Microcontroller | U3 | Tube side | 1 | 2 |
| 16 MHz crystal, HC-49 | Microcontroller clock | Y1 | Tube side | 1 | 2 |
| Canaduino V3 | 60 kHz radio receiver with antenna | On the J3 lead | Off the board | 1 | 2 |

## Already fitted by JLCPCB

These 93 parts per board are soldered on the two assembled boards. They won't arrive as loose parts. Use this list to
check or replace a part, or to fill one of the three bare boards.

| Reference | Value | What it is | Size | Per board | Part number |
| --- | --- | --- | --- | --- | --- |
| C1–C3, C5, C16, C20, C23, C26, C28 | 100 nF | Capacitor | 0603 | 9 | C14663 |
| C6 | 22 nF | Capacitor | 0805 | 1 | C1729 |
| C7 | 100 pF | Capacitor | 0805 | 1 | C1790 |
| C8 | 4.7 nF | Capacitor | 0805 | 1 | C1744 |
| C11–C13, C22 | 22 µF | Capacitor | 1206 | 4 | C12891 |
| C15 | 100 nF | Capacitor | 0402 | 1 | C1525 |
| C18, C19, C29 | 22 pF | Capacitor | 0603 | 3 | C1653 |
| C24 | 1 nF, 2 kV | Capacitor | 1206 | 1 | C9196 |
| C25 | 10 µF | Capacitor | 0805 | 1 | C15850 |
| C27 | 10 nF | Capacitor | 0603 | 1 | C57112 |
| R1, R2 | 5.1 kΩ | Resistor | 0603 | 2 | C23186 |
| R3, R25–R28 | 100 kΩ | Resistor | 1206 | 5 | C17900 |
| R4, R13, R17, R19, R50 | 1 kΩ | Resistor | 0603 | 5 | C21190 |
| R5, R9, R29–R36 | 10 kΩ | Resistor | 1206 | 10 | C17902 |
| R6 | 130 kΩ | Resistor | 0603 | 1 | C22795 |
| R7, R41 | 510 kΩ | Resistor | 0805 | 2 | C17733 |
| R8 | 220 kΩ | Resistor | 0603 | 1 | C22961 |
| R10, R14 | 100 mΩ | Resistor | 1206 | 2 | C25334 |
| R11, R42 | 22 Ω | Resistor | 1206 | 2 | C17958 |
| R12 | 10 kΩ | Resistor | 0603 | 1 | C25804 |
| R15, R16 | 4.7 kΩ | Resistor | 0603 | 2 | C23162 |
| R18 | 100 Ω | Resistor | 1206 | 1 | C17901 |
| R20 | 100 kΩ | Resistor | 0603 | 1 | C25803 |
| R21–R24, R37–R40 | 4.7 kΩ | Resistor | 1206 | 8 | C17936 |
| R43–R46, R52–R55 | 470 kΩ | Resistor | 0805 | 8 | C17709 |
| R47, R48 | 1 MΩ | Resistor | 0805 | 2 | C17514 |
| R49 | 22 kΩ | Resistor | 0603 | 1 | C31850 |
| D1 | SMBJ6.5CA | Surge protector, 5 V input | SMB | 1 | C7420377 |
| D2 | ES2JF | Fast diode, 200 V output | SMAF | 1 | C7420342 |
| D3 | KT-0603R | Red LED, status | 0603 | 1 | C2286 |
| D4 | 1N4148W | Small diode, RTC backup supply | SOD-123 | 1 | C81598 |
| D5 | KT-0805G | Green LED, radio signal | 0805 | 1 | C2297 |
| Q2–Q5 | MMBTA42 | NPN transistor, tube switching | SOT-23 | 4 | C20069138 |
| Q6–Q9 | MMBTA92 | PNP transistor, tube switching | SOT-23 | 4 | C20069146 |
| U4 | PCF8563T | Real-time clock chip | SOIC-8 | 1 | C7440 |
| Y2 | 32.768 kHz | Clock crystal | 3.2 × 1.5 mm | 1 | C32346 |
| SW1 | TS-1088 | Push button | 4 × 3 mm | 1 | C720477 |

The full design BOM, with footprints and manufacturer part numbers, is [bom-v4.1.csv](bom-v4.1.csv).
