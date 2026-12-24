#!/usr/bin/env python3
"""Render crisp individual control snapshots into out/crops/ for 1:1 visual parity inspection."""

import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"

LAB_DIR = "/home/fbetancourt/Gemini/macos-wireframe-lab"
CROPS_DIR = os.path.join(LAB_DIR, "out", "crops")
os.makedirs(CROPS_DIR, exist_ok=True)
sys.path.insert(0, os.path.join(LAB_DIR, "runtime"))

from PySide6.QtCore import QDateTime, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDateTimeEdit,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QSlider,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from macos_chrome import (
    MacCalendar,
    MacColorPanel,
    MacDoubleStepper,
    MacPopUpButton,
    MacSegmentedControl,
    MacSpinner,
    MacStepper,
    MacSwitch,
)


def _snap(widget: QWidget, name: str, pad: int = 10, bg: str = "#f2f2f7") -> None:
    host = QFrame()
    host.setStyleSheet(
        f"QFrame {{ background: {bg}; }}"
        "QPushButton { background: #ffffff; border: 1px solid rgba(0,0,0,0.14); border-radius: 7px; padding: 5px 15px; color: #1d1d1f; font-size: 12px; font-weight: 500; }"
        "QPushButton#primaryBtn { background: #007aff; border: none; color: white; font-weight: 600; }"
        "QPushButton#destructiveBtn { background: #ff3b30; border: none; color: white; font-weight: 600; }"
        "QPushButton#borderlessBtn { background: transparent; border: none; color: #007aff; font-weight: 500; }"
        "QCheckBox, QRadioButton { color: #1d1d1f; font-size: 12px; spacing: 8px; }"
        "QLineEdit, QSpinBox, QDoubleSpinBox, QDateTimeEdit { background: #ffffff; border: 1px solid rgba(0,0,0,0.16); border-radius: 8px; padding: 5px 10px; color: #1d1d1f; font-size: 12px; }"
        "QProgressBar { background: rgba(0,0,0,0.10); border: none; border-radius: 3px; max-height: 6px; }"
        "QProgressBar::chunk { background: #007aff; border-radius: 3px; }"
        "QSlider::groove:horizontal { background: rgba(0,0,0,0.14); height: 4px; border-radius: 2px; }"
        "QSlider::sub-page:horizontal { background: #007aff; height: 4px; border-radius: 2px; }"
        "QSlider::handle:horizontal { background: #ffffff; border: 1px solid rgba(0,0,0,0.22); width: 16px; height: 16px; margin: -6px 0; border-radius: 8px; }"
        "QHeaderView::section { background: #f7f7f9; color: #6e6e73; border: none; border-right: 1px solid rgba(0,0,0,0.08); border-bottom: 1px solid rgba(0,0,0,0.10); padding: 4px 10px; font-size: 11px; font-weight: 600; }"
        "QTableWidget { background: #ffffff; border: 1px solid rgba(0,0,0,0.09); border-radius: 8px; color: #1d1d1f; font-size: 12px; alternate-background-color: rgba(0,0,0,0.02); }"
    )
    lay = QVBoxLayout(host)
    lay.setContentsMargins(pad, pad, pad, pad)
    lay.addWidget(widget)
    host.adjustSize()
    host.show()
    QApplication.processEvents()
    out = os.path.join(CROPS_DIR, f"{name}.png")
    host.grab().save(out)
    print(f"Saved {out}")


