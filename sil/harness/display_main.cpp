#include <Arduino.h>
#include "runner.h"
void printWifiStatus();  // Arduino builder auto-generates this prototype
#include "../../ele_monitor2.ino"

int main() { return sil::run(setup, loop, &lcd); }
