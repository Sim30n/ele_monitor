# SIL (software-in-the-loop) tests

Runs the **unchanged** firmware sketches on the host. `sil/stubs/` replaces the
Arduino core, WiFiNINA, ArduinoHttpClient, ArduinoOTA and the LCD with host
models; the real ArduinoJson (pinned in `fetch_deps.sh`) is used as-is.
Each sketch is compiled into a small executable driven by a command script
(fake `millis()`, scripted LDR value, scripted HTTP responses). pytest builds
the scenarios and asserts on serial output, LCD rows, LED pins and timing.

```bash
make -C sil test          # build harnesses + run pytest (needs g++, git, pytest)
python3 -m pytest sil/tests -k pulse
```

| Harness | Sketch | Inputs | Outputs checked |
|---|---|---|---|
| `build/pulse_sensor` | `pulse_sensor/pulse_sensor/pulse_sensor.ino` | LDR value over time | serial CSV, timing |
| `build/display` | `ele_monitor2.ino` | HTTP responses, WiFi state | LCD rows, LEDs 3/4/5, requests, reconnects |

Notes
- Tests tagged "Characterisation" pin down current behaviour; update them
  deliberately if you change that behaviour.
- The Arduino builder auto-generates prototypes; `harness/display_main.cpp`
  declares `printWifiStatus()` by hand. Add a prototype there if a new sketch
  function is used before it is defined.
- The host `unsigned long` is 64-bit (32-bit on SAMD), so `millis()` rollover
  is not covered.
