#pragma once
#include <WiFiNINA.h>

#define HTTP_ERROR_TIMED_OUT (-3)

// Mock: each get() consumes the next scripted response (see `http` command).
// With nothing scripted the request times out, like a dead server.
class HttpClient {
 public:
  HttpClient(WiFiClient&, const char*, int) {}
  int get(const char* path) {
    auto& s = sil::st();
    s.requests++;
    sil::emit("REQ", "GET %s", path);
    if (s.http_queue.empty()) {
      s.http_current = {HTTP_ERROR_TIMED_OUT, ""};
    } else {
      s.http_current = s.http_queue.front();
      s.http_queue.pop_front();
    }
    return 0;
  }
  int responseStatusCode() { return sil::st().http_current.first; }
  String responseBody() { return String(sil::st().http_current.second); }
  void stop() {}
};
