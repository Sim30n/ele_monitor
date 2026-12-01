#pragma once
#include <WiFiNINA.h>

struct InternalStorageClass {};
inline InternalStorageClass InternalStorage;

class ArduinoOTAClass {
 public:
  void begin(IPAddress, const char*, const char*, InternalStorageClass&) {
    sil::st().ota_begins++;
    sil::emit("OTABEGIN", "");
  }
  void poll() { sil::st().ota_polls++; }
};
inline ArduinoOTAClass ArduinoOTA;
