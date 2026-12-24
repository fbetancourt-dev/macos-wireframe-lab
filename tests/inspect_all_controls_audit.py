#!/usr/bin/env python3
"""Visual & interactive state audit hook for all macOS emulated controls (Light & Dark)."""

import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"

LAB_DIR = "/home/fbetancourt/Gemini/macos-wireframe-lab"
OUT_DIR = os.path.join(LAB_DIR, "out", "audit")
os.makedirs(OUT_DIR, exist_ok=True)
sys.path.insert(0, os.path.join(LAB_DIR, "runtime"))

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QTextEdit

from macos_chrome import MacCalendar, MacColorPanel, MacPopUpButton


def main() -> None:
    app = QApplication([])
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)

    # 1. Audit MacCalendar in Dark Mode too
    cal_dark = MacCalendar()
    cal_dark.set_dark_mode(True)
    cal_dark.show()
    app.processEvents()
    cal_dark.grab().save(os.path.join(OUT_DIR, "audit_calendar_dark.png"))

    # 2. Audit MacColorPanel tabs: Sliders & Palettes
    cp = MacColorPanel(QColor("#af52de"), title="Colors", dark=False)
    cp.show()
    app.processEvents()
    tabs = cp.findChildren(object)
    from PySide6.QtWidgets import QTabWidget
    tw = cp.findChild(QTabWidget)
    if tw is not None:
        tw.setCurrentIndex(1)
        app.processEvents()
        cp.grab().save(os.path.join(OUT_DIR, "audit_color_sliders.png"))
        tw.setCurrentIndex(2)
        app.processEvents()
        cp.grab().save(os.path.join(OUT_DIR, "audit_color_palettes.png"))

    # 3. Audit MacPopUpButton dropdown list popup
    pop = MacPopUpButton(["Apple Silicon (ARM64)", "Universal Binary", "Intel (x86_64)"], dark=False)
    pop.resize(240, 28)
    pop.show()
    pop.showPopup()
    app.processEvents()
    pop.view().window().grab().save(os.path.join(OUT_DIR, "audit_popup_menu.png"))
    pop.hidePopup()

    # 4. Audit TrafficLightGroup hover-over lensing (idle -> close -> min -> max)
    from PySide6.QtCore import QEvent, QPointF
    from PySide6.QtGui import QEnterEvent
    from PySide6.QtWidgets import QFrame, QHBoxLayout
    from macos_chrome import TrafficLightGroup
    host = QFrame()
    host.setStyleSheet("QFrame { background: #f2f2f7; }")
    hl = QHBoxLayout(host)
    hl.setContentsMargins(12, 10, 12, 10)
    tlg = TrafficLightGroup(host, host)
    hl.addWidget(tlg)
    host.adjustSize()
    host.show()
    app.processEvents()
    host.grab().save(os.path.join(OUT_DIR, "audit_tl_idle.png"))

    # Simulate enter on group + each individual button
    QApplication.sendEvent(tlg, QEnterEvent(QPointF(8, 8), QPointF(8, 8), QPointF(8, 8)))
    for bname, btn in (("close", tlg.btn_close), ("min", tlg.btn_min), ("max", tlg.btn_max)):
        QApplication.sendEvent(btn, QEnterEvent(QPointF(8, 8), QPointF(8, 8), QPointF(8, 8)))
        tlg._on_glyph_fade(1.0)
        btn._on_hover_t(1.0)
        app.processEvents()
        host.grab().save(os.path.join(OUT_DIR, f"audit_tl_hover_{bname}.png"))
        QApplication.sendEvent(btn, QEvent(QEvent.Type.Leave))
        btn._on_hover_t(0.0)

    print("Audit captures saved in", OUT_DIR)


if __name__ == "__main__":
    main()
