#!/usr/bin/env python3
"""Automated parser + PySide6 headless render + OpenCV visual verification suite."""

import os
import subprocess
import sys
import unittest

import cv2
import numpy as np

LAB_DIR = "/home/fbetancourt/Gemini/macos-wireframe-lab"
sys.path.insert(0, os.path.join(LAB_DIR, "previewer"))

from swift_objc_parser import parse_source_to_ui_tree


TARGETS = [
    ("level1_objc", os.path.join(LAB_DIR, "level1_basic/01_objc_basic_window.m")),
    ("level2_swift", os.path.join(LAB_DIR, "level1_basic/02_swift_autolayout_window.swift")),
    ("level3_split", os.path.join(LAB_DIR, "level3_splitview/03_swift_golden_gate_splitview.swift")),
    ("level4_swiftui", os.path.join(LAB_DIR, "level4_swiftui/04_swiftui_golden_gate.swift")),
    ("level5_swiftui", os.path.join(LAB_DIR, "level5_full_controls/05_swiftui_full_controls.swift")),
    ("level5_appkit", os.path.join(LAB_DIR, "level5_full_controls/06_appkit_full_controls.swift")),
    ("level5_objc_adv", os.path.join(LAB_DIR, "level5_full_controls/07_objc_advanced_table_tabs.m")),
    ("level5_menubar", os.path.join(LAB_DIR, "level5_full_controls/08_macos_menubar_progress.swift")),
    ("level5_buttons", os.path.join(LAB_DIR, "level5_full_controls/09_macos_buttons_showcase.swift")),
    ("level5_bloque3", os.path.join(LAB_DIR, "level5_full_controls/10_macos_controls_bloque3.swift")),
    ("level5_table_sort", os.path.join(LAB_DIR, "level5_full_controls/11_macos_table_filter_sort.swift")),
    ("level5_overlays", os.path.join(LAB_DIR, "level5_full_controls/12_macos_overlays_toolbar.swift")),
    ("level6_external", os.path.join(LAB_DIR, "level6_external_libs/13_swift_external_charts_markdown.swift")),
    ("level6_alamofire", os.path.join(LAB_DIR, "level6_external_libs/14_swift_alamofire_network.swift")),
    ("level6_lottie_kf", os.path.join(LAB_DIR, "level6_external_libs/15_swift_lottie_kingfisher_sqlite.swift")),
]


