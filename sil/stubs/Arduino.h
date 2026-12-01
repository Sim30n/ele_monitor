// Minimal host-side Arduino core for SIL tests. Header-only (C++17 inline vars).
#pragma once
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <cstdarg>
#include <string>
#include <deque>
#include <utility>

typedef uint8_t byte;
typedef bool boolean;

#define HIGH 0x1
#define LOW 0x0
#define INPUT 0x0
#define OUTPUT 0x1
#define A0 14

class __FlashStringHelper;
class Print;
class Printable {
 public:
  virtual ~Printable() {}
  virtual size_t printTo(Print& p) const = 0;
};

// ---------------------------------------------------------------- sim state
namespace sil {

struct State {
  unsigned long now = 0;           // fake millis()
  int ldr = 0;                     // value returned by analogRead()
  int pin[64] = {0};               // last digitalWrite() value per pin
  // WiFi / HTTP mock
  int wifi_link = 1;               // WiFi.status() == WL_CONNECTED when 1
  int wifi_begin_fail = 0;         // next N WiFi.begin() calls fail
  int wifi_begins = 0;
  int ota_begins = 0;
  int ota_polls = 0;
  int requests = 0;
  std::deque<std::pair<int, std::string>> http_queue;
  std::pair<int, std::string> http_current{0, ""};
};

inline State& st() {
  static State s;
  return s;
}

// One event per line on stdout: TAG|millis|payload
inline void emit(const char* tag, const char* fmt, ...) {
  char buf[512];
  va_list ap;
  va_start(ap, fmt);
  vsnprintf(buf, sizeof(buf), fmt, ap);
  va_end(ap);
  printf("%s|%lu|%s\n", tag, st().now, buf);
}

}  // namespace sil

// -------------------------------------------------------------- Arduino API
inline unsigned long millis() { return sil::st().now; }
inline void delay(unsigned long ms) { sil::st().now += ms; }
inline int analogRead(int) { return sil::st().ldr; }
inline void pinMode(int, int) {}
inline void digitalWrite(int p, int v) {
  sil::st().pin[p] = v;
  sil::emit("PIN", "%d|%d", p, v);
}

// ------------------------------------------------------------------- String
class String {
 public:
  String() {}
  String(const char* c) : s_(c ? c : "") {}
  String(const std::string& s) : s_(s) {}
  const char* c_str() const { return s_.c_str(); }
  unsigned int length() const { return (unsigned int)s_.size(); }
  unsigned char concat(const char* c, unsigned int n) { s_.append(c, n); return 1; }
  unsigned char concat(const char* c) { s_ += c; return 1; }
  unsigned char reserve(unsigned int n) { s_.reserve(n); return 1; }
  char operator[](unsigned i) const { return s_[i]; }
  bool operator==(const String& o) const { return s_ == o.s_; }
 private:
  std::string s_;
};

// ---------------------------------------------------------------- IPAddress
class IPAddress {
 public:
  IPAddress() {}
  IPAddress(uint8_t a, uint8_t b, uint8_t c, uint8_t d) { o[0]=a; o[1]=b; o[2]=c; o[3]=d; }
  std::string str() const {
    char b[32];
    snprintf(b, sizeof(b), "%u.%u.%u.%u", o[0], o[1], o[2], o[3]);
    return b;
  }
  uint8_t o[4] = {0, 0, 0, 0};
};

// -------------------------------------------------------------------- Print
class Print {
 public:
  virtual ~Print() {}
  virtual size_t write(uint8_t c) = 0;
  size_t write(const uint8_t* b, size_t n) { size_t k = 0; while (n--) k += write(*b++); return k; }
  size_t write(const char* s) { size_t n = 0; while (s && *s) n += write((uint8_t)*s++); return n; }

  size_t print(const char* s) { return write(s); }
  size_t print(const String& s) { return write(s.c_str()); }
  size_t print(const __FlashStringHelper* s) { return write((const char*)s); }
  size_t print(char c) { return write((uint8_t)c); }
  size_t print(int v) { return fmt("%d", v); }
  size_t print(unsigned int v) { return fmt("%u", v); }
  size_t print(long v) { return fmt("%ld", v); }
  size_t print(unsigned long v) { return fmt("%lu", v); }
  size_t print(double v, int digits = 2) { return fmt("%.*f", digits, v); }
  size_t print(const IPAddress& ip) { return write(ip.str().c_str()); }

  template <typename T> size_t println(const T& v) { size_t n = print(v); return n + println(); }
  size_t println(double v, int digits) { size_t n = print(v, digits); return n + println(); }
  size_t println() { return write("\r\n"); }

 private:
  template <typename... A> size_t fmt(const char* f, A... a) {
    char b[64];
    snprintf(b, sizeof(b), f, a...);
    return write(b);
  }
};

// Only referenced by ArduinoJson's (unused here) Stream adapters.
class Stream : public Print {
 public:
  virtual int available() { return 0; }
  virtual int read() { return -1; }
  virtual int peek() { return -1; }
  size_t readBytes(char*, size_t) { return 0; }
};

// ------------------------------------------------------------------- Serial
class SerialClass : public Print {
 public:
  void begin(unsigned long) {}
  size_t write(uint8_t c) override {
    if (c == '\n') {
      if (!line_.empty() && line_.back() == '\r') line_.pop_back();
      sil::emit("SERIAL", "%s", line_.c_str());
      line_.clear();
    } else {
      line_ += (char)c;
    }
    return 1;
  }
 private:
  std::string line_;
};
inline SerialClass Serial;

// ------------------------------------------------- PROGMEM (flat on SAMD)
#define PROGMEM
#define PSTR(s) (s)
#define F(s) ((const __FlashStringHelper*)(s))
#define pgm_read_byte(p) (*(const uint8_t*)(p))
#define pgm_read_word(p) (*(const uint16_t*)(p))
#define pgm_read_dword(p) (*(const uint32_t*)(p))
#define pgm_read_float(p) (*(const float*)(p))
#define pgm_read_ptr(p) (*(void* const*)(p))
#define strlen_P strlen
#define strncmp_P strncmp
#define strcmp_P strcmp
#define strcasecmp_P strcasecmp
#define strncasecmp_P strncasecmp
#define memcpy_P memcpy
#define strncpy_P strncpy
