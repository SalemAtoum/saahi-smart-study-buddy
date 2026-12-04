# Hardware Reference

This document summarizes the components and connections described in the SAAHI project report and presentation. It is a transcription of the supplied project documentation, not an independent hardware verification.

## Main controller and inputs

| Component | Documented model / detail | Documented connection / role |
|---|---|---|
| Microcontroller | ESP32-S3 WROOM (Freenove development board) | Main embedded controller |
| Camera | OV2640 | Camera connected to the ESP32-S3; the report describes JPEG frames streamed to the Python host |
| PIR sensor | HC-SR501 | GPIO 3; detects movement / presence |
| Light sensor | LDR module with LM393 | GPIO 14 analog input; ADC range 0-4095 |
| User buttons | 3 push buttons | GPIO 19 START, GPIO 20 SKIP, GPIO 21 BREAK; INPUT_PULLUP and 200 ms debounce |

## Outputs

| Component | Documented connection / behavior |
|---|---|
| Green LED | GPIO 46; indicates normal/focused state or break mode |
| Yellow LED | GPIO 2; early warning |
| Red LED | GPIO 1; behavioral alert |
| White LED | GPIO 45; low-light alert |
| Active buzzer | GPIO 41; 2000 Hz, 300 ms pulse every 1500 ms during alert |
| LCD | 16x2 with I2C adapter, address `0x27` |
| OLED | 0.96-inch SSD1306, 128x64, I2C address `0x3C` |
| I2C | SDA GPIO 47, SCL GPIO 48 |

## Operating modes described in the presentation

- `IDLE` - waits for START; LEDs off.
- `STUDYING` - active sensor monitoring, camera analysis, session timer and alerts.
- `SKIPPING` - suppress alerts for 10 seconds after SKIP.
- `ON_BREAK` - 30-second rest mode; camera paused and green LED on.

## Documented alert thresholds

| Input | Warning | Alert |
|---|---|---|
| PIR | 15 seconds without motion | 20 seconds without motion |
| LDR | ADC reading above 2600 | ADC reading above 2800 |
| Eye state | Drowsy / closed state | Eye closure or no face according to the documented state logic |

The report and presentation do not express every threshold identically. For example, the presentation mentions eye closure with `EAR < 0.25` sustained for at least 2 seconds and no face after 20 seconds. The current Python host has its own threshold implementation; see `IMPLEMENTATION_STATUS.md`.

## Integration caveat

The supplied ZIP does not include the ESP32 Arduino sketch (`study_buddy.ino`), `board_config.h`, or other firmware sources. Consequently, the pin map and hardware behavior above cannot be verified or rebuilt from the code files included here. Confirm each pin against the exact Freenove ESP32-S3 board revision and the actual wiring before powering the circuit.
