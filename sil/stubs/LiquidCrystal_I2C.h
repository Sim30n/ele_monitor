#pragma once
#include <Arduino.h>

// 16x2 character LCD model: writes are clipped at the end of the row,
// like text beyond the visible DDRAM columns.
class LiquidCrystal_I2C : public Print {
 public:
  LiquidCrystal_I2C(uint8_t, uint8_t cols, uint8_t rows) : cols_(cols), rows_(rows) { clear(); }
  void init() {}
  void backlight() {}
  void clear() {
    for (int r = 0; r < 2; r++) { row_[r] = std::string(16, ' '); }
    c_ = r_ = 0;
  }
  void setCursor(uint8_t c, uint8_t r) { c_ = c; r_ = r; }
  size_t write(uint8_t ch) override {
    if (r_ < rows_ && c_ < cols_) row_[r_][c_] = (char)ch;
    c_++;
    return 1;
  }
  const std::string& row(int r) const { return row_[r]; }
 private:
  uint8_t cols_, rows_, c_ = 0, r_ = 0;
  std::string row_[2];
};
