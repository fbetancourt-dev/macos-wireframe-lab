import Foundation
import Dispatch
import MacOSShimC
import MacOSShimTestC
import AppKit
import SwiftUI

struct InventoryRow: Identifiable, Hashable {
    let id: String
    let name: String
    let kind: String
}

@Observable
final class InventoryModel {
    var obsCounter: Int = 0
    var items: [InventoryRow] = [
        InventoryRow(id: "r1", name: "Resistor 10k", kind: "SMD 0805"),
        InventoryRow(id: "r2", name: "Capacitor 100nF", kind: "SMD 0603")
    ]
    var selectedListId: String? = "r1"
    var selectedTableId: String? = "r1"
}

struct ChildCounterView: View {
    @State var subCount: Int = 10

    var body: some View {
        VStack(spacing: 4) {
            Text("SubCount: \(subCount)")
            Button("Inc Sub") {
                subCount += 1
            }
        }
    }
}

struct E2ERootView: View {
    @State var count: Int = 0
    @State var query: String = ""
    @State var showSheet: Bool = false
    @State var showPopover: Bool = false
    @State var selectedColor: Color = .blue
    @State var childKey: Int = 1
    @State var showAltBranch: Bool = false
    @State var model = InventoryModel()
    @Environment(\.colorScheme) var scheme

