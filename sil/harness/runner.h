// Command-driven SIL runner. Reads commands from stdin, drives the sketch's
// setup()/loop() against the fake clock and prints events to stdout.
//
//   setup            call the sketch's setup()
//   run <ms>         advance the clock 1 ms at a time, calling loop() each ms
//   until <ms>       like run, but stop once the fake clock reaches <ms>
//                    (the sketch's own delay() calls also advance the clock)
//   ldr <n>          value analogRead() returns from now on
//   http <code> <b>  queue an HTTP response (body is the rest of the line)
//   wifi_link <0|1>  WiFi.status() connected / disconnected
//   wifi_fail <n>    next n WiFi.begin() calls fail
//   dump             print final LCD rows and pin levels
#pragma once
#include <Arduino.h>
#include <LiquidCrystal_I2C.h>
#include <iostream>
#include <sstream>

namespace sil {

inline int run(void (*setup_fn)(), void (*loop_fn)(), const LiquidCrystal_I2C* lcd) {
  std::string line;
  while (std::getline(std::cin, line)) {
    std::istringstream in(line);
    std::string cmd;
    in >> cmd;
    auto& s = st();
    if (cmd.empty() || cmd[0] == '#') continue;
    if (cmd == "setup") {
      setup_fn();
    } else if (cmd == "run") {
      unsigned long ms;
      in >> ms;
      for (unsigned long i = 0; i < ms; i++) {
        s.now++;
        loop_fn();
      }
    } else if (cmd == "until") {
      unsigned long target;
      in >> target;
      while (s.now < target) {
        s.now++;
        loop_fn();
      }
    } else if (cmd == "ldr") {
      in >> s.ldr;
    } else if (cmd == "http") {
      int code;
      in >> code;
      std::string body;
      std::getline(in >> std::ws, body);
      s.http_queue.push_back({code, body});
    } else if (cmd == "wifi_link") {
      in >> s.wifi_link;
    } else if (cmd == "wifi_fail") {
      in >> s.wifi_begin_fail;
    } else if (cmd == "dump") {
      if (lcd) {
        emit("LCD", "0|%s", lcd->row(0).c_str());
        emit("LCD", "1|%s", lcd->row(1).c_str());
      }
      for (int p : {3, 4, 5}) emit("LEVEL", "%d|%d", p, s.pin[p]);
      emit("COUNT", "requests|%d", s.requests);
      emit("COUNT", "wifi_begins|%d", s.wifi_begins);
      emit("COUNT", "ota_begins|%d", s.ota_begins);
    } else {
      fprintf(stderr, "unknown command: %s\n", line.c_str());
      return 2;
    }
  }
  fflush(stdout);
  return 0;
}

}  // namespace sil
