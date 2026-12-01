CXX      ?= g++
BUILD    := build
CXXFLAGS := -std=c++17 -O1 -g -Wall -Wno-unused-variable \
            -DARDUINO=10819 -DARDUINOJSON_ENABLE_ARDUINO_STRING=1 \
            -Istubs -I.deps/ArduinoJson/src
ROOT     := ..

all: $(BUILD)/pulse_sensor $(BUILD)/display

.deps/ArduinoJson/src/ArduinoJson.h:
	./fetch_deps.sh

$(BUILD)/pulse_sensor: harness/pulse_sensor_main.cpp harness/runner.h \
    $(ROOT)/pulse_sensor/pulse_sensor/pulse_sensor.ino $(wildcard stubs/*.h)
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -x c++ $< -o $@

$(BUILD)/display: harness/display_main.cpp harness/runner.h \
    $(ROOT)/ele_monitor2.ino $(wildcard stubs/*.h) .deps/ArduinoJson/src/ArduinoJson.h
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -x c++ $< -o $@

test: all
	python3 -m pytest tests -q

clean:
	rm -rf $(BUILD)

.PHONY: all test clean