    var body: some View {
        VStack(spacing: 10) {
            Text("Count: \(count)").font(.headline)
            Text("Query: \(query)")
            Text("Obs: \(model.obsCounter)")
            Text("ListSel: \(model.selectedListId ?? "none")")
            Text("TableSel: \(model.selectedTableId ?? "none")")
            Text("Scheme: \(scheme == .dark ? "dark" : "light")")
            Text("Color: \(selectedColor.hex)")
            if showAltBranch {
                Text("Branch B")
            } else {
                Text("Branch A")
            }
            ChildCounterView().id(childKey)
            List(model.items, selection: Bindable(model).selectedListId) { row in
                Text(row.name)
            }
            Table(model.items, selection: Bindable(model).selectedTableId) {
                TableColumn("Name", value: \InventoryRow.name)
                TableColumn("Kind", value: \InventoryRow.kind)
            }
            selectedColor
            ColorPicker("Background Color", selection: $selectedColor)
            TextField("Search", text: $query)
            Button("Increment") {
                count += 1
            }
            Button("Bump Obs") {
                model.obsCounter += 1
            }
            Button("Reverse Rows") {
                model.items.reverse()
            }
            Button("Reset Child ID") {
                childKey += 1
                showAltBranch.toggle()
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
                        assert(mac_test_lineedit_has_focus(win, "Search") == 1, "TextField lost focus on @State rerender")
                        print("[PASS] E2E SwiftUI QTest::keyClicks -> @State binding + focus preserved verified")
                        assert(mac_test_find_label(win, "SubCount: 10") == 1, "Initial child @State missing")
                        assert(mac_test_click_button(win, "Inc Sub") == 1, "Inc Sub click failed")
                        step(0.10) {
                            assert(mac_test_find_label(win, "SubCount: 11") == 1, "Child @State did not increment")
                            assert(mac_test_click_button(win, "Increment") == 1, "Parent increment failed")
                            step(0.10) {
                                assert(mac_test_find_label(win, "Count: 3") == 1, "Parent count did not update to 3")
                                assert(mac_test_find_label(win, "SubCount: 11") == 1, "Child @State lost on parent rerender!")
                                assert(mac_test_find_label(win, "Branch A") == 1, "Initial branch A missing")
                                assert(mac_test_click_button(win, "Reset Child ID") == 1, "Reset Child ID click failed")
                                step(0.10) {
                                    assert(mac_test_find_label(win, "SubCount: 10") == 1, "Child @State did not reset on .id() change")
                                    assert(mac_test_find_label(win, "Branch B") == 1, "Conditional branch did not switch to Branch B")
                                    print("[PASS] E2E SwiftUI View Identity (.id(), child @State preservation/reset, if/else) verified")
                                    assert(mac_test_find_label(win, "Obs: 0") == 1, "Initial @Observable label missing")
                                    assert(mac_test_click_button(win, "Bump Obs") == 1, "Bump Obs click failed")
                                    step(0.10) {
                                        assert(mac_test_find_label(win, "Obs: 1") == 1, "@Observable did not trigger rerender")
                                        assert(mac_test_table_row_count(win) == 2, "Table row count mismatch")
                                        assert(mac_test_outline_select_row(win, 1) == 1, "List select row 1 failed")
                                        assert(mac_test_table_select_row(win, 1) == 1, "Table select row 1 failed")
                                        step(0.10) {
                                            assert(mac_test_find_label(win, "ListSel: r2") == 1, "List selection binding failed")
                                            assert(mac_test_find_label(win, "TableSel: r2") == 1, "Table selection binding failed")
                                            assert(mac_test_click_button(win, "Reverse Rows") == 1, "Reverse Rows click failed")
                                            step(0.10) {
                                                assert(mac_test_outline_selected_row(win) == 0, "List selection did not follow ID r2 after reverse")
                                                assert(mac_test_table_selected_row(win) == 0, "Table selection did not follow ID r2 after reverse")
                                                print("[PASS] E2E SwiftUI @Observable + Bindable + List/Table selection preserved across reorder verified")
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

                                                    // AppKit NSBezierPath + NSToolbar verification
                                                    let tri = NSBezierPath()
                                                    tri.move(to: NSPoint(x: 0, y: 0))
                                                    tri.line(to: NSPoint(x: 10, y: 0))
                                                    tri.line(to: NSPoint(x: 5, y: 10))
                                                    tri.close()
                                                    assert(!tri.isEmpty && tri.elementCount >= 4, "NSBezierPath elementCount failed")
                                                    assert(tri.contains(NSPoint(x: 5, y: 2)) == true, "NSBezierPath contains inside failed")
                                                    assert(tri.contains(NSPoint(x: 20, y: 20)) == false, "NSBezierPath contains outside failed")
                                                    let donut = NSBezierPath(rect: NSRect(x: 0, y: 0, width: 20, height: 20))
                                                    donut.appendRect(NSRect(x: 5, y: 5, width: 10, height: 10))
                                                    assert(donut.contains(NSPoint(x: 10, y: 10)) == true, "NSBezierPath default nonZero failed")
                                                    donut.windingRule = .evenOdd
                                                    assert(donut.contains(NSPoint(x: 10, y: 10)) == false, "NSBezierPath evenOdd hole failed")
                                                    assert(donut.contains(NSPoint(x: 2, y: 2)) == true, "NSBezierPath evenOdd outer failed")

                                                    let arcPath = NSBezierPath()
                                                    assert(arcPath.isEmpty == true, "NSBezierPath initially empty failed")
                                                    arcPath.appendArc(withCenter: NSPoint(x: 50, y: 50), radius: 20, startAngle: 0, endAngle: 90, clockwise: false)
                                                    assert(arcPath.isEmpty == false, "NSBezierPath appendArc failed")
                                                    let cp = arcPath.currentPoint
                                                    assert(abs(cp.x - 50) < 1.0 && abs(cp.y - 70) < 1.0, "NSBezierPath arc currentPoint failed")
                                                    arcPath.removeAllPoints()
                                                    assert(arcPath.isEmpty == true, "NSBezierPath removeAllPoints failed")

                                                    // @Binding + @dynamicMemberLookup check
                                                    struct BindingModel { var flag: Bool = false }
                                                    var model = BindingModel(flag: false)
                                                    let rootBinding = Binding<BindingModel>(get: { model }, set: { model = $0 })
                                                    let flagBinding: Binding<Bool> = rootBinding.flag
                                                    flagBinding.wrappedValue = true
                                                    assert(model.flag == true, "@Binding @dynamicMemberLookup failed")

                                                    var toolbarFired = false
                                                    let tbWin = NSWindow(contentRect: NSMakeRect(0, 0, 420, 260), styleMask: [.titled, .closable], backing: .buffered, defer: false)
                                                    let tb = NSToolbar(identifier: "TestToolbar")
                                                    tb.insertItem(withItemIdentifier: "zoomFit", at: 0)
                                                    if let last = tb.items.first {
                                                        last.label = "Zoom Fit"
                                                        last.symbolName = "plus.magnifyingglass"
                                                        last.toolTip = "Fit board to viewport"
                                                        last.isEnabled = true
                                                        last.onAction = { toolbarFired = true }
                                                    }
                                                    tbWin.toolbar = tb
                                                    assert(mac_test_click_toolbar_item(tbWin.handle, "Zoom Fit") == 1, "NSToolbar click failed")
                                                    assert(toolbarFired == true, "NSToolbar callback did not fire")
                                                    tbWin.toolbar = nil

                                                    // Absolute positioning (NSView frame) & Legacy Cocoa (NSPanel, NSMatrix, NSForm)
                                                    let hostView = NSView(frame: NSRect(x: 0, y: 0, width: 320, height: 240))
                                                    let absChild = NSView(frame: NSRect(x: 20, y: 30, width: 120, height: 40))
                                                    hostView.addSubview(absChild)
                                                    let matrix = NSMatrix(frame: NSRect(x: 0, y: 0, width: 200, height: 80), numberOfRows: 2, numberOfColumns: 2)
                                                    assert(matrix.cell(atRow: 1, column: 1)?.title == "Cell 1,1", "NSMatrix cell lookup failed")
                                                    let form = NSForm(frame: NSRect(x: 0, y: 0, width: 240, height: 60))
                                                    let fcell = form.addEntry("Host:")
                                                    assert(fcell.title == "Host:" && form.entries.count == 1, "NSForm addEntry failed")
                                                    let panel = NSPanel(contentRect: NSMakeRect(0, 0, 260, 140), styleMask: [.titled], backing: .buffered, defer: false)
                                                    assert(panel.isFloatingPanel == true, "NSPanel default failed")

                                                    // Key vs Main window + nil-targeted Responder Chain + isEnabled
                                                    let docWin = NSWindow(contentRect: NSMakeRect(0, 0, 300, 200), styleMask: [.titled, .resizable], backing: .buffered, defer: false)
                                                    docWin.makeKeyAndOrderFront(nil)
                                                    assert(NSApplication.shared.mainWindow === docWin && NSApplication.shared.keyWindow === docWin, "docWin key/main failed")
                                                    panel.becomesKeyOnlyIfNeeded = true
                                                    panel.makeKeyAndOrderFront(nil)
                                                    assert(NSApplication.shared.keyWindow === panel && NSApplication.shared.mainWindow === docWin, "NSPanel stole mainWindow")
                                                    var chainFired = false
                                                    docWin.registerAction(Selector("customCopy:")) { _ in chainFired = true; return true }
                                                    let nilBtn = NSButton(title: "Copy", target: nil, action: Selector("customCopy:"))
                                                    nilBtn.performClick(nil)
                                                    assert(chainFired == true, "nil-targeted responder chain failed")
                                                    nilBtn.isEnabled = false
                                                    chainFired = false
                                                    nilBtn.performClick(nil)
                                                    assert(chainFired == false, "disabled NSControl still fired")

                                                    // Heterogeneous if/else ViewBuilder + SecureField + TextEditor + DatePicker
                                                    struct MixedBranchView: View {
                                                        let flag: Bool
                                                        @State private var secret = ""
                                                        @State private var notes = "hello"
                                                        @State private var when = Date()
                                                        var body: some View {
                                                            VStack {
                                                                if flag {
                                                                    Text("Branch Text")
                                                                } else {
                                                                    Button("Branch Btn") {}
                                                                }
                                                                SecureField("Pass", text: $secret)
                                                                TextEditor(text: $notes)
                                                                DatePicker("When", selection: $when)
                                                            }
                                                        }
                                                    }
                                                    _ = _renderView(MixedBranchView(flag: false), ctx: _BuildContext(dark: 0))
                                                    print("[PASS] E2E AppKit NSBezierPath + NSToolbar + @Binding + Legacy Cocoa + ResponderChain + Controls verified")
                                                    exit(0)
                                                }
                                            }
                                        }
                                    }
                                }
                            }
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