class EmulatorRoundsTest(unittest.TestCase):
    def test_all_levels_parse_and_render_with_opencv(self):
        out_dir = os.path.join(LAB_DIR, "out")
        os.makedirs(out_dir, exist_ok=True)
        runner = os.path.join(LAB_DIR, "runtime/macos_runtime_runner.py")

        for name, src_path in TARGETS:
            with self.subTest(target=name):
                tree = parse_source_to_ui_tree(src_path)
                self.assertTrue(tree.get("roots"), f"{name} produced no root window")
                root = tree["roots"][0]
                self.assertTrue(root.get("children"), f"{name} produced no child controls")

                out_png = os.path.join(out_dir, f"verify_{name}.png")
                proc = subprocess.run(
                    ["/usr/bin/python3", runner, src_path, "--png", out_png],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                self.assertEqual(proc.returncode, 0, f"{name} runner failed: {proc.stderr}\n{proc.stdout}")
                self.assertTrue(os.path.exists(out_png), f"{out_png} was not created")

                img = cv2.imread(out_png)
                self.assertIsNotNone(img, f"OpenCV could not read {out_png}")
                h, w, c = img.shape
                self.assertGreaterEqual(w, 360)
                self.assertGreaterEqual(h, 240)

                # Verify non-blank UI content via grayscale std-dev & Canny edge density
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                self.assertGreater(float(np.std(gray)), 8.0, f"{name} looks blank/monochrome")
                edges = cv2.Canny(gray, 40, 120)
                edge_ratio = float(np.count_nonzero(edges)) / float(w * h)
                self.assertGreater(edge_ratio, 0.005, f"{name} has too few UI edges ({edge_ratio:.4f})")

    def test_level5_swiftui_controls_parsed(self):
        tree = parse_source_to_ui_tree(os.path.join(LAB_DIR, "level5_full_controls/05_swiftui_full_controls.swift"))
        classes = []

        def _walk(node):
            classes.append(node.get("class"))
            for ch in node.get("children", []):
                _walk(ch)

        _walk(tree["roots"][0])
        for expected in ("NSTabView", "NSScrollView", "NSBox", "NSEditableTextField", "NSSecureTextField", "NSSwitch", "NSSlider", "NSStepper", "NSProgressIndicator", "NSDatePicker", "NSColorWell", "NSSegmentedControl", "NSDivider", "NSTextView", "NSButton"):
            self.assertIn(expected, classes, f"Missing {expected} in parsed SwiftUI tree")

    def test_level5_objc_table_tabs_and_alert(self):
        tree = parse_source_to_ui_tree(os.path.join(LAB_DIR, "level5_full_controls/07_objc_advanced_table_tabs.m"))
        root = tree["roots"][0]
        self.assertIn("alert", root)
        self.assertEqual(root["alert"]["title"], "Binary Inspection Complete")
        tabs = root["children"][0]
        self.assertEqual(tabs["class"], "NSTabView")
        self.assertEqual(len(tabs["children"]), 2)
        table = tabs["children"][0]["children"][0]
        self.assertEqual(table["columns"], ["Symbol", "Arch", "Size"])

    def test_edge_cases_objc_popup_nsview_and_swiftui_button_label(self):
        import tempfile
        objc_src = '''
        #import <Cocoa/Cocoa.h>
        NSWindow *window = [[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, 420, 300) styleMask:1 backing:2 defer:NO];
        NSView *host = [[NSView alloc] init];
        [window setContentView:host];
        NSPopUpButton *popup = [[NSPopUpButton alloc] init];
        [popup addItemsWithTitles:@[@"Alpha", @"Beta"]];
        NSTextField *lbl = [NSTextField labelWithString:@"Initial"];
        [lbl setStringValue:@"Updated"];
        [host addSubview:popup];
        [host addSubview:lbl];
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".m", delete=False) as tf:
            tf.write(objc_src)
            m_path = tf.name
        try:
            tree = parse_source_to_ui_tree(m_path)
            root = tree["roots"][0]
            self.assertEqual(root["rect"], (0.0, 0.0, 420.0, 300.0))
            host = root["children"][0]
            self.assertEqual(host["class"], "NSView")
            self.assertEqual(host["children"][0]["class"], "NSPopUpButton")
            self.assertEqual(host["children"][0]["text"], "Alpha | Beta")
            self.assertEqual(host["children"][1]["text"], "Updated")
        finally:
            os.unlink(m_path)

        swiftui_src = '''
        import SwiftUI
        struct DemoView: View {
            var body: some View {
                VStack {
                    Button {
                        print("go")
                    } label: {
                        Label("Launch", systemImage: "play")
                    }
                    Text("After")
                }
            }
        }
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(swiftui_src)
            s_path = tf.name
        try:
            tree = parse_source_to_ui_tree(s_path)
            stk = tree["roots"][0]["children"][0]
            self.assertEqual(stk["children"][0]["class"], "NSButton")
            self.assertEqual(stk["children"][0]["text"], "Launch")
            self.assertEqual(stk["children"][1]["text"], "After")
        finally:
            os.unlink(s_path)

        # Regression test: subview named 'content' inside window.contentView = host must not cycle
        cycle_src = '''
        import Cocoa
        let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 400, height: 300), styleMask: [.titled], backing: .buffered, defer: false)
        let host = NSView()
        window.contentView = host
        let content = NSView()
        let lbl = NSTextField(labelWithString: "No Cycle")
        content.addSubview(lbl)
        host.addSubview(content)
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(cycle_src)
            c_path = tf.name
        try:
            tree = parse_source_to_ui_tree(c_path)
            host_node = tree["roots"][0]["children"][0]
            self.assertEqual(host_node["class"], "NSView")
            self.assertEqual(host_node["children"][0]["children"][0]["text"], "No Cycle")
        finally:
            os.unlink(c_path)

    def test_ronda13_command_menu_dispatch_and_color_brightness(self):
        # 1. CommandMenu items 3 / 2 / 1 in demo 08
        tree08 = parse_source_to_ui_tree(os.path.join(LAB_DIR, "level5_full_controls/08_macos_menubar_progress.swift"))
        menus = tree08["roots"][0].get("menus", [])
        self.assertEqual([len(m["items"]) for m in menus], [3, 2, 1])

        # 2. ViewController must dispatch to AppKit, not SwiftUI
        import tempfile
        vc_src = '''
        import Cocoa
        class Inspector: NSViewController {}
        let lbl = NSTextField(labelWithString: "AppKit OK")
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(vc_src)
            v_path = tf.name
        try:
            vt = parse_source_to_ui_tree(v_path)
            self.assertEqual(vt["roots"][0]["children"][0]["text"], "AppKit OK")
        finally:
            os.unlink(v_path)

        # 3. MacColorPanel brightness sync after swatch selection
        sys.path.insert(0, os.path.join(LAB_DIR, "runtime"))
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtGui import QColor
        from PySide6.QtWidgets import QApplication
        from macos_chrome import MacColorPanel
        app = QApplication.instance() or QApplication([])
        cp = MacColorPanel(QColor("#0000ff"), dark=False)
        cp._set_color(QColor("#ff0000"))
        cp._bright_slider.setValue(50)
        self.assertEqual(cp.selected_color().red(), 128)
        self.assertEqual(cp.selected_color().blue(), 0)

        # 4. String literal "import SwiftUI" in AppKit must not mis-dispatch; // } in CommandMenu must not drop buttons
        appkit_str = '''
        import Cocoa
        let lbl = NSTextField(labelWithString: "import SwiftUI")
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(appkit_str)
            a_path = tf.name
        try:
            at = parse_source_to_ui_tree(a_path)
            self.assertEqual(at["roots"][0]["children"][0]["text"], "import SwiftUI")
        finally:
            os.unlink(a_path)

        cm_src = '''
        import SwiftUI
        struct MView: View {
            var body: some View { Text("Hi") }
            .commands {
                CommandMenu("File") {
                    // } ignore this brace
                    /* { ignore block comment */
                    Button("New") {}
                    Button("Open") {}
                }
            }
        }
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(cm_src)
            m_path = tf.name
        try:
            mt = parse_source_to_ui_tree(m_path)
            self.assertEqual(mt["roots"][0]["menus"][0]["items"], ["New", "Open"])
        finally:
            os.unlink(m_path)

    def test_ronda14_codex_audit_regressions(self):
        import tempfile
        sys.path.insert(0, os.path.join(LAB_DIR, "runtime"))
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtCore import QPointF, Qt, QTimer
        from PySide6.QtGui import QMouseEvent
        from PySide6.QtWidgets import QApplication
        from macos_chrome import MacSegmentedControl, MacStepper
        from macos_runtime_runner import launch_executable_window

        app = QApplication.instance() or QApplication([])

        # 1. MacSegmentedControl commits on mouseReleaseEvent inside pressed segment
        seg = MacSegmentedControl(["One", "Two", "Three"], dark=False)
        seg.resize(258, 30)
        emitted = []
        seg.segmentChanged.connect(lambda idx, lbl: emitted.append((idx, lbl)))
        seg1_pt = QPointF(seg.width() * 0.5, 15.0)
        seg0_pt = QPointF(20.0, 15.0)
        seg.mousePressEvent(QMouseEvent(QMouseEvent.Type.MouseButtonPress, seg1_pt, seg1_pt, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
        self.assertEqual(seg.active_index, 0)
        self.assertEqual(emitted, [])
        # Releasing outside pressed segment cancels
        seg.mouseReleaseEvent(QMouseEvent(QMouseEvent.Type.MouseButtonRelease, seg0_pt, seg0_pt, Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier))
        self.assertEqual(seg.active_index, 0)
        self.assertEqual(emitted, [])
        # Pressing and releasing inside segment 1 commits
        seg.mousePressEvent(QMouseEvent(QMouseEvent.Type.MouseButtonPress, seg1_pt, seg1_pt, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
        seg.mouseReleaseEvent(QMouseEvent(QMouseEvent.Type.MouseButtonRelease, seg1_pt, seg1_pt, Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier))
        self.assertEqual(seg.active_index, 1)
        self.assertEqual(emitted, [(1, "Two")])

        # 2. Slider .constant(65), Stepper integer step: 5, and AsyncImage closure brace balance
        swift_src = '''
        import SwiftUI
        struct AuditView: View {
            var body: some View {
                VStack {
                    Slider(value: .constant(65), in: 0...100)
                    Stepper("Step Five", value: .constant(10), in: 0...50, step: 5)
                    AsyncImage(url: URL(string: "https://example.com/a.png")) { phase in
                        ProgressView()
                    }
                    Text("After AsyncImage")
                }
            }
        }
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(swift_src)
            s_path = tf.name
        try:
            tree = parse_source_to_ui_tree(s_path)
            vstack = tree["roots"][0]["children"][0]
            self.assertEqual(vstack["class"], "NSStackView")
            classes = [c["class"] for c in vstack["children"]]
            self.assertIn("NSSlider", classes)
            self.assertIn("NSStepper", classes)
            self.assertIn("MacAsyncImageView", classes)
            self.assertIn("NSTextField", classes)
            slider_node = next(c for c in vstack["children"] if c["class"] == "NSSlider")
            stepper_node = next(c for c in vstack["children"] if c["class"] == "NSStepper")
            self.assertEqual(slider_node.get("value"), 65.0)
            self.assertEqual(stepper_node.get("step"), 5.0)
            after_lbl = next(c for c in vstack["children"] if c["class"] == "NSTextField")
            self.assertEqual(after_lbl["text"], "After AsyncImage")

            found_steps = []
            def _inspect_and_quit():
                for w in app.allWidgets():
                    if isinstance(w, MacStepper):
                        found_steps.append(w.singleStep())
                app.quit()
            QTimer.singleShot(50, _inspect_and_quit)
            launch_executable_window(s_path, out_png=None, theme="light")
            self.assertIn(5, found_steps)
        finally:
            os.unlink(s_path)

    def test_ronda15_deepseek_audit_fixes(self):
        import gc
        import tempfile
        import weakref
        sys.path.insert(0, os.path.join(LAB_DIR, "runtime"))
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtCore import QEvent, QPointF, Qt, QTimer
        from PySide6.QtGui import QMouseEvent
        from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QTextEdit, QWidget
        from macos_chrome import MacLottieView, MacSwitch, TrafficLightGroup
        from macos_runtime_runner import launch_executable_window

        app = QApplication.instance() or QApplication([])

        # 1. TrafficLightGroup must not leak via QApplication.applicationStateChanged
        def _build_and_drop_tl():
            win = QWidget()
            tl = TrafficLightGroup(win, parent=win)
            r_win = weakref.ref(win)
            r_tl = weakref.ref(tl)
            win.close()
            win.deleteLater()
            return r_win, r_tl

        rw, rtl = _build_and_drop_tl()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        app.processEvents()
        gc.collect()
        self.assertIsNone(rtl())
        self.assertIsNone(rw())

        # 2. MacLottieView starts timer on showEvent, stops on pause/hide, and supports set_dark_mode
        lot = MacLottieView("pulse", dark=False)
        self.assertFalse(lot._timer.isActive())
        lot.show()
        app.processEvents()
        self.assertTrue(lot._timer.isActive())
        pt = QPointF(20.0, 20.0)
        lot.mousePressEvent(QMouseEvent(QMouseEvent.Type.MouseButtonPress, pt, pt, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
        self.assertFalse(lot._timer.isActive())
        lot.mousePressEvent(QMouseEvent(QMouseEvent.Type.MouseButtonPress, pt, pt, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
        self.assertTrue(lot._timer.isActive())
        lot.set_dark_mode(True)
        self.assertTrue(lot.dark)
        lot.hide()
        self.assertFalse(lot._timer.isActive())
        lot.close()

        # 3. MacSwitch supports set_dark_mode
        sw = MacSwitch("Dark", checked=True, dark=False)
        sw.set_dark_mode(True)
        self.assertTrue(sw.dark)

        # 4. SQLite3 import recognized by parser
        sql_src = "import SwiftUI\nimport SQLite3\nstruct SView: View { var body: some View { Text(\"DB\") } }\n"
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(sql_src)
            sql_path = tf.name
        try:
            st = parse_source_to_ui_tree(sql_path)
            self.assertTrue(st["roots"][0].get("has_sqlite"))
        finally:
            os.unlink(sql_path)

        # 5. NIB bridge surfaces error text on invalid .nib instead of blank window
        with tempfile.NamedTemporaryFile("wb", suffix=".nib", delete=False) as tf:
            tf.write(b"NOT_A_VALID_NIB")
            nib_path = tf.name
        try:
            nib_texts = []
            def _check_nib():
                for w in app.allWidgets():
                    if isinstance(w, QLabel) and "NIB Load Error:" in w.text():
                        nib_texts.append(w.text())
                app.quit()
            QTimer.singleShot(40, _check_nib)
            launch_executable_window(nib_path, out_png=None, theme="light")
            self.assertTrue(nib_texts)
        finally:
            os.unlink(nib_path)

        # 6. Alamofire demo Clear button clears NSTextView
        demo14 = os.path.join(LAB_DIR, "level6_external_libs/14_swift_alamofire_network.swift")
        cleared_len = []
        def _test_clear():
            for w in app.allWidgets():
                if isinstance(w, QTextEdit):
                    w.setPlainText('{"ok": true}')
            for w in app.allWidgets():
                if isinstance(w, QPushButton) and w.text() == "Clear":
                    w.click()
            for w in app.allWidgets():
                if isinstance(w, QTextEdit):
                    cleared_len.append(len(w.toPlainText()))
            app.quit()
        QTimer.singleShot(50, _test_clear)
        launch_executable_window(demo14, out_png=None, theme="light")
        self.assertEqual(cleared_len, [0])

    def test_ronda16_18_peer_audits(self):
        import tempfile
        sys.path.insert(0, os.path.join(LAB_DIR, "runtime"))
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtCore import Qt, QTimer
        from PySide6.QtWidgets import QApplication, QPushButton
        from macos_chrome import MacSpinner, TrafficLightButton
        from macos_runtime_runner import launch_executable_window

        app = QApplication.instance() or QApplication([])

        # 1. Top-level SwiftUI buttons must not overlap at (0, 434)
        btns_src = '''
        import SwiftUI
        struct TwoBtns: View {
            var body: some View {
                Button("First") {}
                Button("Second") {}
            }
        }
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(btns_src)
            b_path = tf.name
        try:
            ys = []
            def _check_btns():
                for w in app.allWidgets():
                    if isinstance(w, QPushButton) and w.text() in ("First", "Second"):
                        ys.append((w.text(), w.mapToGlobal(w.rect().topLeft()).y()))
                app.quit()
            QTimer.singleShot(40, _check_btns)
            launch_executable_window(b_path, out_png=None, theme="light")
            y_map = dict(ys)
            self.assertIn("First", y_map)
            self.assertIn("Second", y_map)
            self.assertNotEqual(y_map["First"], y_map["Second"])
        finally:
            os.unlink(b_path)

        # 2. .toolbar must not drop sibling views; ProgressView(value:total:) normalizes
        tb_src = '''
        import SwiftUI
        struct TbView: View {
            var body: some View {
                VStack {
                    Text("First")
                    .toolbar {
                        Button("Tools") {}
                    }
                    Text("Second")
                    ProgressView(value: 2.0, total: 4.0)
                }
            }
        }
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(tb_src)
            t_path = tf.name
        try:
            tt = parse_source_to_ui_tree(t_path)
            vkids = tt["roots"][0]["children"][0]["children"]
            texts = [c.get("text") for c in vkids if c["class"] == "NSTextField"]
            self.assertEqual(texts, ["First", "Second"])
            prog = next(c for c in vkids if c["class"] == "NSProgressIndicator")
            self.assertAlmostEqual(prog["value"], 0.5)
        finally:
            os.unlink(t_path)

        # 3. Stepper initial values in demo 10
        t10 = parse_source_to_ui_tree(os.path.join(LAB_DIR, "level5_full_controls/10_macos_controls_bloque3.swift"))
        def _walk_steppers(node):
            out = []
            if node.get("class") == "NSStepper":
                out.append((node.get("text"), node.get("value")))
            for ch in node.get("children", []):
                out.extend(_walk_steppers(ch))
            return out
        stps = dict(_walk_steppers(t10["roots"][0]))
        self.assertEqual(stps.get("Worker Threads"), 4.0)
        self.assertEqual(stps.get("Gain Multiplier"), 1.5)

        # 4. TrafficLightButton NoFocus + MacSpinner idle timer before showEvent
        tlb = TrafficLightButton("#FF5F57", "#E0443E", "x", "#4D0000", "Close")
        self.assertEqual(tlb.focusPolicy(), Qt.FocusPolicy.NoFocus)
        spn = MacSpinner(24, dark=False)
        self.assertFalse(spn._timer.isActive())

    def test_ronda20_parity_features(self):
        import tempfile
        sys.path.insert(0, os.path.join(LAB_DIR, "runtime"))
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QApplication, QGridLayout, QLabel, QPushButton
        from macos_chrome import MacSwitch
        from macos_runtime_runner import launch_executable_window

        app = QApplication.instance() or QApplication([])

        parity_src = '''
        import SwiftUI
        struct ParityView: View {
            @State private var showExtra = false
            var body: some View {
                VStack {
                    ZStack {
                        Image(systemName: "star.fill")
                        Text("Layered")
                    }
                    Button("Inbox") {}
                        .badge("9")
                        .frame(minWidth: 240, minHeight: 40)
                    Toggle("Show Extra", isOn: $showExtra)
                    if showExtra {
                        Text("Secret Panel")
                    }
                }
            }
        }
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(parity_src)
            p_path = tf.name
        try:
            tree = parse_source_to_ui_tree(p_path)
            vkids = tree["roots"][0]["children"][0]["children"]
            self.assertEqual(vkids[0]["class"], "NSZStackView")
            self.assertEqual(vkids[1].get("badge"), "9")
            self.assertEqual(vkids[1].get("frame_size"), (240.0, 40.0))

            results = {}
            def _verify_runtime():
                z_grids = [w for w in app.allWidgets() if isinstance(w.layout(), QGridLayout) and w.objectName() == "macTransparentBox"]
                results["has_zstack"] = len(z_grids) >= 1
                sf_lbls = [w for w in app.allWidgets() if isinstance(w, QLabel) and w.toolTip() == "SF Symbol: star.fill"]
                results["sf_text"] = sf_lbls[0].text() if sf_lbls else ""
                badges = [w for w in app.allWidgets() if isinstance(w, QLabel) and w.text() == "9"]
                results["has_badge"] = len(badges) >= 1
                inbox_btns = [w for w in app.allWidgets() if isinstance(w, QPushButton) and w.text() == "Inbox"]
                results["inbox_min_w"] = inbox_btns[0].minimumWidth() if inbox_btns else 0
                secret = [w for w in app.allWidgets() if isinstance(w, QLabel) and w.text() == "Secret Panel"]
                results["secret_initial"] = secret[0].isVisible() if secret else None
                switches = [w for w in app.allWidgets() if isinstance(w, MacSwitch) and w.text() == "Show Extra"]
                if switches:
                    switches[0].setChecked(True)
                    app.processEvents()
                results["secret_after_toggle"] = secret[0].isVisible() if secret else None
                app.quit()

            QTimer.singleShot(50, _verify_runtime)
            launch_executable_window(p_path, out_png=None, theme="light")
            self.assertTrue(results.get("has_zstack"))
            self.assertEqual(results.get("sf_text"), "★")
            self.assertTrue(results.get("has_badge"))
            self.assertEqual(results.get("inbox_min_w"), 240)
            self.assertFalse(results.get("secret_initial"))
            self.assertTrue(results.get("secret_after_toggle"))
        finally:
            os.unlink(p_path)

    def test_ronda21_25_peer_audits(self):
        import tempfile
        sys.path.insert(0, os.path.join(LAB_DIR, "runtime"))
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtCore import Qt, QTimer
        from PySide6.QtWidgets import QApplication, QGridLayout, QLabel, QPushButton
        from macos_chrome import MacSwitch
        from macos_runtime_runner import launch_executable_window

        app = QApplication.instance() or QApplication([])

        src = '''
        import SwiftUI
        struct Audit21View: View {
            @State private var show = false
            var body: some View {
                VStack {
                    Toggle("Show", isOn: $show)
                    if show {
                        Text("On")
                    } else {
                        Text("Off")
                    }
                    Button("InlineBtn") {}.badge(9).frame(width: 300, height: 80)
                    Text("Framed")
                        .frame(minWidth: 300)
                        .frame(minHeight: 80)
                    ZStack(alignment: .topLeading) {
                        Text("Large").frame(minWidth: 240, minHeight: 120)
                        Text("Small")
                    }
                    Image("star")
                    Image(systemName: "star")
                }
            }
        }
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(src)
            p_path = tf.name
        try:
            tree = parse_source_to_ui_tree(p_path)
            vkids = tree["roots"][0]["children"][0]["children"]
            framed = next(c for c in vkids if c.get("text") == "Framed")
            self.assertEqual(framed.get("frame_size"), (300.0, 80.0))
            znode = next(c for c in vkids if c.get("class") == "NSZStackView")
            self.assertEqual(znode.get("z_align"), "topLeading")

            res = {}
            def _check():
                on_lbl = next(w for w in app.allWidgets() if isinstance(w, QLabel) and w.text() == "On")
                off_lbl = next(w for w in app.allWidgets() if isinstance(w, QLabel) and w.text() == "Off")
                res["init_on"] = on_lbl.isVisible()
                res["init_off"] = off_lbl.isVisible()
                sw = next(w for w in app.allWidgets() if isinstance(w, MacSwitch) and w.text() == "Show")
                sw.setChecked(True)
                app.processEvents()
                res["after_on"] = on_lbl.isVisible()
                res["after_off"] = off_lbl.isVisible()
                ib = next(w for w in app.allWidgets() if isinstance(w, QPushButton) and w.text() == "InlineBtn")
                res["ib_min"] = (ib.minimumWidth(), ib.minimumHeight())
                res["has_badge9"] = any(isinstance(w, QLabel) and w.text() == "9" for w in app.allWidgets())
                fr = next(w for w in app.allWidgets() if isinstance(w, QLabel) and w.text() == "Framed")
                res["fr_min"] = (fr.minimumWidth(), fr.minimumHeight())
                res["asset_ok"] = any(isinstance(w, QLabel) and w.toolTip() == "Asset: star" for w in app.allWidgets())
                res["sf_ok"] = any(isinstance(w, QLabel) and w.toolTip() == "SF Symbol: star" and w.text() == "☆" for w in app.allWidgets())
                small_lbl = next(w for w in app.allWidgets() if isinstance(w, QLabel) and w.text() == "Small")
                zbox = small_lbl.parentWidget()
                item0 = zbox.layout().itemAt(0)
                res["z_align"] = item0.alignment() if item0 else None
                app.quit()

            QTimer.singleShot(50, _check)
            launch_executable_window(p_path, out_png=None, theme="light")
            self.assertFalse(res["init_on"])
            self.assertTrue(res["init_off"])
            self.assertTrue(res["after_on"])
            self.assertFalse(res["after_off"])
            self.assertEqual(res["ib_min"], (300, 80))
            self.assertTrue(res["has_badge9"])
            self.assertEqual(res["fr_min"], (300, 80))
            self.assertTrue(res["asset_ok"])
            self.assertTrue(res["sf_ok"])
            self.assertEqual(res["z_align"], Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        finally:
            os.unlink(p_path)

    def test_ronda26_missing_gaps(self):
        import tempfile
        sys.path.insert(0, os.path.join(LAB_DIR, "runtime"))
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QApplication, QLabel, QLineEdit, QPushButton
        from macos_runtime_runner import launch_executable_window

        app = QApplication.instance() or QApplication([])

        # 1. SwiftUI WebView
        web_src = '''
        import SwiftUI
        struct WebDemo: View {
            var body: some View {
                VStack {
                    WebView(url: "https://example.org/docs")
                }
            }
        }
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(web_src)
            w_path = tf.name
        try:
            wt = parse_source_to_ui_tree(w_path)
            w_node = wt["roots"][0]["children"][0]["children"][0]
            self.assertEqual(w_node["class"], "WKWebView")
            self.assertEqual(w_node["text"], "https://example.org/docs")

            found_urls = []
            def _check_web():
                for w in app.allWidgets():
                    if w.__class__.__name__ == "QWebEngineView" and "example.org/docs" in w.url().toString():
                        found_urls.append(w.url().toString())
                    elif isinstance(w, QLineEdit) and "example.org/docs" in w.text():
                        found_urls.append(w.text())
                app.quit()
            QTimer.singleShot(50, _check_web)
            launch_executable_window(w_path, out_png=None, theme="light")
            self.assertTrue(found_urls)
        finally:
            os.unlink(w_path)

        # 2. ObjC VFL + NSClassFromString + performSelector + KVC setValue:forKey:
        objc_src = '''
        #import <Cocoa/Cocoa.h>
        NSWindow *window = [[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, 500, 340) styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:NO];
        NSButton *btn = [[NSButton alloc] initWithFrame:NSMakeRect(20, 20, 100, 30)];
        [btn setValue:@"Dynamic Title" forKey:@"title"];
        [btn performSelector:@selector(doRefresh)];
        Class c = NSClassFromString(@"NSStatusBar");
        [NSLayoutConstraint constraintsWithVisualFormat:@"H:|-[btn(240)]-|" options:0 metrics:nil views:nil];
        [window.contentView addSubview:btn];
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".m", delete=False) as tf:
            tf.write(objc_src)
            m_path = tf.name
        try:
            ot = parse_source_to_ui_tree(m_path)
            root = ot["roots"][0]
            self.assertTrue(root.get("constraints"))
            self.assertIn("NSClassFromString(NSStatusBar)", root.get("objc_dynamic", []))
            self.assertIn("[btn performSelector:@selector(doRefresh)]", root.get("objc_dynamic", []))

            btn_info = []
            def _check_objc():
                for w in app.allWidgets():
                    if isinstance(w, QPushButton) and w.text() == "Dynamic Title":
                        btn_info.append((w.text(), w.width()))
                app.quit()
            QTimer.singleShot(50, _check_objc)
            launch_executable_window(m_path, out_png=None, theme="light")
            self.assertEqual(btn_info, [("Dynamic Title", 240)])
        finally:
            os.unlink(m_path)

    def test_ronda27_31_peer_audits(self):
        import tempfile
        sys.path.insert(0, os.path.join(LAB_DIR, "runtime"))
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QApplication, QPushButton, QTextBrowser
        from macos_runtime_runner import launch_executable_window

        app = QApplication.instance() or QApplication([])

        # 1. Swift AppKit sibling anchors (b.x = 20 + 100 + 12 = 132) + WKWebView loadHTMLString
        swift_ak = '''
        import Cocoa
        let content = NSView()
        let a = NSButton(title: "A", target: nil, action: nil)
        let b = NSButton(title: "B", target: nil, action: nil)
        let web = WKWebView(frame: NSMakeRect(0, 120, 380, 140))
        content.addSubview(a)
        content.addSubview(b)
        content.addSubview(web)
        a.leadingAnchor.constraint(equalTo: content.leadingAnchor, constant: 20).isActive = true
        a.widthAnchor.constraint(equalToConstant: 100).isActive = true
        b.leadingAnchor.constraint(equalTo: a.trailingAnchor, constant: 12).isActive = true
        web.loadHTMLString("<h1>Audit HTML</h1>", baseURL: nil)
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(swift_ak)
            s_path = tf.name
        try:
            res1 = {}
            def _check1():
                for w in app.allWidgets():
                    if isinstance(w, QPushButton) and w.text() in ("A", "B"):
                        res1[w.text()] = w.x()
                    elif isinstance(w, QTextBrowser) and "Audit HTML" in w.toPlainText():
                        res1["html"] = w.toPlainText()
                app.quit()
            QTimer.singleShot(50, _check1)
            launch_executable_window(s_path, out_png=None, theme="light")
            self.assertEqual(res1.get("A"), 20)
            self.assertEqual(res1.get("B"), 132)
            self.assertIn("Audit HTML", res1.get("html", ""))
        finally:
            os.unlink(s_path)

        # 2. ObjC VFL margins + sibling spacing (x=24, x=116), performSelector:withObject:, KVC order
        objc_src = '''
        #import <Cocoa/Cocoa.h>
        NSButton *a = [[NSButton alloc] initWithFrame:NSMakeRect(0, 20, 80, 30)];
        [a setValue:@"First" forKey:@"title"];
        [a setTitle:@"Final"];
        NSButton *b = [[NSButton alloc] initWithFrame:NSMakeRect(0, 20, 80, 30)];
        [b setTitle:@"Before"];
        [b performSelector:@selector(setTitle:) withObject:@"After"];
        [NSLayoutConstraint constraintsWithVisualFormat:@"H:|-24-[a(80)]-12-[b(80)]" options:0 metrics:nil views:nil];
        [content addSubview:a];
        [content addSubview:b];
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".m", delete=False) as tf:
            tf.write(objc_src)
            m_path = tf.name
        try:
            ot = parse_source_to_ui_tree(m_path)
            self.assertTrue(any("performSelector:@selector(setTitle:) withObject:'After'" in d for d in ot["roots"][0].get("objc_dynamic", [])))
            res2 = {}
            def _check2():
                for w in app.allWidgets():
                    if isinstance(w, QPushButton) and w.text() in ("Final", "After"):
                        res2[w.text()] = w.x()
                app.quit()
            QTimer.singleShot(50, _check2)
            launch_executable_window(m_path, out_png=None, theme="light")
            self.assertEqual(res2.get("Final"), 24)
            self.assertEqual(res2.get("After"), 116)
        finally:
            os.unlink(m_path)

        # 3. SwiftUI else-if, /* } */, and // } inside .toolbar
        sw_src = '''
        import SwiftUI
        struct EdgeView: View {
            @State private var show = true
            var body: some View {
                VStack {
                    /* } */
                    if show {
                        Text("A")
                    } else if !show {
                        Text("B")
                    }
                }
                .toolbar {
                    // } ignore comment brace
                    Button("Reload") {}
                }
            }
        }
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(sw_src)
            sw_path = tf.name
        try:
            st = parse_source_to_ui_tree(sw_path)
            r = st["roots"][0]
            self.assertEqual(r.get("toolbar_items"), ["Reload"])
            stk = r["children"][0]
            self.assertEqual(stk["class"], "NSStackView")
            self.assertEqual(len(stk["children"]), 2)
            self.assertEqual(stk["children"][0].get("visible_if"), "show")
            self.assertEqual(stk["children"][1].get("visible_if_not"), "show")
        finally:
            os.unlink(sw_path)

    def test_ronda32_roadmap_controls_and_context_menu(self):
        import tempfile
        sys.path.insert(0, os.path.join(LAB_DIR, "runtime"))
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtCore import Qt, QTimer
        from PySide6.QtWidgets import QApplication, QPushButton
        from macos_chrome import MacLevelIndicator, MacPathControl, MacTokenField
        from macos_runtime_runner import launch_executable_window

        app = QApplication.instance() or QApplication([])

        src = '''
        import SwiftUI
        struct RoadmapView: View {
            var body: some View {
                VStack {
                    LevelIndicator(value: 4, total: 5)
                    PathControl(path: "/Users/Demo/Lab")
                    TokenField(tokens: ["Swift", "ObjC"])
                    Button {
                    } label: {
                        Text("Multiline Action")
                    }
                    .contextMenu {
                        Button("Copy") {}
                        Button("Delete") {}
                    }
                }
            }
        }
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(src)
            p_path = tf.name
        try:
            tree = parse_source_to_ui_tree(p_path)
            vkids = tree["roots"][0]["children"][0]["children"]
            self.assertEqual([c["class"] for c in vkids], ["NSLevelIndicator", "NSPathControl", "NSTokenField", "NSButton"])
            btn_node = vkids[3]
            self.assertEqual(btn_node["text"], "Multiline Action")
            self.assertEqual(btn_node.get("context_menu"), ["Copy", "Delete"])

            res = {}
            def _check():
                li = next(w for w in app.allWidgets() if isinstance(w, MacLevelIndicator))
                pc = next(w for w in app.allWidgets() if isinstance(w, MacPathControl) and w.isVisible())
                tf = next(w for w in app.allWidgets() if isinstance(w, MacTokenField))
                btn = next(w for w in app.allWidgets() if isinstance(w, QPushButton) and w.text() == "Multiline Action")
                res["lvl"] = (li.value, li.max_value)
                res["path_segs"] = list(pc.segments)
                res["tokens_init"] = list(tf.tokens)
                tf._remove_token("ObjC")
                res["tokens_after"] = list(tf.tokens)
                res["ctx_policy"] = btn.contextMenuPolicy()
                app.quit()

            QTimer.singleShot(50, _check)
            launch_executable_window(p_path, out_png=None, theme="light")
            self.assertEqual(res["lvl"], (4, 5))
            self.assertEqual(res["path_segs"], ["Macintosh HD", "Users", "Demo", "Lab"])
            self.assertEqual(res["tokens_init"], ["Swift", "ObjC"])
            self.assertEqual(res["tokens_after"], ["Swift"])
            self.assertEqual(res["ctx_policy"], Qt.ContextMenuPolicy.CustomContextMenu)
        finally:
            os.unlink(p_path)

    def test_ronda33_status_item(self):
        import tempfile
        sys.path.insert(0, os.path.join(LAB_DIR, "runtime"))
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QApplication, QSystemTrayIcon
        from macos_runtime_runner import launch_executable_window

        app = QApplication.instance() or QApplication([])

        sw_src = '''
        import SwiftUI
        struct TrayApp: View {
            var body: some View {
                VStack { Text("Main") }
                MenuBarExtra("Sam Status", systemImage: "cpu") {
                    Button("Sync Now") {}
                    Button("Quit") {}
                }
            }
        }
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(sw_src)
            p_path = tf.name
        try:
            tree = parse_source_to_ui_tree(p_path)
            si = tree["roots"][0].get("status_item")
            self.assertEqual(si, {"title": "Sam Status", "items": ["Sync Now", "Quit"]})

            tray_res = {}
            def _check_tray():
                trays = [c for w in app.topLevelWidgets() for c in w.findChildren(QSystemTrayIcon)]
                if trays:
                    t = trays[-1]
                    tray_res["tip"] = t.toolTip()
                    tray_res["actions"] = [a.text() for a in t.contextMenu().actions()]
                app.quit()
            QTimer.singleShot(50, _check_tray)
            launch_executable_window(p_path, out_png=None, theme="light")
            self.assertEqual(tray_res.get("tip"), "Sam Status")
            self.assertEqual(tray_res.get("actions"), ["Sync Now", "Quit"])
        finally:
            os.unlink(p_path)

    def test_ronda34_xcode_gauge_and_app_nap(self):
        import tempfile
        sys.path.insert(0, os.path.join(LAB_DIR, "runtime"))
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QApplication
        from macos_chrome import MacLottieView, MacSpinner
        from macos_runtime_runner import launch_executable_window

        app = QApplication.instance() or QApplication([])

        src = '''
        import SwiftUI
        struct NapView: View {
            var body: some View {
                VStack {
                    ProgressView()
                    LottieView("pulse")
                }
            }
        }
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(src)
            p_path = tf.name
        try:
            res = {}
            def _check_nap():
                try:
                    win = next(w for w in app.topLevelWidgets() if hasattr(w, "_set_app_nap") and w.findChild(MacSpinner) is not None and w.isVisible())
                    con = next(w for w in app.topLevelWidgets() if hasattr(w, "refresh_metrics") and w.isVisible())
                    metrics = con.refresh_metrics()
                    spn = win.findChild(MacSpinner)
                    lot = win.findChild(MacLottieView)
                    res["rss"] = metrics["rss_mb"]
                    res["gauge_txt"] = con.gauge_lbl.text()
                    res["active_timers"] = (spn._timer.isActive(), lot._timer.isActive())
                    win._set_app_nap(True)
                    res["nap_timers"] = (spn._timer.isActive(), lot._timer.isActive())
                    res["nap_badge"] = con.app_nap_badge.text()
                    win._set_app_nap(True, deep=True)
                    res["deep_gauge_active"] = con._gauge_timer.isActive()
                    res["deep_badge"] = con.app_nap_badge.text()
                    win._set_app_nap(False)
                    res["resumed_timers"] = (spn._timer.isActive(), lot._timer.isActive())
                    res["resumed_gauge_active"] = con._gauge_timer.isActive()
                    res["resumed_badge"] = con.app_nap_badge.text()
                finally:
                    app.quit()

            QTimer.singleShot(60, _check_nap)
            launch_executable_window(p_path, out_png=None, theme="light")
            self.assertGreater(res.get("rss", 0.0), 0.0)
            self.assertIn("Memory:", res.get("gauge_txt", ""))
            self.assertEqual(res.get("active_timers"), (True, True))
            self.assertEqual(res.get("nap_timers"), (False, False))
            self.assertEqual(res.get("nap_badge"), "App Nap (Low Power)")
            self.assertFalse(res.get("deep_gauge_active"))
            self.assertEqual(res.get("deep_badge"), "App Nap (Suspended)")
            self.assertEqual(res.get("resumed_timers"), (True, True))
            self.assertTrue(res.get("resumed_gauge_active"))
            self.assertEqual(res.get("resumed_badge"), "Active")
        finally:
            os.unlink(p_path)

    def test_ronda35_39_peer_validation(self):
        import tempfile
        sys.path.insert(0, os.path.join(LAB_DIR, "runtime"))
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtCore import QPointF, Qt, QTimer
        from PySide6.QtGui import QMouseEvent
        from PySide6.QtWidgets import QApplication
        from macos_chrome import MacLevelIndicator, MacPathControl, MacTokenField
        from macos_runtime_runner import launch_executable_window

        app = QApplication.instance() or QApplication([])

        # 1. Duplicate .contextMenu, MenuBarExtra scope, TokenField(tokens: []), LevelIndicator(1, 1), } label: { Text("Save") }
        sw_src = '''
        import SwiftUI
        struct AppMain: View {
            var body: some View {
                MenuBarExtra("Status", systemImage: "cpu") {
                    Button("Sync") {}
                }
                WindowGroup {
                    VStack {
                        Button("Window Only") {}
                        Button("First") {}
                        .contextMenu {
                            Button("Copy") {}
                        }
                        Button("Second") {}
                        .contextMenu {
                            Button("Delete") {}
                        }
                        TokenField(tokens: [])
                        LevelIndicator(value: 1, total: 1)
                        Button {
                        } label: { Text("Save") }
                    }
                }
            }
        }
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(sw_src)
            s_path = tf.name
        try:
            tree = parse_source_to_ui_tree(s_path)
            r = tree["roots"][0]
            self.assertEqual(r["status_item"]["items"], ["Sync"])
            vkids = r["children"][0]["children"]
            b_first = next(c for c in vkids if c.get("text") == "First")
            b_second = next(c for c in vkids if c.get("text") == "Second")
            self.assertEqual(b_first.get("context_menu"), ["Copy"])
            self.assertEqual(b_second.get("context_menu"), ["Delete"])
            self.assertTrue(any(c.get("text") == "Save" and c.get("class") == "NSButton" for c in vkids))

            res = {}
            def _check_sw():
                tf_w = next(w for w in app.allWidgets() if isinstance(w, MacTokenField) and w.isVisible())
                li_w = next(w for w in app.allWidgets() if isinstance(w, MacLevelIndicator) and w.isVisible())
                res["empty_tokens"] = list(tf_w.tokens)
                res["lvl_max"] = li_w.max_value
                pt = QPointF(float(li_w.width() - 2), 10.0)
                li_w.mousePressEvent(QMouseEvent(QMouseEvent.Type.MouseButtonPress, pt, pt, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
                res["lvl_after_click"] = li_w.value
                app.quit()
            QTimer.singleShot(50, _check_sw)
            launch_executable_window(s_path, out_png=None, theme="light")
            self.assertEqual(res["empty_tokens"], [])
            self.assertEqual(res["lvl_max"], 1)
            self.assertEqual(res["lvl_after_click"], 1)
        finally:
            os.unlink(s_path)

        # 2. AppKit NSPathControl url = URL(fileURLWithPath: "/tmp/Reports")
        ak_src = '''
        import AppKit
        let path = NSPathControl()
        path.url = URL(fileURLWithPath: "/tmp/Reports")
        content.addSubview(path)
        '''
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(ak_src)
            a_path = tf.name
        try:
            segs = []
            def _check_ak():
                pc = next(w for w in app.allWidgets() if isinstance(w, MacPathControl) and w.isVisible())
                segs.extend(pc.segments)
                app.quit()
            QTimer.singleShot(50, _check_ak)
            launch_executable_window(a_path, out_png=None, theme="light")
            self.assertEqual(segs, ["Macintosh HD", "tmp", "Reports"])
        finally:
            os.unlink(a_path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
