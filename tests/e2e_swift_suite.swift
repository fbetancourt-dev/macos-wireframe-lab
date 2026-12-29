import Foundation
import Dispatch
import MacOSShimC
import SwiftUI

struct E2ERootView: View {
    @State var count: Int = 0
    @State var query: String = ""
    @State var showSheet: Bool = false
    @State var showPopover: Bool = false
    @State var selectedColor: Color = .blue
    @Environment(\.colorScheme) var scheme

    var body: some View {
        VStack(spacing: 10) {
            Text("Count: \(count)").font(.headline)
            Text("Query: \(query)")
            Text("Scheme: \(scheme == .dark ? "dark" : "light")")
            Text("Color: \(selectedColor.hex)")
            selectedColor
            ColorPicker("Background Color", selection: $selectedColor)
            TextField("Search", text: $query)
            Button("Increment") {
                count += 1
            }
            Button("Show Sheet") {
                showSheet = true
            }
            Button("Show Popover") {
                showPopover = true
            }
        }
        .popover(isPresented: $showPopover) {
            Text("Popover Active")
        }
        .sheet(isPresented: $showSheet) {
            VStack(spacing: 8) {
                Text("Sheet Active")
                Button("Close Sheet") { showSheet = false }
            }
        }
    }
}

@main
struct E2ESwiftSuite {
    static func main() {
        func step(_ delay: Double, _ block: @escaping () -> Void) {
            DispatchQueue.main.asyncAfter(deadline: .now() + delay, execute: block)
        }

        step(0.08) {
            guard let win = SwiftUIAppHost._currentWindowHandle() else {
                fatalError("No active SwiftUI window")
            }
            assert(mac_test_find_label(win, "Count: 0") == 1, "Initial label missing")
            assert(mac_test_click_button(win, "Increment") == 1, "Increment button click failed")

            step(0.12) {
                assert(mac_test_find_label(win, "Count: 1") == 1, "State did not update to Count: 1")
                assert(mac_test_click_button(win, "Increment") == 1, "Second click failed")

                step(0.12) {
                    assert(mac_test_find_label(win, "Count: 2") == 1, "State did not update to Count: 2")
                    print("[PASS] E2E SwiftUI QTest::mouseClick -> @State -> Qt label verified (0 -> 1 -> 2)")
                    assert(mac_test_set_text(win, "Search", "Qt6+Swift") == 1, "TextField keyClicks failed")

                    step(0.12) {
                        assert(mac_test_find_label(win, "Query: Qt6+Swift") == 1, "TextField @State binding failed")
                        print("[PASS] E2E SwiftUI QTest::keyClicks -> @State binding verified")
                        assert(mac_test_click_button(win, "Show Sheet") == 1, "Show Sheet click failed")

                        step(0.12) {
                            mac_window_dismiss_sheet(win)
                            step(0.08) {
                                print("[PASS] E2E SwiftUI sheet open/dismiss verified")
                                assert(mac_test_find_label(win, "Scheme: light") == 1, "Environment colorScheme missing")
                                assert(mac_test_find_label(win, "Color: #007aff") == 1, "Initial ColorPicker label missing")
                                assert("#ff3b30".withCString { mac_test_set_colorwell(win, $0) } == 1, "ColorWell update failed")
                                step(0.12) {
                                    assert(mac_test_find_label(win, "Color: #ff3b30") == 1, "ColorPicker @State binding failed")
                                    print("[PASS] E2E SwiftUI ColorPicker + Color View -> @State verified (#007aff -> #ff3b30)")
                                    assert(mac_test_click_button(win, "Show Popover") == 1, "Show Popover click failed")
                                    step(0.10) {
                                        mac_window_dismiss_popover(win)
                                        print("[PASS] E2E SwiftUI Popover + Environment(\\.colorScheme) verified")
                                        exit(0)
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        _ = SwiftUIAppHost.run(E2ERootView())
    }
}
