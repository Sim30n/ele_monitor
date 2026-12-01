#!/bin/bash
# Fetch the real ArduinoJson library (pinned to the 6.x API the sketch uses).
set -euo pipefail
cd "$(dirname "$0")"
TAG=v6.21.5
if [ ! -f .deps/ArduinoJson/src/ArduinoJson.h ]; then
  mkdir -p .deps
  git clone -q --depth 1 --branch "$TAG" https://github.com/bblanchon/ArduinoJson.git .deps/ArduinoJson
fi
