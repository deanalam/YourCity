#!/bin/sh
# Rebuild the web version. Needs Godot 4.7.1 (set GODOT) with its web export files.
set -e; cd "$(dirname "$0")/godot"; mkdir -p build ../../engine
"$GODOT" --headless --path . --import >/dev/null 2>&1 || true
"$GODOT" --headless --path . --export-release Web build/index.html
cp build/index.js ../../engine/city.js
cp build/index.audio.worklet.js ../../engine/city.audio.worklet.js; cp build/index.audio.position.worklet.js ../../engine/city.audio.position.worklet.js
gzip -9 -n -c build/index.wasm > ../../engine/city-wasm.bin; gzip -9 -n -c build/index.pck > ../../engine/city-pck.bin
printf 'window.CITY_SIZE={wasm:%s,pck:%s};\n' "$(wc -c < ../../engine/city-wasm.bin)" "$(wc -c < ../../engine/city-pck.bin)" >> ../../engine/city.js
