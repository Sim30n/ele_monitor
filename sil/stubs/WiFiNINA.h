#pragma once
#include <Arduino.h>

#define WL_NO_SHIELD 255
#define WL_IDLE_STATUS 0
#define WL_CONNECTED 3
#define WL_DISCONNECTED 6

class WiFiClient {};

class WiFiClass {
 public:
  int status() { return sil::st().wifi_link ? WL_CONNECTED : WL_DISCONNECTED; }
  int begin(const char* ssid, const char*) {
    auto& s = sil::st();
    s.wifi_begins++;
    sil::emit("WIFIBEGIN", "%s", ssid);
    if (s.wifi_begin_fail > 0) {
      s.wifi_begin_fail--;
      return WL_DISCONNECTED;
    }
    s.wifi_link = 1;
    return WL_CONNECTED;
  }
  IPAddress localIP() { return IPAddress(192, 168, 1, 50); }
  const char* SSID() { return "sil-net"; }
  long RSSI() { return -55; }
};
inline WiFiClass WiFi;
