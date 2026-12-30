#!/usr/bin/env bash
set -eo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LAB_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
RUNTIME_ROOT="${MACOS_RUNTIME_ROOT:-$HOME/Applications/macos-runtime-cpp}"
GNUSTEP_PREFIX="${GNUSTEP_PREFIX:-$HOME/Applications/gnustep/install}"
FIXTURE_BRD="$SCRIPT_DIR/fixtures/LED_resistor.brd"

export SWIFTLY_HOME_DIR="${SWIFTLY_HOME_DIR:-$HOME/Applications/swift}"
export PATH="$HOME/.local/bin:$PATH"
export QT_QPA_PLATFORM=offscreen

SHIM_INC="$RUNTIME_ROOT/src/macos-runtime-cpp/src"
SHIM_LIB="$RUNTIME_ROOT/src/macos-runtime-cpp/build"
MOD_DIR="$LAB_ROOT/swift_shim/build"
BRIDGE_DIR="$SCRIPT_DIR/mixed_bridge"
OUT_DIR="/tmp/macos_e2e_bin"
mkdir -p "$OUT_DIR"

echo "[1/5] Compiling Swift E2E Suite..."
swiftc -g -parse-as-library \
  -I "$MOD_DIR" -I "$SHIM_INC" \
  -Xcc -fmodule-map-file="$SHIM_INC/module.modulemap" \
  -L "$MOD_DIR" -lSwiftUI -lAppKit -lCocoa \
  -L "$SHIM_LIB" -lMacOSShimQt -lMacOSShimQtTest \
  -Xlinker -rpath -Xlinker "$MOD_DIR" \
  -Xlinker -rpath -Xlinker "$SHIM_LIB" \
  -o "$OUT_DIR/e2e_swift_suite" \
  "$SCRIPT_DIR/e2e_swift_suite.swift"

echo "[2/5] Compiling Objective-C + GNUstep E2E Suite..."
source "$GNUSTEP_PREFIX/share/GNUstep/Makefiles/GNUstep.sh"
clang -g -fobjc-arc -fblocks $(gnustep-config --objc-flags) \
  -I"$GNUSTEP_PREFIX/include" -I"$SHIM_INC" \
  "$SCRIPT_DIR/e2e_objc_suite.m" \
  -L"$GNUSTEP_PREFIX/lib" -lgnustep-base -lobjc \
  -L"$SHIM_LIB" -lMacOSShimQt -lMacOSShimQtTest \
  -Wl,-rpath,"$GNUSTEP_PREFIX/lib" -Wl,-rpath,"$SHIM_LIB" \
  -o "$OUT_DIR/e2e_objc_suite"

echo "[3/5] Compiling Objective-C++ (.mm) + GNUstep E2E Suite..."
clang++ -x objective-c++ -std=c++20 -g -fobjc-arc -fblocks $(gnustep-config --objc-flags) \
  -I"$GNUSTEP_PREFIX/include" -I"$SHIM_INC" \
  "$SCRIPT_DIR/e2e_objcpp_suite.mm" \
  -L"$GNUSTEP_PREFIX/lib" -lgnustep-base -lobjc \
  -L"$SHIM_LIB" -lMacOSShimQt -lMacOSShimQtTest \
  -Wl,-rpath,"$GNUSTEP_PREFIX/lib" -Wl,-rpath,"$SHIM_LIB" \
  -o "$OUT_DIR/e2e_objcpp_suite"

echo "[4/5] Compiling Mixed Swift <-> ObjC GNUstep Suite..."
clang -g -fobjc-arc -fblocks $(gnustep-config --objc-flags) \
  -I"$GNUSTEP_PREFIX/include" -I"$BRIDGE_DIR" \
  -c "$BRIDGE_DIR/MixedObjCBridge.m" -o "$OUT_DIR/MixedObjCBridge.o"
swiftc -g -parse-as-library \
  -I "$MOD_DIR" -I "$SHIM_INC" -I "$BRIDGE_DIR" \
  -Xcc -fmodule-map-file="$SHIM_INC/module.modulemap" \
  -Xcc -fmodule-map-file="$BRIDGE_DIR/module.modulemap" \
  "$OUT_DIR/MixedObjCBridge.o" "$BRIDGE_DIR/MixedMain.swift" \
  -L "$MOD_DIR" -lSwiftUI -lAppKit -lCocoa \
  -L "$SHIM_LIB" -lMacOSShimQt -lMacOSShimQtTest \
  -L "$GNUSTEP_PREFIX/lib" -lgnustep-base -lobjc \
  -Xlinker -rpath -Xlinker "$MOD_DIR" \
  -Xlinker -rpath -Xlinker "$SHIM_LIB" \
  -Xlinker -rpath -Xlinker "$GNUSTEP_PREFIX/lib" \
  -o "$OUT_DIR/mixed_swift_objc"

echo "[5/5] Running all headless E2E suites..."
timeout 20s "$OUT_DIR/e2e_swift_suite"
timeout 20s "$OUT_DIR/e2e_objc_suite" "$FIXTURE_BRD"
timeout 20s "$OUT_DIR/e2e_objcpp_suite"
timeout 20s "$OUT_DIR/mixed_swift_objc" "$FIXTURE_BRD"
echo "[OK] ALL 4 E2E SUITES PASSED"
