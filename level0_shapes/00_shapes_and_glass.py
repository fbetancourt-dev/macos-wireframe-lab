#!/usr/bin/env python3
"""
Level 0 — Basic Shapes, Concentric Radii & Liquid Glass macOS Window Demo (Executable on Linux).
Renders a real frameless macOS-style window with working traffic lights, draggable titlebar,
and vector shapes (RoundedRectangle, Capsule, Circle, Bezier Prism, Glass Card).
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "runtime"))
from macos_chrome import TrafficLightGroup

from PySide6.QtCore import QPoint, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class ShapesCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(680, 340)
        self.accent = QColor("#0a84ff")

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # Subtle Liquid Glass ambient backdrop inside canvas
        bg_grad = QLinearGradient(0, 0, self.width(), self.height())
        bg_grad.setColorAt(0.0, QColor(36, 40, 52, 235))
        bg_grad.setColorAt(0.5, QColor(28, 31, 42, 240))
        bg_grad.setColorAt(1.0, QColor(42, 34, 58, 235))
        p.fillRect(self.rect(), bg_grad)

        p.setFont(QFont("Ubuntu", 10, QFont.Weight.DemiBold))

        # 1. Concentric RoundedRectangle (macOS 27 Golden Gate rule)
        outer = QRectF(28, 26, 180, 130)
        p.setPen(QPen(QColor(255, 255, 255, 45), 1.5))
        p.setBrush(QColor(255, 255, 255, 16))
        p.drawRoundedRect(outer, 20, 20)
        inner = outer.adjusted(10, 10, -10, -10)
        p.setPen(QPen(self.accent, 1.5))
        p.setBrush(QColor(10, 132, 255, 32))
        p.drawRoundedRect(inner, 10, 10)  # concentric: 20 - 10 = 10
        p.setPen(QColor("#e5e9f0"))
        p.drawText(outer.adjusted(0, 0, 0, -6), Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter, "Concentric RoundedRect")

        # 2. Capsule & Circle
        cap = QRectF(240, 36, 180, 44)
        p.setPen(QPen(QColor(255, 255, 255, 70), 1.2))
        cap_grad = QLinearGradient(cap.topLeft(), cap.bottomRight())
        cap_grad.setColorAt(0.0, QColor(255, 255, 255, 48))
        cap_grad.setColorAt(1.0, QColor(255, 255, 255, 16))
        p.setBrush(QBrush(cap_grad))
        p.drawRoundedRect(cap, 22, 22)
        p.setPen(QColor("#ffffff"))
        p.drawText(cap, Qt.AlignmentFlag.AlignCenter, "Capsule (Glass Pill)")

        circ = QRectF(295, 96, 70, 70)
        p.setPen(QPen(QColor("#30d158"), 2.0))
        p.setBrush(QColor(48, 209, 88, 38))
        p.drawEllipse(circ)
        p.setPen(QColor("#e5e9f0"))
        p.drawText(circ, Qt.AlignmentFlag.AlignCenter, "Circle")

        # 3. Bezier Curved Triangle (NSBezierPath / Path)
        path = QPainterPath()
        cx, cy, r = 545.0, 98.0, 56.0
        top = QPoint(int(cx), int(cy - r))
        br = QPoint(int(cx + r * 0.92), int(cy + r * 0.72))
        bl = QPoint(int(cx - r * 0.92), int(cy + r * 0.72))
        path.moveTo(top)
        path.quadTo(cx + r * 0.65, cy - r * 0.15, br.x(), br.y())
        path.quadTo(cx, cy + r * 0.98, bl.x(), bl.y())
        path.quadTo(cx - r * 0.65, cy - r * 0.15, top.x(), top.y())
        prism_grad = QLinearGradient(bl.x(), top.y(), br.x(), br.y())
        prism_grad.setColorAt(0.0, QColor("#30d158"))
        prism_grad.setColorAt(0.5, QColor("#0a84ff"))
        prism_grad.setColorAt(1.0, QColor("#bf5af2"))
        p.setPen(QPen(QColor(255, 255, 255, 160), 1.5))
        p.setBrush(QBrush(prism_grad))
        p.drawPath(path)
        p.setPen(QColor("#e5e9f0"))
        p.drawText(QRectF(450, 156, 190, 22), Qt.AlignmentFlag.AlignCenter, "NSBezierPath Prism")

        # 4. Liquid Glass Card at bottom
        card = QRectF(28, 196, self.width() - 56, 118)
        card_grad = QLinearGradient(card.topLeft(), card.bottomLeft())
        card_grad.setColorAt(0.0, QColor(255, 255, 255, 34))
        card_grad.setColorAt(1.0, QColor(255, 255, 255, 12))
        p.setPen(QPen(QColor(255, 255, 255, 55), 1.2))
        p.setBrush(QBrush(card_grad))
        p.drawRoundedRect(card, 14, 14)
        p.setPen(QColor("#ffffff"))
        p.setFont(QFont("Ubuntu", 12, QFont.Weight.Bold))
        p.drawText(card.adjusted(18, 14, -18, 0), Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft, "Liquid Glass Surface (Executable Window)")
        p.setPen(QColor("#b8c0d0"))
        p.setFont(QFont("Ubuntu", 10))
        p.drawText(
            card.adjusted(18, 42, -18, -14),
            Qt.TextFlag.TextWordWrap,
            "Real frameless Linux window with macOS 27 Golden Gate geometry, concentric radii, draggable titlebar, and working traffic-light buttons.",
        )
        p.end()


class MacOSFramelessWindow(QWidget):
    def __init__(self, title: str = "Level 0 — Shapes & Liquid Glass"):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.resize(700, 420)
        self._drag_pos = None

        outer_lay = QVBoxLayout(self)
        outer_lay.setContentsMargins(8, 8, 8, 8)

        shell = QFrame(self)
        shell.setObjectName("macShell")
        shell.setStyleSheet("""
            QFrame#macShell {
                background: #1e2028;
                border: 1px solid rgba(255,255,255,0.16);
                border-radius: 16px;
            }
            QPushButton#accentBtn {
                background: #0a84ff;
                color: white;
                border: none;
                border-radius: 9px;
                padding: 5px 14px;
                font-weight: 600;
            }
            QPushButton#accentBtn:hover { background: #409cff; }
        """)
        shell_lay = QVBoxLayout(shell)
        shell_lay.setContentsMargins(0, 0, 0, 10)
        shell_lay.setSpacing(0)

        # Draggable macOS Titlebar with working traffic lights
        tbar = QFrame(shell)
        tbar.setObjectName("macTitlebar")
        tbar.setFixedHeight(36)
        tbar.setStyleSheet("QFrame#macTitlebar { background: rgba(255,255,255,0.035); border: none; border-top-left-radius: 16px; border-top-right-radius: 16px; }")
        tlay = QHBoxLayout(tbar)
        tlay.setContentsMargins(14, 0, 14, 0)
        tlay.setSpacing(8)
        tlay.addWidget(TrafficLightGroup(self, tbar))

        lbl = QLabel(title)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        lbl.setStyleSheet("color: #e5e9f0; font-weight: 600; font-size: 12px; background: transparent;")
        tlay.addWidget(lbl, 1)
        shell_lay.addWidget(tbar)

        self.canvas = ShapesCanvas(shell)
        shell_lay.addWidget(self.canvas, 1)

        footer = QHBoxLayout()
        footer.setContentsMargins(18, 6, 18, 0)
        info = QLabel("Click 'Cycle Accent' to test live repaint:")
        info.setStyleSheet("color: #a6b0c3; font-size: 11px; background: transparent;")
        btn_cycle = QPushButton("Cycle Accent")
        btn_cycle.setObjectName("accentBtn")
        colors = ["#0a84ff", "#bf5af2", "#30d158", "#ff9f0a"]
        idx = {"i": 0}

        def _cycle():
            idx["i"] = (idx["i"] + 1) % len(colors)
            self.canvas.accent = QColor(colors[idx["i"]])
            self.canvas.update()

        btn_cycle.clicked.connect(_cycle)
        footer.addWidget(info, 1)
        footer.addWidget(btn_cycle)
        shell_lay.addLayout(footer)

        outer_lay.addWidget(shell)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and event.position().y() <= 52:
            self.showNormal() if self.isMaximized() else self.showMaximized()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and event.position().y() <= 52:
            wh = self.windowHandle()
            if wh is not None and wh.startSystemMove():
                return
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None:
            self.move(event.globalPosition().toPoint() - self._drag_pos)

    def mouseReleaseEvent(self, event):
        self._drag_pos = None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", help="Render headless PNG instead of opening live window")
    args = ap.parse_args()
    if args.png and "QT_QPA_PLATFORM" not in os.environ:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"

    app = QApplication.instance() or QApplication(sys.argv)
    win = MacOSFramelessWindow()
    if args.png:
        win.show()
        app.processEvents()
        ok = win.grab().save(args.png)
        print({"saved": ok, "out_png": args.png})
        return 0 if ok else 1

    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