def main() -> None:
    app = QApplication([])
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)

    # 1. Buttons row
    btns_w = QWidget()
    bl = QHBoxLayout(btns_w)
    bl.setContentsMargins(0, 0, 0, 0)
    bl.setSpacing(10)
    b1 = QPushButton("Secondary")
    b2 = QPushButton("Primary")
    b2.setObjectName("primaryBtn")
    b3 = QPushButton("Delete")
    b3.setObjectName("destructiveBtn")
    b4 = QPushButton("Learn More")
    b4.setObjectName("borderlessBtn")
    bl.addWidget(b1)
    bl.addWidget(b2)
    bl.addWidget(b3)
    bl.addWidget(b4)
    _snap(btns_w, "ctrl_buttons")

    # 2. Switch, CheckBox, Radio
    _snap(MacSwitch("Enable Telemetry", checked=True, dark=False), "ctrl_switch")
    _snap(QCheckBox("Auto-refresh symbols"), "ctrl_checkbox")
    _snap(QRadioButton("ARM64 Mach-O"), "ctrl_radio")

    # 3. PopUpButton & SegmentedControl
    pop = MacPopUpButton(["Apple Silicon (ARM64)", "Universal Binary"], dark=False)
    pop.setMinimumWidth(220)
    _snap(pop, "ctrl_popup")
    _snap(MacSegmentedControl(["Wireframe", "Preview", "Disasm"], dark=False), "ctrl_segmented")

    # 4. Slider, ProgressBar, Spinner, Steppers
    sl = QSlider(Qt.Orientation.Horizontal)
    sl.setRange(0, 100)
    sl.setValue(60)
    sl.setMinimumWidth(220)
    _snap(sl, "ctrl_slider")

    pb = QProgressBar()
    pb.setFixedHeight(6)
    pb.setMinimumWidth(220)
    pb.setRange(0, 100)
    pb.setValue(72)
    _snap(pb, "ctrl_progress")

    _snap(MacSpinner(size=26, dark=False), "ctrl_spinner")

    st = MacStepper(dark=False)
    st.setValue(4)
    st.setMinimumWidth(110)
    _snap(st, "ctrl_stepper_int")

    dst = MacDoubleStepper(dark=False)
    dst.setDecimals(2)
    dst.setValue(1.50)
    dst.setMinimumWidth(110)
    _snap(dst, "ctrl_stepper_dec")

    # 5. SearchField
    le = QLineEdit()
    le.setPlaceholderText("Filter symbols...")
    le.setMinimumWidth(240)
    pm = QPixmap(16, 16)
    pm.fill(Qt.GlobalColor.transparent)
    sp = QPainter(pm)
    sp.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    sp.setPen(QPen(QColor("#8e8e93"), 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    sp.drawEllipse(3, 3, 7, 7)
    sp.drawLine(9, 9, 13, 13)
    sp.end()
    le.addAction(QIcon(pm), QLineEdit.ActionPosition.LeadingPosition)
    le.setStyleSheet("QLineEdit { border-radius: 10px; padding: 4px 10px 4px 4px; }")
    _snap(le, "ctrl_search")

    # 6. TableView
    tw = QTableWidget(3, 3)
    tw.setHorizontalHeaderLabels(["Symbol", "Arch", "Size"])
    tw.setShowGrid(False)
    tw.setAlternatingRowColors(True)
    tw.verticalHeader().setVisible(False)
    tw.verticalHeader().setDefaultSectionSize(24)
    hdr = tw.horizontalHeader()
    hdr.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    hdr.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    hdr.setSortIndicatorShown(True)
    for r, row in enumerate([("_objc_msgSend", "arm64", "12 KB"), ("_main", "arm64", "4 KB"), ("_CFRunLoopRun", "x86_64", "96 KB")]):
        for c, val in enumerate(row):
            tw.setItem(r, c, QTableWidgetItem(val))
    tw.setFixedSize(360, 110)
    _snap(tw, "ctrl_table")

    # 7. Calendar & ColorPanel
    cal = MacCalendar()
    cal.set_dark_mode(False)
    cal.show()
    app.processEvents()
    cal.grab().save(os.path.join(CROPS_DIR, "ctrl_calendar.png"))

    cp = MacColorPanel(QColor("#0a84ff"), title="Colors", dark=False)
    cp.show()
    app.processEvents()
    cp.grab().save(os.path.join(CROPS_DIR, "ctrl_color_panel.png"))


if __name__ == "__main__":
    main()
