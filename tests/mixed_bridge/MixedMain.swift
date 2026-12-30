import Foundation
import Dispatch
import MacOSShimC
import MacOSShimTestC
import SwiftUI
import MixedObjCBridge

private var g_objcPingText = ""

@_cdecl("swift_on_objc_ping")
public func swift_on_objc_ping(_ msg: UnsafePointer<CChar>?) {
    if let msg = msg {
        g_objcPingText = String(cString: msg)
    }
}

private var g_cbSummary = ""
private var g_cbCount: Int32 = 0

private func _onBoardParsed(_ summary: UnsafePointer<CChar>?, _ count: Int32) {
    if let s = summary { g_cbSummary = String(cString: s) }
    g_cbCount = count
}

@main
struct MixedSwiftObjCTest {
    static func main() {
        let brd = CommandLine.arguments.dropFirst().first ?? "tests/fixtures/LED_resistor.brd"
        let rc = brd.withCString { objc_parse_eagle_and_notify($0, _onBoardParsed) }
        assert(rc == 2, "Expected 2 elements from ObjC, got \(rc)")
        assert(g_cbCount == 2 && g_cbSummary.contains("ObjC+GNUstep parsed 2 elements"))
        assert(g_objcPingText == "ObjC->Swift @_cdecl OK")

        DispatchQueue.main.asyncAfter(deadline: .now() + 0.08) {
            guard let win = SwiftUIAppHost._currentWindowHandle() else { fatalError("No window") }
            assert(mac_test_find_label(win, "ObjC->Swift @_cdecl OK") == 1)
            print("[PASS] Round 2 Mixed Swift <-> ObjC GNUstep Foundation single-process contract verified!")
            exit(0)
        }

        _ = SwiftUIAppHost.run(
            VStack(spacing: 8) {
                Text(g_cbSummary).font(.headline)
                Text(g_objcPingText)
            }
        )
    }
}
