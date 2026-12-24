"""Shared macOS 27 Golden Gate window chrome widgets (traffic lights with hover glyphs & Wayland drag)."""

from PySide6.QtCore import QEasingCurve, QEvent, QPointF, QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPalette, QPen, QTextCharFormat
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractSpinBox,
    QCalendarWidget,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QSpinBox,
    QStyle,
    QStyleOptionSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)


def _lerp_color(c1: QColor, c2: QColor, t: float) -> QColor:
    t = max(0.0, min(1.0, t))
    return QColor(
        int(c1.red() + (c2.red() - c1.red()) * t),
        int(c1.green() + (c2.green() - c1.green()) * t),
        int(c1.blue() + (c2.blue() - c1.blue()) * t),
        int(c1.alpha() + (c2.alpha() - c1.alpha()) * t),
    )


class TrafficLightButton(QPushButton):
    def __init__(self, base_color: str, border_color: str, glyph: str, glyph_color: str, tip: str, parent=None):
        super().__init__("", parent)
        self.base_color = QColor(base_color)
        self.border_color = QColor(border_color)
        self.inactive_color = QColor("#DCDCDD")
        self.inactive_border = QColor("#C6C6C8")
        self.glyph = glyph
        self.glyph_color = QColor(glyph_color)
        self.glyph_opacity = 0.0
        self.active_mix = 1.0  # 1.0 = focused/hovered, 0.0 = unfocused gray
        self.self_hovered = False
        self._hover_t = 0.0
        self.setFixedSize(16, 16)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(110)
        self._hover_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._hover_anim.valueChanged.connect(self._on_hover_t)
        if tip and False:  # macOS native traffic lights do not show text tooltips on normal hover
            self.setToolTip(tip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def _on_hover_t(self, val):
        self._hover_t = float(val)
        self.update()

    def enterEvent(self, event):
        self.self_hovered = True
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(1.0)
        self._hover_anim.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.self_hovered = False
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(0.0)
        self._hover_anim.start()
        super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        cx, cy = self.width() / 2.0, self.height() / 2.0
        rad = 5.5 + self._hover_t * 1.15
        if self.isDown():
            rad -= 0.4
        rect = QRectF(cx - rad, cy - rad, rad * 2.0, rad * 2.0)

        fill = _lerp_color(self.inactive_color, self.base_color, self.active_mix)
        stroke = _lerp_color(self.inactive_border, self.border_color, self.active_mix)
        if self._hover_t > 0.01:
            fill = _lerp_color(fill, fill.lighter(118), self._hover_t)
        if self.isDown():
            fill = fill.darker(118)
        p.setBrush(fill)
        p.setPen(QPen(stroke, 0.7))
        p.drawEllipse(rect)

        # Golden Gate Liquid Glass specular rim on hovered button
        if self._hover_t > 0.05:
            rim = QColor(255, 255, 255, int(115 * self._hover_t))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(rim, 0.9))
            p.drawEllipse(rect.adjusted(0.7, 0.7, -0.7, -0.7))

        alpha = int(round(max(0.0, min(1.0, self.glyph_opacity)) * 255))
        if alpha > 4:
            gcol = QColor(self.glyph_color)
            gcol.setAlpha(alpha)
            s = 1.0 + self._hover_t * 0.14
            if self.glyph == "x":
                p.setPen(QPen(gcol, 1.25, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawLine(QPointF(cx - 1.9 * s, cy - 1.9 * s), QPointF(cx + 1.9 * s, cy + 1.9 * s))
                p.drawLine(QPointF(cx + 1.9 * s, cy - 1.9 * s), QPointF(cx - 1.9 * s, cy + 1.9 * s))
            elif self.glyph == "-":
                p.setPen(QPen(gcol, 1.25, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawLine(QPointF(cx - 2.6 * s, cy), QPointF(cx + 2.6 * s, cy))
            elif self.glyph == "expand":
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(gcol)
                path = QPainterPath()
                path.moveTo(cx + 2.6 * s, cy - 2.6 * s)
                path.lineTo(cx + 2.6 * s, cy + 0.5 * s)
                path.lineTo(cx - 0.5 * s, cy - 2.6 * s)
                path.closeSubpath()
                path.moveTo(cx - 2.6 * s, cy + 2.6 * s)
                path.lineTo(cx - 2.6 * s, cy - 0.5 * s)
                path.lineTo(cx + 0.5 * s, cy + 2.6 * s)
                path.closeSubpath()
                p.drawPath(path)
        p.end()


class TrafficLightGroup(QWidget):
    """Group of 3 macOS 12x12 traffic lights with smooth hover glyph fade and active/unfocused state fade."""

    def __init__(self, target_window: QWidget, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self._target_window = target_window
        self._hovered = False
        self._win_active = True

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)

        self.btn_close = TrafficLightButton("#FF5F57", "#E0443E", "x", "#4D0000", "Close", self)
        self.btn_min = TrafficLightButton("#FEBC2E", "#D89E24", "-", "#90591D", "Minimize", self)
        self.btn_max = TrafficLightButton("#28C840", "#1AAB29", "expand", "#006500", "Maximize / Restore", self)
        self._buttons = (self.btn_close, self.btn_min, self.btn_max)

        self.btn_close.clicked.connect(target_window.close)
        self.btn_min.clicked.connect(target_window.showMinimized)
        self.btn_max.clicked.connect(
            lambda: target_window.showNormal() if target_window.isMaximized() else target_window.showMaximized()
        )
        for b in self._buttons:
            lay.addWidget(b)

        self._glyph_anim = QVariantAnimation(self)
        self._glyph_anim.setDuration(160)
        self._glyph_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._glyph_anim.valueChanged.connect(self._on_glyph_fade)

        self._focus_anim = QVariantAnimation(self)
        self._focus_anim.setDuration(240)
        self._focus_anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self._focus_anim.valueChanged.connect(self._on_focus_fade)

        target_window.installEventFilter(self)
        import weakref
        from PySide6.QtWidgets import QApplication
        app_inst = QApplication.instance()
        if app_inst is not None:
            self_ref = weakref.ref(self)
            def _on_app_state_proxy(state):
                obj = self_ref()
                if obj is not None:
                    obj._on_app_state(state)
            self._app_state_conn = app_inst.applicationStateChanged.connect(_on_app_state_proxy)
            conn_ref = self._app_state_conn
            def _disconnect_app_state(*_args, conn=conn_ref):
                inst = QApplication.instance()
                if inst is not None and conn is not None:
                    try:
                        inst.applicationStateChanged.disconnect(conn)
                    except (RuntimeError, TypeError):
                        pass
            self.destroyed.connect(_disconnect_app_state)

    def set_dark_mode(self, dark: bool) -> None:
        inact_fill = QColor("#4A4C52") if dark else QColor("#DCDCDD")
        inact_bdr = QColor("#3A3C42") if dark else QColor("#C6C6C8")
        for b in self._buttons:
            b.inactive_color = inact_fill
            b.inactive_border = inact_bdr
            b.update()

    def _on_glyph_fade(self, val):
        op = float(val)
        for b in self._buttons:
            b.glyph_opacity = op
            b.update()

    def _on_focus_fade(self, val):
        mix = float(val)
        for b in self._buttons:
            b.active_mix = mix
            b.update()

    def _animate_glyphs(self, target: float):
        self._glyph_anim.stop()
        self._glyph_anim.setStartValue(self.btn_close.glyph_opacity)
        self._glyph_anim.setEndValue(target)
        self._glyph_anim.start()

    def _animate_focus(self, target: float):
        self._focus_anim.stop()
        self._focus_anim.setStartValue(self.btn_close.active_mix)
        self._focus_anim.setEndValue(target)
        self._focus_anim.start()

    def _on_app_state(self, state):
        active = state == Qt.ApplicationState.ApplicationActive
        self._win_active = active
        if active:
            self._animate_focus(1.0)
        elif not self._hovered:
            self._animate_focus(0.0)

    def eventFilter(self, obj, event):
        if obj is self._target_window:
            et = event.type()
            if et in (QEvent.Type.WindowActivate, QEvent.Type.ActivationChange):
                active = self._target_window.isActiveWindow()
                self._win_active = active
                if active:
                    self._animate_focus(1.0)
                elif not self._hovered:
                    self._animate_focus(0.0)
            elif et == QEvent.Type.WindowDeactivate:
                self._win_active = False
                if not self._hovered:
                    self._animate_focus(0.0)
        return super().eventFilter(obj, event)

    def enterEvent(self, event):
        self._hovered = True
        self._animate_glyphs(1.0)
        self._animate_focus(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self._animate_glyphs(0.0)
        if not self._win_active:
            self._animate_focus(0.0)
        super().leaveEvent(event)


class MacSegmentedControl(QWidget):
    """Native-look macOS NSSegmentedControl painted via QPainter with smooth sliding active pill."""

    segmentChanged = Signal(int, str)

    def __init__(self, labels: list[str], dark: bool = True, parent=None):
        super().__init__(parent)
        self.labels = labels or ["Segment 1", "Segment 2"]
        self.dark = dark
        self.active_index = 0
        self.hover_index = -1
        self._pressed_index = -1
        self._pill_pos = 0.0
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(max(180, len(self.labels) * 86), 30)

        self._slide_anim = QVariantAnimation(self)
        self._slide_anim.setDuration(170)
        self._slide_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._slide_anim.valueChanged.connect(self._on_slide)

    def set_dark_mode(self, dark: bool) -> None:
        self.dark = dark
        self.update()

    def _on_slide(self, val):
        self._pill_pos = float(val)
        self.update()

    def _index_at(self, x: float) -> int:
        seg_w = (self.width() - 6.0) / max(1, len(self.labels))
        idx = int((x - 3.0) // seg_w)
        return max(0, min(len(self.labels) - 1, idx))

    def mouseMoveEvent(self, event):
        idx = self._index_at(event.position().x())
        if idx != self.hover_index:
            self.hover_index = idx
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self.hover_index = -1
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed_index = self._index_at(event.position().x())
            self.update()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pressed = self._pressed_index
            self._pressed_index = -1
            idx = self._index_at(event.position().x())
            if pressed >= 0 and idx == pressed and idx != self.active_index:
                self.active_index = idx
                self._slide_anim.stop()
                self._slide_anim.setStartValue(self._pill_pos)
                self._slide_anim.setEndValue(float(idx))
                self._slide_anim.start()
                self.segmentChanged.emit(idx, self.labels[idx])
            else:
                self.update()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            step = -1 if event.key() == Qt.Key.Key_Left else 1
            idx = max(0, min(len(self.labels) - 1, self.active_index + step))
            if idx != self.active_index:
                self.active_index = idx
                self._slide_anim.stop()
                self._slide_anim.setStartValue(self._pill_pos)
                self._slide_anim.setEndValue(float(idx))
                self._slide_anim.start()
                self.segmentChanged.emit(idx, self.labels[idx])
            return
        super().keyPressEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        outer = QRectF(0.5, 0.5, w - 1.0, h - 1.0)

        if self.dark:
            track_fill = QColor(255, 255, 255, 18)
            track_bdr = QColor(255, 255, 255, 32)
            pill_fill = QColor(255, 255, 255, 48)
            pill_bdr = QColor(255, 255, 255, 36)
            txt_active = QColor("#ffffff")
            txt_inactive = QColor("#a8b2c4")
        else:
            track_fill = QColor(0, 0, 0, 14)
            track_bdr = QColor(0, 0, 0, 20)
            pill_fill = QColor("#ffffff")
            pill_bdr = QColor(0, 0, 0, 24)
            txt_active = QColor("#1d1d1f")
            txt_inactive = QColor("#6e6e73")

        p.setBrush(track_fill)
        p.setPen(QPen(track_bdr, 1.0))
        p.drawRoundedRect(outer, h / 2.0, h / 2.0)
        if self.hasFocus():
            focus_col = QColor(10, 132, 255, 120) if self.dark else QColor(0, 122, 255, 110)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(focus_col, 2.0))
            p.drawRoundedRect(outer.adjusted(1.0, 1.0, -1.0, -1.0), (h - 2.0) / 2.0, (h - 2.0) / 2.0)

        n = max(1, len(self.labels))
        pad = 3.0
        seg_w = (w - pad * 2.0) / n
        pill_rect = QRectF(pad + self._pill_pos * seg_w, pad, seg_w, h - pad * 2.0)
        p.setBrush(pill_fill)
        p.setPen(QPen(pill_bdr, 0.8))
        p.drawRoundedRect(pill_rect, (h - pad * 2.0) / 2.0, (h - pad * 2.0) / 2.0)

        for i, label in enumerate(self.labels):
            r = QRectF(pad + i * seg_w, pad, seg_w, h - pad * 2.0)
            is_act = i == self.active_index
            if i == self._pressed_index and not is_act:
                p.save()
                p.setBrush(QColor(255, 255, 255, 24) if self.dark else QColor(0, 0, 0, 18))
                p.setPen(Qt.PenStyle.NoPen)
                p.drawRoundedRect(r, (h - pad * 2.0) / 2.0, (h - pad * 2.0) / 2.0)
                p.restore()
            font = p.font()
            font.setPointSize(10)
            font.setWeight(QFont.Weight.DemiBold if is_act else QFont.Weight.Medium)
            p.setFont(font)
            p.setPen(txt_active if is_act else (txt_active if i == self.hover_index else txt_inactive))
            p.drawText(r, Qt.AlignmentFlag.AlignCenter, label)
        p.end()


class MacSwitch(QAbstractButton):
    """macOS HIG pill-shaped toggle switch (NSSwitch / SwiftUI Toggle)."""

    def __init__(self, text: str = "", checked: bool = False, dark: bool = False, parent=None):
        super().__init__(parent)
        self.setText(text)
        self.setCheckable(True)
        self.setChecked(checked)
        self.dark = dark
        self._knob_t = 1.0 if checked else 0.0
        self._hovered = False
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(24)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(140)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)
        self.toggled.connect(self._on_toggled)

    def set_dark_mode(self, dark: bool) -> None:
        self.dark = dark
        self.update()

    def _on_anim(self, val):
        self._knob_t = float(val)
        self.update()

    def _on_toggled(self, state: bool):
        self._anim.stop()
        self._anim.setStartValue(self._knob_t)
        self._anim.setEndValue(1.0 if state else 0.0)
        self._anim.start()

    def sizeHint(self):
        from PySide6.QtCore import QSize
        fm = self.fontMetrics()
        tw = fm.horizontalAdvance(self.text()) + 10 if self.text() else 0
        return QSize(38 + tw, 24)

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        tw, th = 36.0, 20.0
        ty = (self.height() - th) / 2.0
        track = QRectF(0.5, ty, tw, th)

        off_fill = QColor(255, 255, 255, 48) if self.dark else QColor(0, 0, 0, 42)
        on_fill = QColor("#0a84ff") if self.dark else QColor("#007aff")
        fill = _lerp_color(off_fill, on_fill, self._knob_t)
        if self._hovered:
            if self._knob_t < 0.5:
                fill = QColor(255, 255, 255, 68) if self.dark else QColor(0, 0, 0, 58)
            else:
                fill = fill.lighter(110)
        p.setPen(QPen(on_fill, 1.5) if self.hasFocus() else Qt.PenStyle.NoPen)
        p.setBrush(fill)
        p.drawRoundedRect(track, th / 2.0, th / 2.0)

        knob_d = 16.0
        kx = 2.5 + self._knob_t * (tw - knob_d - 4.0)
        ky = ty + (th - knob_d) / 2.0
        p.setBrush(QColor("#ffffff"))
        p.setPen(QPen(QColor(0, 0, 0, 28), 0.6))
        p.drawEllipse(QRectF(kx, ky, knob_d, knob_d))

        if self.text():
            p.setPen(QColor("#e5e9f0") if self.dark else QColor("#1d1d1f"))
            txt_rect = QRectF(tw + 10.0, 0.0, max(0.0, self.width() - tw - 10.0), float(self.height()))
            p.drawText(txt_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.text())
        p.end()


class MacPopUpButton(QComboBox):
    """macOS NSPopUpButton (double chevron) or NSComboBox/PullDown (single down chevron)."""

    def __init__(self, items=None, dark: bool = False, single_chevron: bool = False, parent=None):
        super().__init__(parent)
        self.dark = dark
        self.single_chevron = single_chevron
        self._hovered = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(28)
        if items:
            self.addItems(items)
        self._apply_popup_style()

    def set_dark_mode(self, dark: bool) -> None:
        self.dark = dark
        self._apply_popup_style()
        self.update()

    def _apply_popup_style(self) -> None:
        if self.dark:
            self.view().setStyleSheet(
                "QListView { background: #2c2c2e; color: #f5f5f7; border: 1px solid rgba(255,255,255,0.16); border-radius: 8px; padding: 4px; outline: none; }"
                "QListView::item { padding: 5px 10px; border-radius: 5px; }"
                "QListView::item:hover { background: rgba(255,255,255,0.12); }"
                "QListView::item:selected { background: #0a84ff; color: #ffffff; }"
            )
        else:
            self.view().setStyleSheet(
                "QListView { background: #ffffff; color: #1d1d1f; border: 1px solid rgba(0,0,0,0.14); border-radius: 8px; padding: 4px; outline: none; }"
                "QListView::item { padding: 5px 10px; border-radius: 5px; }"
                "QListView::item:hover { background: rgba(0,122,255,0.12); }"
                "QListView::item:selected { background: #007aff; color: #ffffff; }"
            )

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        box = QRectF(0.5, 0.5, w - 1.0, h - 1.0)

        if self.dark:
            fill = QColor(255, 255, 255, 28 if self._hovered else 22)
            bdr = QColor("#0a84ff") if self.hasFocus() else QColor(255, 255, 255, 52 if self._hovered else 38)
            txt_col = QColor("#f5f5f7")
            badge_col = QColor("#409cff") if self._hovered else QColor("#0a84ff")
        else:
            fill = QColor("#f7f7fa") if self._hovered else QColor("#ffffff")
            bdr = QColor("#007aff") if self.hasFocus() else QColor(0, 0, 0, 52 if self._hovered else 36)
            txt_col = QColor("#1d1d1f")
            badge_col = QColor("#1a88ff") if self._hovered else QColor("#007aff")

        p.setBrush(fill)
        p.setPen(QPen(bdr, 1.0))
        p.drawRoundedRect(box, 7.0, 7.0)

        # Right-side blue double-chevron badge (macOS NSPopUpButton)
        bw, bh = 22.0, 20.0
        bx = w - bw - 4.0
        by = (h - bh) / 2.0
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(badge_col)
        p.drawRoundedRect(QRectF(bx, by, bw, bh), 5.0, 5.0)

        # Draw crisp chevrons inside badge (single down chevron for ComboBox/PullDown, double for PopUp)
        cx = bx + bw / 2.0
        cy = by + bh / 2.0
        chev_pen = QPen(QColor("#ffffff"), 1.85, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        p.setPen(chev_pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        if self.single_chevron:
            dn_path = QPainterPath()
            dn_path.moveTo(cx - 4.2, cy - 1.8)
            dn_path.lineTo(cx, cy + 2.6)
            dn_path.lineTo(cx + 4.2, cy - 1.8)
            p.drawPath(dn_path)
        else:
            up_path = QPainterPath()
            up_path.moveTo(cx - 4.2, cy - 2.0)
            up_path.lineTo(cx, cy - 5.6)
            up_path.lineTo(cx + 4.2, cy - 2.0)
            p.drawPath(up_path)
            dn_path = QPainterPath()
            dn_path.moveTo(cx - 4.2, cy + 2.0)
            dn_path.lineTo(cx, cy + 5.6)
            dn_path.lineTo(cx + 4.2, cy + 2.0)
            p.drawPath(dn_path)

        # Current selected text
        p.setPen(txt_col)
        font = p.font()
        font.setPointSize(10)
        p.setFont(font)
        txt_rect = QRectF(10.0, 0.0, max(0.0, bx - 14.0), h)
        elided = p.fontMetrics().elidedText(self.currentText(), Qt.TextElideMode.ElideRight, int(txt_rect.width()))
        p.drawText(txt_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, elided)
        p.end()


def _paint_chevron(painter, x: float, y: float, up: bool, color: str) -> None:
    slope = 1.0 if up else -1.0
    path = QPainterPath(QPointF(x - 3.0, y + slope * 1.5))
    path.lineTo(x, y - slope * 1.5)
    path.lineTo(x + 3.0, y + slope * 1.5)
    pen = QPen(QColor(color), 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPath(path)


class MacStepper(QSpinBox):
    """macOS NSStepper / SwiftUI Stepper with vector up/down chevrons."""

    def __init__(self, dark: bool = False, parent=None):
        super().__init__(parent)
        self.set_dark_mode(dark)

    def set_dark_mode(self, dark: bool) -> None:
        self.button_fill = "#3a3a3e" if dark else "#ededf0"
        self.divider = "#545458" if dark else "#d0d0d5"
        self.glyph = "#f5f5f7" if dark else "#28282b"
        self.setStyleSheet(
            "QSpinBox { padding: 3px 6px 3px 8px; }"
            "QSpinBox QLineEdit { border: none; background: transparent; padding: 0; }"
            "QSpinBox::up-button, QSpinBox::down-button { width: 22px; border: none; background: transparent; }"
            "QSpinBox::up-arrow, QSpinBox::down-arrow { image: none; width: 0px; height: 0px; }"
        )
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        opt = QStyleOptionSpinBox()
        self.initStyleOption(opt)
        sc = QStyle.SubControl
        cc = QStyle.ComplexControl
        upper = self.style().subControlRect(cc.CC_SpinBox, opt, sc.SC_SpinBoxUp, self)
        lower = self.style().subControlRect(cc.CC_SpinBox, opt, sc.SC_SpinBoxDown, self)
        frame = QRectF(upper.united(lower)).adjusted(1.0, 2.0, -2.0, -2.0)
        if frame.width() <= 4 or frame.height() <= 4:
            return
        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(self.button_fill))
            p.drawRoundedRect(frame, 5.0, 5.0)
            steps = self.stepEnabled()
            up_on = bool(steps & QAbstractSpinBox.StepEnabledFlag.StepUpEnabled)
            dn_on = bool(steps & QAbstractSpinBox.StepEnabledFlag.StepDownEnabled)
            up_col = QColor(self.glyph)
            dn_col = QColor(self.glyph)
            if not up_on:
                up_col.setAlpha(85)
            if not dn_on:
                dn_col.setAlpha(85)
            seam = (upper.bottom() + lower.top()) / 2.0
            p.setPen(QPen(QColor(self.divider), 1.0))
            p.drawLine(QPointF(frame.left() + 2.0, seam), QPointF(frame.right() - 2.0, seam))
            _paint_chevron(p, QRectF(upper).center().x() - 0.5, QRectF(upper).center().y() + 0.5, True, up_col.name(QColor.NameFormat.HexArgb))
            _paint_chevron(p, QRectF(lower).center().x() - 0.5, QRectF(lower).center().y() - 0.5, False, dn_col.name(QColor.NameFormat.HexArgb))


class MacDoubleStepper(QDoubleSpinBox):
    """Decimal macOS NSStepper / SwiftUI Stepper(step: 0.5) with vector chevrons."""

    def __init__(self, dark: bool = False, parent=None):
        super().__init__(parent)
        self.set_dark_mode(dark)

    def set_dark_mode(self, dark: bool) -> None:
        self.button_fill = "#3a3a3e" if dark else "#ededf0"
        self.divider = "#545458" if dark else "#d0d0d5"
        self.glyph = "#f5f5f7" if dark else "#28282b"
        self.setStyleSheet(
            "QDoubleSpinBox { padding: 3px 6px 3px 8px; }"
            "QDoubleSpinBox QLineEdit { border: none; background: transparent; padding: 0; }"
            "QDoubleSpinBox::up-button, QDoubleSpinBox::down-button { width: 22px; border: none; background: transparent; }"
            "QDoubleSpinBox::up-arrow, QDoubleSpinBox::down-arrow { image: none; width: 0px; height: 0px; }"
        )
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        opt = QStyleOptionSpinBox()
        self.initStyleOption(opt)
        sc = QStyle.SubControl
        cc = QStyle.ComplexControl
        upper = self.style().subControlRect(cc.CC_SpinBox, opt, sc.SC_SpinBoxUp, self)
        lower = self.style().subControlRect(cc.CC_SpinBox, opt, sc.SC_SpinBoxDown, self)
        frame = QRectF(upper.united(lower)).adjusted(1.0, 2.0, -2.0, -2.0)
        if frame.width() <= 4 or frame.height() <= 4:
            return
        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(self.button_fill))
            p.drawRoundedRect(frame, 5.0, 5.0)
            steps = self.stepEnabled()
            up_on = bool(steps & QAbstractSpinBox.StepEnabledFlag.StepUpEnabled)
            dn_on = bool(steps & QAbstractSpinBox.StepEnabledFlag.StepDownEnabled)
            up_col = QColor(self.glyph)
            dn_col = QColor(self.glyph)
            if not up_on:
                up_col.setAlpha(85)
            if not dn_on:
                dn_col.setAlpha(85)
            seam = (upper.bottom() + lower.top()) / 2.0
            p.setPen(QPen(QColor(self.divider), 1.0))
            p.drawLine(QPointF(frame.left() + 2.0, seam), QPointF(frame.right() - 2.0, seam))
            _paint_chevron(p, QRectF(upper).center().x() - 0.5, QRectF(upper).center().y() + 0.5, True, up_col.name(QColor.NameFormat.HexArgb))
            _paint_chevron(p, QRectF(lower).center().x() - 0.5, QRectF(lower).center().y() - 0.5, False, dn_col.name(QColor.NameFormat.HexArgb))


class MacCalendar(QCalendarWidget):
    """macOS-styled calendar popover (light/dark) with circular blue selected day."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setGridVisible(False)
        self.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        self.setMinimumSize(280, 232)
        self.surface = "#ffffff"
        self.accent = "#007aff"

    def set_dark_mode(self, dark: bool) -> None:
        self.surface = "#28282b" if dark else "#ffffff"
        self.accent = "#0a84ff" if dark else "#007aff"
        ink = "#f5f5f7" if dark else "#1d1d1f"
        muted = "#a1a1a6" if dark else "#6e6e73"
        hover = "#3b3b40" if dark else "#f0f0f5"

        role = QPalette.ColorRole
        pal = QPalette(self.palette())
        for grp, col in (
            (role.Window, self.surface),
            (role.Base, self.surface),
            (role.AlternateBase, self.surface),
            (role.Button, self.surface),
            (role.WindowText, ink),
            (role.Text, ink),
            (role.ButtonText, ink),
            (role.Highlight, self.accent),
            (role.HighlightedText, "#ffffff"),
        ):
            pal.setColor(grp, QColor(col))
        for d_role in (role.WindowText, role.Text, role.ButtonText):
            pal.setColor(QPalette.ColorGroup.Disabled, d_role, QColor(muted))

        popup = self.window()
        popup.setPalette(pal)
        popup.setAutoFillBackground(True)
        self.setPalette(pal)
        self.setAutoFillBackground(True)
        self.setStyleSheet(
            f"QWidget#qt_calendar_navigationbar {{ background: {self.surface}; }}"
            f"QAbstractItemView#qt_calendar_calendarview {{ background: {self.surface}; border: none; }}"
            f"QToolButton {{ background: {self.surface}; color: {ink}; border: none; border-radius: 5px; padding: 3px 6px; font-weight: 600; }}"
            f"QToolButton:hover {{ background: {hover}; }}"
            f"QSpinBox, QLineEdit, QMenu {{ background: {self.surface}; color: {ink}; }}"
            f"QMenu::item:selected {{ background: {hover}; }}"
        )
        weekend = QTextCharFormat()
        weekend.setForeground(QColor(ink))
        self.setWeekdayTextFormat(Qt.DayOfWeek.Saturday, weekend)
        self.setWeekdayTextFormat(Qt.DayOfWeek.Sunday, weekend)
        hdr_fmt = QTextCharFormat()
        hdr_fmt.setBackground(QColor(self.surface))
        hdr_fmt.setForeground(QColor(muted))
        self.setHeaderTextFormat(hdr_fmt)
        self.updateCells()

    def paintCell(self, painter, rect, date):
        if date != self.selectedDate():
            super().paintCell(painter, rect, date)
            return
        painter.save()
        painter.fillRect(rect, QColor(self.surface))
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self.accent))
        radius = min(12.0, (min(rect.width(), rect.height()) - 2.0) / 2.0)
        if radius > 0:
            painter.drawEllipse(QRectF(rect).center(), radius, radius)
        painter.setPen(QColor("#ffffff"))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.locale().toString(date.day()))
        painter.restore()


class MacSpinner(QWidget):
    """macOS spinning activity indicator (NSProgressIndicator .spinning / SwiftUI ProgressView())."""

    def __init__(self, size: int = 24, dark: bool = False, parent=None):
        super().__init__(parent)
        self.dark = dark
        self._step = 0
        self._app_nap = False
        self.setFixedSize(size, size)
        from PySide6.QtCore import QTimer
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    def _tick(self) -> None:
        self._step = (self._step + 1) % 12
        self.update()

    def set_dark_mode(self, dark: bool) -> None:
        self.dark = dark
        self.update()

    def set_app_nap(self, enabled: bool) -> None:
        self._app_nap = bool(enabled)
        if self._app_nap:
            self._timer.stop()
        elif self.isVisible() and not self._timer.isActive():
            self._timer.start(80)

    def showEvent(self, event):
        if not self._app_nap and not self._timer.isActive():
            self._timer.start(80)
        super().showEvent(event)

    def hideEvent(self, event):
        self._timer.stop()
        super().hideEvent(event)

    def paintEvent(self, event):
        import math
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        cx, cy = self.width() / 2.0, self.height() / 2.0
        r_in = self.width() * 0.22
        r_out = self.width() * 0.44
        base_rgb = (245, 245, 247) if self.dark else (29, 29, 31)
        for i in range(12):
            phase = (i - self._step) % 12
            alpha = int(45 + ((11 - phase) / 11.0) * 195)
            ang = (i * 30.0) * math.pi / 180.0
            pen = QPen(QColor(*base_rgb, alpha), max(1.6, self.width() * 0.085), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawLine(
                QPointF(cx + math.cos(ang) * r_in, cy + math.sin(ang) * r_in),
                QPointF(cx + math.cos(ang) * r_out, cy + math.sin(ang) * r_out),
            )
        p.end()


class _ColorWheelWidget(QWidget):
    """Interactive HSV Color Wheel for macOS NSColorPanel."""

    colorPicked = Signal(QColor)

    def __init__(self, initial: QColor, parent=None):
        super().__init__(parent)
        self.setFixedSize(164, 164)
        self._color = QColor(initial)
        self._brightness = max(0.0, min(1.0, self._color.valueF() if self._color.isValid() else 1.0))
        self._wheel_pm = None

    def set_brightness(self, val: float) -> None:
        self._brightness = max(0.0, min(1.0, val))
        h, s, _v, _a = self._color.getHsvF()
        if h < 0:
            h = 0.0
        self._color = QColor.fromHsvF(h, s, self._brightness)
        self.update()
        self.colorPicked.emit(self._color)

    def set_color_silent(self, col: QColor) -> None:
        if not col.isValid():
            return
        self._color = QColor(col)
        self._brightness = max(0.0, min(1.0, col.valueF()))
        self.update()

    _SHARED_WHEEL_PM = None

    def _build_wheel(self):
        if _ColorWheelWidget._SHARED_WHEEL_PM is not None:
            self._wheel_pm = _ColorWheelWidget._SHARED_WHEEL_PM
            return
        import math
        from PySide6.QtGui import QImage, QPixmap
        size = 164
        img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(0)
        cx = cy = size / 2.0
        rad = size / 2.0 - 4.0
        for y in range(size):
            dy = y - cy
            for x in range(size):
                dx = x - cx
                dist = math.hypot(dx, dy)
                if dist <= rad:
                    hue = (math.degrees(math.atan2(dy, dx)) + 360.0) % 360.0
                    sat = min(1.0, dist / rad)
                    c = QColor.fromHsvF(hue / 360.0, sat, 1.0)
                    img.setPixelColor(x, y, c)
        _ColorWheelWidget._SHARED_WHEEL_PM = QPixmap.fromImage(img)
        self._wheel_pm = _ColorWheelWidget._SHARED_WHEEL_PM

    def _pick_at(self, pos):
        import math
        cx = cy = self.width() / 2.0
        rad = self.width() / 2.0 - 4.0
        dx = pos.x() - cx
        dy = pos.y() - cy
        dist = math.hypot(dx, dy)
        hue = (math.degrees(math.atan2(dy, dx)) + 360.0) % 360.0
        sat = min(1.0, dist / rad)
        self._color = QColor.fromHsvF(hue / 360.0, sat, self._brightness)
        self.update()
        self.colorPicked.emit(self._color)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._pick_at(event.position())

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._pick_at(event.position())

    def paintEvent(self, event):
        import math
        if self._wheel_pm is None:
            self._build_wheel()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.drawPixmap(0, 0, self._wheel_pm)
        if self._brightness < 0.999:
            rad = self.width() / 2.0 - 4.0
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, int((1.0 - self._brightness) * 255)))
            p.drawEllipse(QPointF(self.width() / 2.0, self.height() / 2.0), rad, rad)
        h, s, _v, _a = self._color.getHsvF()
        if h < 0:
            h = 0.0
        rad = self.width() / 2.0 - 4.0
        ang = h * 2.0 * math.pi
        kx = self.width() / 2.0 + math.cos(ang) * (s * rad)
        ky = self.height() / 2.0 + math.sin(ang) * (s * rad)
        p.setPen(QPen(QColor("#ffffff"), 2.0))
        p.setBrush(self._color)
        p.drawEllipse(QPointF(kx, ky), 6.0, 6.0)
        p.end()


class MacColorPanel(QDialog):
    """macOS NSColorPanel-inspired picker with Wheel, RGB Sliders, and System Swatches."""

    colorSelected = Signal(QColor)

    _SWATCHES = [
        ("Blue", "#007aff"), ("Purple", "#af52de"), ("Pink", "#ff2d55"), ("Red", "#ff3b30"),
        ("Orange", "#ff9500"), ("Yellow", "#ffcc00"), ("Green", "#34c759"), ("Teal", "#5ac8fa"),
        ("Indigo", "#5856d6"), ("Graphite", "#8e8e93"), ("White", "#ffffff"), ("Black", "#1d1d1f"),
    ]

    def __init__(self, initial: QColor, title: str = "Colors", dark: bool = False, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title or "Colors")
        self.setFixedSize(296, 366)
        self._color = QColor(initial)
        self._updating = False

        bg = "#28282b" if dark else "#f2f2f7"
        fg = "#f5f5f7" if dark else "#1d1d1f"
        card = "#1c1c1e" if dark else "#ffffff"
        self.setStyleSheet(
            f"QDialog {{ background: {bg}; color: {fg}; }}"
            f"QLabel {{ color: {fg}; font-size: 12px; }}"
            f"QTabWidget::tab-bar {{ alignment: center; }}"
            f"QTabWidget::pane {{ border: 1px solid rgba(128,128,128,0.22); border-radius: 8px; background: {card}; padding: 8px; }}"
            f"QTabBar::tab {{ background: transparent; color: #8e8e93; padding: 4px 12px; border-radius: 6px; font-size: 11px; }}"
            f"QTabBar::tab:selected {{ background: {card}; color: {fg}; font-weight: 600; }}"
            f"QLineEdit {{ background: {card}; color: {fg}; border: 1px solid rgba(128,128,128,0.3); border-radius: 6px; padding: 3px 6px; }}"
            f"QSlider::groove:horizontal {{ background: rgba(128,128,128,0.28); height: 4px; border-radius: 2px; }}"
            f"QSlider::sub-page:horizontal {{ background: #007aff; height: 4px; border-radius: 2px; }}"
            f"QSlider::handle:horizontal {{ background: #ffffff; border: 1px solid rgba(0,0,0,0.24); width: 14px; height: 14px; margin: -5px 0; border-radius: 7px; }}"
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        top = QHBoxLayout()
        self._preview = QFrame()
        self._preview.setFixedSize(48, 28)
        self._hex_edit = QLineEdit(self._color.name())
        self._hex_edit.editingFinished.connect(self._on_hex)
        top.addWidget(self._preview)
        top.addWidget(self._hex_edit, 1)
        root.addLayout(top)

        tabs = QTabWidget()
        # Tab 1: Wheel + Vertical Brightness slider on the right (macOS NSColorPanel layout)
        w_tab = QWidget()
        wl = QHBoxLayout(w_tab)
        wl.setSpacing(12)
        wl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._wheel = _ColorWheelWidget(self._color)
        self._wheel.colorPicked.connect(self._set_color)
        wl.addWidget(self._wheel)
        self._bright_slider = QSlider(Qt.Orientation.Vertical)
        self._bright_slider.setRange(0, 100)
        self._bright_slider.setValue(int(round(self._color.valueF() * 100)))
        self._bright_slider.setFixedHeight(156)
        self._bright_slider.setStyleSheet(
            "QSlider::groove:vertical { width: 10px; border-radius: 5px; background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffffff, stop:1 #111111); border: 1px solid rgba(128,128,128,0.35); }"
            "QSlider::handle:vertical { background: #ffffff; border: 1px solid rgba(0,0,0,0.35); height: 12px; width: 16px; margin: 0 -4px; border-radius: 6px; }"
        )
        self._bright_slider.valueChanged.connect(lambda v: self._wheel.set_brightness(v / 100.0))
        wl.addWidget(self._bright_slider)
        tabs.addTab(w_tab, "Wheel")

        # Tab 2: RGB Sliders
        s_tab = QWidget()
        sl = QVBoxLayout(s_tab)
        self._rgb_sliders = {}
        for comp in ("R", "G", "B"):
            row = QHBoxLayout()
            row.addWidget(QLabel(comp))
            qs = QSlider(Qt.Orientation.Horizontal)
            qs.setRange(0, 255)
            qs.valueChanged.connect(self._on_rgb)
            self._rgb_sliders[comp] = qs
            row.addWidget(qs, 1)
            sl.addLayout(row)
        sl.addStretch(1)
        tabs.addTab(s_tab, "Sliders")

        # Tab 3: macOS Swatches / Crayons
        p_tab = QWidget()
        pl = QGridLayout(p_tab)
        pl.setSpacing(8)
        for idx, (cname, hx) in enumerate(self._SWATCHES):
            btn = QPushButton()
            btn.setToolTip(cname)
            btn.setFixedSize(42, 28)
            btn.setStyleSheet(f"background: {hx}; border: 1px solid rgba(128,128,128,0.4); border-radius: 6px;")
            btn.clicked.connect(lambda _c=False, h=hx: self._set_color(QColor(h)))
            pl.addWidget(btn, idx // 4, idx % 4)
        tabs.addTab(p_tab, "Palettes")

        root.addWidget(tabs, 1)

        # Quick macOS favorites swatch strip + Done button
        fav_row = QHBoxLayout()
        fav_row.setSpacing(5)
        for hx in ("#007aff", "#af52de", "#ff2d55", "#ff3b30", "#ff9500", "#ffcc00", "#34c759", "#8e8e93", "#ffffff", "#1d1d1f"):
            fb = QPushButton()
            fb.setToolTip(hx)
            fb.setFixedSize(16, 16)
            fb.setStyleSheet(f"background: {hx}; border: 1px solid rgba(128,128,128,0.4); border-radius: 4px;")
            fb.clicked.connect(lambda _c=False, h=hx: self._set_color(QColor(h)))
            fav_row.addWidget(fb)
        fav_row.addStretch(1)
        ok = QPushButton("Done")
        ok.setStyleSheet("background: #007aff; color: #ffffff; border: none; border-radius: 7px; padding: 4px 12px; font-weight: 600;")
        ok.clicked.connect(self.accept)
        fav_row.addWidget(ok)
        root.addLayout(fav_row)

        self._sync_ui()

    def _sync_ui(self):
        from PySide6.QtCore import QSignalBlocker
        self._updating = True
        self._preview.setStyleSheet(
            f"background: {self._color.name()}; border: 2px solid #ffffff; outline: 1px solid rgba(0,0,0,0.28); border-radius: 6px;"
        )
        self._hex_edit.setText(self._color.name())
        self._rgb_sliders["R"].setValue(self._color.red())
        self._rgb_sliders["G"].setValue(self._color.green())
        self._rgb_sliders["B"].setValue(self._color.blue())
        self._wheel.set_color_silent(self._color)
        h, s, _v, _a = self._color.getHsvF()
        pure_col = QColor.fromHsvF(0.0 if h < 0 else h, s, 1.0)
        self._bright_slider.setStyleSheet(
            f"QSlider::groove:vertical {{ width: 10px; border-radius: 5px; background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {pure_col.name()}, stop:1 #111111); border: 1px solid rgba(128,128,128,0.35); }}"
            "QSlider::handle:vertical { background: #ffffff; border: 1px solid rgba(0,0,0,0.35); height: 12px; width: 16px; margin: 0 -4px; border-radius: 6px; }"
        )
        with QSignalBlocker(self._bright_slider):
            self._bright_slider.setValue(int(round(self._color.valueF() * 100)))
        self._updating = False

    def _set_color(self, col: QColor):
        if col.isValid():
            self._color = QColor(col)
            self._sync_ui()
            self.colorSelected.emit(self._color)

    def _on_rgb(self):
        if self._updating:
            return
        self._set_color(QColor(
            self._rgb_sliders["R"].value(),
            self._rgb_sliders["G"].value(),
            self._rgb_sliders["B"].value(),
        ))

    def _on_hex(self):
        col = QColor(self._hex_edit.text().strip())
        if col.isValid():
            self._set_color(col)

    def selected_color(self) -> QColor:
        return self._color


class MacChartView(QWidget):
    """Native-look bar chart widget for SwiftCharts / DGCharts external libs."""

    def __init__(self, bars=None, dark: bool = False, parent=None):
        super().__init__(parent)
        self.bars = bars or [("__TEXT", 64.0), ("__DATA", 22.0), ("__LINKEDIT", 14.0)]
        self.dark = dark
        self._hover_bar = -1
        self._bar_rects = []
        self.setMouseTracking(True)
        self.setMinimumHeight(190)

    def mouseMoveEvent(self, event):
        pos = event.position()
        hit = -1
        for idx, r in enumerate(self._bar_rects):
            if r.contains(pos):
                hit = idx
                break
        if hit != self._hover_bar:
            self._hover_bar = hit
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self._hover_bar = -1
        self.update()
        super().leaveEvent(event)

    def set_dark_mode(self, dark: bool) -> None:
        self.dark = dark
        self.update()

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            w, h = float(self.width()), float(self.height())
            bg = QColor(255, 255, 255, 14) if self.dark else QColor("#ffffff")
            bdr = QColor(255, 255, 255, 28) if self.dark else QColor(0, 0, 0, 22)
            p.setBrush(bg)
            p.setPen(QPen(bdr, 1.0))
            p.drawRoundedRect(QRectF(0.5, 0.5, w - 1.0, h - 1.0), 10.0, 10.0)

            pad_l, pad_r, pad_t, pad_b = 22.0, 22.0, 18.0, 28.0
            plot_w = max(40.0, w - pad_l - pad_r)
            plot_h = max(40.0, h - pad_t - pad_b)
            safe_bars = []
            for item in (self.bars or []):
                try:
                    k, v = item
                    fv = float(v)
                    if not (fv == fv) or fv == float("inf") or fv == float("-inf"):
                        fv = 0.0
                    safe_bars.append((str(k), max(0.0, fv)))
                except Exception:
                    continue
            if not safe_bars:
                safe_bars = [("N/A", 0.0)]
            max_val = max([v for _k, v in safe_bars]) or 1.0

            grid_pen = QPen(QColor(128, 128, 128, 35), 1.0)
            p.setPen(grid_pen)
            for g in range(4):
                gy = pad_t + (plot_h * g / 3.0)
                p.drawLine(QPointF(pad_l, gy), QPointF(pad_l + plot_w, gy))

            n = max(1, len(safe_bars))
            slot = plot_w / n
            bw = min(44.0, slot * 0.52)
            bar_col = QColor("#0a84ff") if self.dark else QColor("#007aff")
            txt_col = QColor("#e5e9f0") if self.dark else QColor("#1d1d1f")
            sub_col = QColor("#9ea8ba") if self.dark else QColor("#6e6e73")

            font = p.font()
            font.setPointSize(9)
            p.setFont(font)

            self._bar_rects = []
            for idx, (label, val) in enumerate(safe_bars):
                bh = (val / max_val) * (plot_h - 14.0)
                bx = pad_l + idx * slot + (slot - bw) / 2.0
                by = pad_t + plot_h - bh
                b_rect = QRectF(bx, by, bw, bh)
                self._bar_rects.append(b_rect)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(bar_col.lighter(118) if idx == self._hover_bar else bar_col)
                p.drawRoundedRect(b_rect, 5.0, 5.0)

                p.setPen(sub_col)
                p.drawText(QRectF(bx - 16.0, by - 16.0, bw + 32.0, 14.0), Qt.AlignmentFlag.AlignCenter, f"{val:g}")
                p.setPen(txt_col)
                p.drawText(QRectF(bx - 18.0, pad_t + plot_h + 4.0, bw + 36.0, 18.0), Qt.AlignmentFlag.AlignCenter, label)


class MacLottieView(QWidget):
    """Vector animated widget emulating LottieView / LottieAnimationView."""

    def __init__(self, anim_name: str = "pulse", dark: bool = False, parent=None):
        super().__init__(parent)
        self.anim_name = anim_name
        self.dark = dark
        self._phase = 0.0
        self._playing = True
        self._app_nap = False
        self.setFixedSize(116, 116)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(f"Lottie: {anim_name} (click to pause/play)")
        from PySide6.QtCore import QTimer
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    def _tick(self) -> None:
        if self._playing:
            self._phase = (self._phase + 0.05) % 1.0
            self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._playing = not self._playing
            if self._playing and not self._app_nap:
                if not self._timer.isActive():
                    self._timer.start(33)
            else:
                self._timer.stop()
            self.update()

    def hideEvent(self, event):
        self._timer.stop()
        super().hideEvent(event)

    def showEvent(self, event):
        if self._playing and not self._app_nap and not self._timer.isActive():
            self._timer.start(33)
        super().showEvent(event)

    def set_dark_mode(self, dark: bool) -> None:
        self.dark = dark
        self.update()

    def set_app_nap(self, enabled: bool) -> None:
        self._app_nap = bool(enabled)
        if self._app_nap:
            self._timer.stop()
        elif self._playing and self.isVisible() and not self._timer.isActive():
            self._timer.start(33)

    def paintEvent(self, event):
        import math
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        cx, cy = self.width() / 2.0, self.height() / 2.0
        accent = QColor("#0a84ff") if self.dark else QColor("#007aff")

        # Concentric Lottie pulse rings
        for ring in range(2):
            t = (self._phase + ring * 0.5) % 1.0
            rad = 18.0 + t * 34.0
            alpha = int((1.0 - t) * 160)
            c = QColor(accent)
            c.setAlpha(alpha)
            p.setPen(QPen(c, 2.2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QPointF(cx, cy), rad, rad)

        # Center rotating geometric core
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(accent)
        p.drawEllipse(QPointF(cx, cy), 18.0, 18.0)

        ang = self._phase * 2.0 * math.pi
        p.setPen(QPen(QColor("#ffffff"), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(
            QPointF(cx - math.cos(ang) * 7.0, cy - math.sin(ang) * 7.0),
            QPointF(cx + math.cos(ang) * 7.0, cy + math.sin(ang) * 7.0),
        )
        p.end()


class MacLevelIndicator(QWidget):
    """Discrete macOS NSLevelIndicator segmented bar."""

    levelChanged = Signal(int)

    def __init__(self, value: int = 3, max_value: int = 5, dark: bool = False, parent=None):
        super().__init__(parent)
        self.max_value = max(1, min(12, int(max_value)))
        self.value = max(0, min(self.max_value, int(value)))
        self.dark = dark
        self.setFixedSize(self.max_value * 22 + 4, 20)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_dark_mode(self, dark: bool) -> None:
        self.dark = dark
        self.update()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Down):
            self.value = max(0, self.value - 1)
            self.update()
            self.levelChanged.emit(self.value)
            return
        if event.key() in (Qt.Key.Key_Right, Qt.Key.Key_Up):
            self.value = min(self.max_value, self.value + 1)
            self.update()
            self.levelChanged.emit(self.value)
            return
        super().keyPressEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            gap = 3.0
            seg_w = (self.width() - 4.0 - gap * (self.max_value - 1)) / self.max_value
            idx = int((event.position().x() - 2.0) // (seg_w + gap)) + 1
            self.value = max(0, min(self.max_value, idx))
            self.update()
            self.levelChanged.emit(self.value)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        gap = 3.0
        seg_w = (self.width() - 4.0 - gap * (self.max_value - 1)) / self.max_value
        off_col = QColor(255, 255, 255, 32) if self.dark else QColor(0, 0, 0, 26)
        for i in range(self.max_value):
            x = 2.0 + i * (seg_w + gap)
            r = QRectF(x, 3.0, seg_w, self.height() - 6.0)
            if i < self.value:
                if i >= self.max_value - 1:
                    col = QColor("#ff3b30")
                elif i >= self.max_value - 2:
                    col = QColor("#ff9f0a")
                else:
                    col = QColor("#30d158") if self.dark else QColor("#34c759")
            else:
                col = off_col
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(col)
            p.drawRoundedRect(r, 3.0, 3.0)
        p.end()


class MacPathControl(QWidget):
    """Interactive macOS NSPathControl breadcrumb bar."""

    segmentClicked = Signal(str)

    def __init__(self, path_str: str = "/Users/Demo/Projects", dark: bool = False, parent=None):
        super().__init__(parent)
        self.dark = dark
        parts = [p for p in (path_str or "/Users/Demo").split("/") if p]
        self.segments = ["Macintosh HD"] + parts
        self._buttons = []
        self._chevrons = []
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 2, 6, 2)
        lay.setSpacing(2)
        for idx, seg in enumerate(self.segments):
            if idx > 0:
                ch = QLabel("›")
                self._chevrons.append(ch)
                lay.addWidget(ch)
            b = QPushButton(seg)
            b.setFlat(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, s=seg: self.segmentClicked.emit(s))
            self._buttons.append(b)
            lay.addWidget(b)
        lay.addStretch(1)
        self.set_dark_mode(dark)

    def set_dark_mode(self, dark: bool) -> None:
        self.dark = dark
        txt = "#e5e9f0" if dark else "#1d1d1f"
        hov = "#0a84ff" if dark else "#007aff"
        muted = "#8e8e93"
        for i, b in enumerate(self._buttons):
            wt = "600" if i == len(self._buttons) - 1 else "400"
            b.setStyleSheet(f"QPushButton {{ background: transparent; border: none; color: {txt}; font-size: 12px; font-weight: {wt}; padding: 2px 4px; }} QPushButton:hover {{ color: {hov}; }}")
        for ch in self._chevrons:
            ch.setStyleSheet(f"color: {muted}; font-size: 13px; background: transparent;")


class MacTokenField(QWidget):
    """macOS NSTokenField with removable pill tokens and inline input."""

    tokensChanged = Signal(list)

    def __init__(self, tokens=None, dark: bool = False, parent=None):
        super().__init__(parent)
        self.dark = dark
        self.tokens = list(["SwiftUI", "AppKit"] if tokens is None else tokens)
        self._lay = QHBoxLayout(self)
        self._lay.setContentsMargins(6, 4, 6, 4)
        self._lay.setSpacing(4)
        self._input = QLineEdit()
        self._input.setPlaceholderText("Add token...")
        self._input.returnPressed.connect(self._add_from_input)
        self._rebuild()

    def set_dark_mode(self, dark: bool) -> None:
        self.dark = dark
        self._rebuild()

    def _add_from_input(self):
        val = self._input.text().strip().rstrip(",")
        if val and val not in self.tokens:
            self.tokens.append(val)
            self._input.clear()
            self._rebuild()
            self.tokensChanged.emit(list(self.tokens))

    def _remove_token(self, tok: str):
        if tok in self.tokens:
            self.tokens.remove(tok)
            self._rebuild()
            self.tokensChanged.emit(list(self.tokens))

    def _rebuild(self):
        while self._lay.count():
            item = self._lay.takeAt(0)
            w = item.widget()
            if w and w is not self._input:
                w.deleteLater()
        pill_bg = "rgba(10,132,255,0.28)" if self.dark else "rgba(0,122,255,0.14)"
        pill_fg = "#64b5ff" if self.dark else "#0066cc"
        for tok in self.tokens:
            b = QPushButton(f"{tok}  ×")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(f"QPushButton {{ background: {pill_bg}; color: {pill_fg}; border: none; border-radius: 6px; padding: 2px 7px; font-size: 11px; font-weight: 600; }}")
            b.clicked.connect(lambda _=False, t=tok: self._remove_token(t))
            self._lay.addWidget(b)
        self._input.setStyleSheet(f"border: none; background: transparent; color: {'#f5f5f7' if self.dark else '#1d1d1f'}; font-size: 12px; min-width: 70px;")
        self._lay.addWidget(self._input, 1)
