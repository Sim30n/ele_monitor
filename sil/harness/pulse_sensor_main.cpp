#include <Arduino.h>
#include "runner.h"
#include "../../pulse_sensor/pulse_sensor/pulse_sensor.ino"

int main() { return sil::run(setup, loop, nullptr); }
