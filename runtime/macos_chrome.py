"""Shared macOS 27 Golden Gate window chrome widgets (traffic lights with hover glyphs & Wayland drag)."""

from PySide6.QtCore import QEasingCurve, QEvent, QPoint, QPointF, QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import (
    QColor,
    QConicalGradient,
    QFont,
    QGuiApplication,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
    QPixmap,
    QTextCharFormat,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractSpinBox,
    QCalendarWidget,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QSlider,
    QSpinBox,
    QStyle,
    QStyleOptionSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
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
        rad = 5.6 if self.isDown() else 6.0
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


def _format_mac_color_hex(c: QColor, supports_opacity: bool) -> str:
    if not c.isValid():
        return "#007aff"
    if supports_opacity and c.alpha() < 255:
        return c.name(QColor.NameFormat.HexArgb)
    return c.name(QColor.NameFormat.HexRgb)


def _draw_checkerboard(p: QPainter, r: QRectF, radius: float = 4.0) -> None:
    sq = 5
    w = max(1, int(round(r.width() + 0.49)))
    h = max(1, int(round(r.height() + 0.49)))
    tile = QImage(w * 2, h * 2, QImage.Format.Format_ARGB32_Premultiplied)
    tile.setDevicePixelRatio(2.0)
    tile.fill(Qt.GlobalColor.transparent)
    tp = QPainter(tile)
    tp.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    clip = QPainterPath()
    clip.addRoundedRect(QRectF(0, 0, r.width(), r.height()), radius, radius)
    tp.fillPath(clip, QColor(255, 255, 255))
    tp.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    gray = QColor(212, 212, 216)
    for y in range(0, h, sq):
        for x in range(0, w, sq):
            is_odd = ((x // sq + y // sq) % 2) == 1
            tp.fillRect(QRectF(x, y, sq, sq), gray if is_odd else QColor(255, 255, 255))
    tp.end()
    p.drawImage(r, tile)


class _ColorWheelWidget(QWidget):
    """Interactive HiDPI premultiplied HSV Color Wheel for macOS NSColorPanel."""

    colorPicked = Signal(QColor)

    def __init__(self, initial: QColor, parent=None):
        super().__init__(parent)
        self.setFixedSize(184, 184)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self._color = QColor(initial) if initial.isValid() else QColor("#007aff")
        h, s, v, _a = self._color.getHsvF()
        self._hue = 210.0 if h < 0 else h * 360.0
        self._sat = s
        self._val = v
        self._dragging = False
        self._wheel_img = None

    def set_hsv(self, h: float, s: float, v: float) -> None:
        self._hue = max(0.0, min(359.9, h))
        self._sat = max(0.0, min(1.0, s))
        self._val = max(0.0, min(1.0, v))
        self.update()

    def _ensure_wheel_image(self):
        import math
        dpr = max(2.0, float(self.devicePixelRatioF()) * 2.0)
        sz = self.width() - 12
        px = int(round(sz * dpr))
        if self._wheel_img is not None and self._wheel_img.width() == px:
            return
        img = QImage(px, px, QImage.Format.Format_ARGB32_Premultiplied)
        img.setDevicePixelRatio(dpr)
        img.fill(Qt.GlobalColor.transparent)
        rad = px * 0.5
        aa = 1.8 * dpr
        for y in range(px):
            dy = rad - y
            for x in range(px):
                dx = x - rad
                d = math.hypot(dx, dy)
                if d <= rad:
                    deg = math.degrees(math.atan2(dy, dx))
                    if deg < 0:
                        deg += 360.0
                    s = max(0.0, min(1.0, d / rad))
                    c = QColor.fromHsvF(deg / 360.0, s, 1.0)
                    if d > rad - aa:
                        a = int(max(0.0, min(1.0, (rad - d) / aa)) * 255.0)
                        c.setAlpha(a)
                    r_p = (c.red() * c.alpha() + 127) // 255
                    g_p = (c.green() * c.alpha() + 127) // 255
                    b_p = (c.blue() * c.alpha() + 127) // 255
                    img.setPixel(x, y, (c.alpha() << 24) | (r_p << 16) | (g_p << 8) | b_p)
                else:
                    img.setPixel(x, y, 0)
        self._wheel_img = img

    def _pick_at(self, pos):
        import math
        r = QRectF(6, 6, self.width() - 12, self.height() - 12)
        rad = r.width() * 0.5
        dx = pos.x() - r.center().x()
        dy = r.center().y() - pos.y()
        d = math.hypot(dx, dy)
        s = max(0.0, min(1.0, d / rad))
        deg = math.degrees(math.atan2(dy, dx))
        if deg < 0:
            deg += 360.0
        self._hue = deg
        self._sat = s
        self._color = QColor.fromHsvF(deg / 360.0, s, self._val)
        self.update()
        self.colorPicked.emit(self._color)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._pick_at(event.position())
            event.accept()

    def mouseMoveEvent(self, event):
        if self._dragging:
            self._pick_at(event.position())
            event.accept()

    def mouseReleaseEvent(self, _event):
        self._dragging = False

    def paintEvent(self, _event):
        import math
        self._ensure_wheel_image()
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform, True)
        r = QRectF(6, 6, self.width() - 12, self.height() - 12)
        p.drawImage(r, self._wheel_img)
        if self._val < 0.999:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, int((1.0 - self._val) * 255)))
            p.drawEllipse(r)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(0, 0, 0, 18), 0.75))
        p.drawEllipse(r.adjusted(0.25, 0.25, -0.25, -0.25))

        rad_ang = self._hue * math.pi / 180.0
        dist = self._sat * (r.width() * 0.5)
        pt = QPointF(r.center().x() + dist * math.cos(rad_ang), r.center().y() - dist * math.sin(rad_ang))
        p.setPen(QPen(QColor(0, 0, 0, 140), 2.5))
        p.drawEllipse(pt, 5.5, 5.5)
        p.setPen(QPen(Qt.GlobalColor.white, 1.8))
        p.drawEllipse(pt, 5.5, 5.5)
        p.end()


class _MacGradientSlider(QWidget):
    valueChanged = Signal(int)

    def __init__(self, min_val: int, max_val: int, parent=None):
        super().__init__(parent)
        self._min = min_val
        self._max = max_val
        self._val = max_val
        self._dragging = False
        self._checkerboard = False
        self._rainbow = False
        self._start_color = QColor(Qt.GlobalColor.black)
        self._end_color = QColor(Qt.GlobalColor.white)
        self.setFixedHeight(20)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_range(self, min_val: int, max_val: int) -> None:
        self._min = min_val
        self._max = max_val
        self.update()

    def set_value(self, v: int) -> None:
        self._val = max(self._min, min(self._max, v))
        self.update()

    def value(self) -> int:
        return self._val

    def set_gradient(self, start_c: QColor, end_c: QColor, checkerboard: bool = False) -> None:
        self._start_color = QColor(start_c)
        self._end_color = QColor(end_c)
        self._checkerboard = checkerboard
        self._rainbow = False
        self.update()

    def set_rainbow(self, enabled: bool) -> None:
        self._rainbow = enabled
        self._checkerboard = False
        self.update()

    def _update_from_x(self, x: float) -> None:
        left = 7.0
        w = max(1.0, float(self.width()) - 14.0)
        ratio = max(0.0, min(1.0, (x - left) / w))
        nv = self._min + int(round(ratio * (self._max - self._min)))
        if nv != self._val:
            self._val = nv
            self.update()
            self.valueChanged.emit(self._val)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._update_from_x(event.position().x())
            event.accept()

    def mouseMoveEvent(self, event):
        if self._dragging:
            self._update_from_x(event.position().x())
            event.accept()

    def mouseReleaseEvent(self, _event):
        self._dragging = False

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        track = QRectF(7, (self.height() - 6.0) * 0.5, self.width() - 14, 6.0)
        clip = QPainterPath()
        clip.addRoundedRect(track, 3.0, 3.0)

        p.save()
        p.setClipPath(clip)
        if self._checkerboard:
            sq = 4
            p.fillRect(track, Qt.GlobalColor.white)
            g = QColor(200, 200, 200)
            y = int(track.top())
            while y < int(track.bottom()):
                x = int(track.left())
                while x < int(track.right()):
                    if (((x - int(track.left())) // sq + (y - int(track.top())) // sq) % 2) == 1:
                        p.fillRect(QRectF(x, y, sq, sq), g)
                    x += sq
                y += sq
        grad = QLinearGradient(track.left(), 0, track.right(), 0)
        if self._rainbow:
            for pos, hx in ((0.0, "#ff0000"), (0.17, "#ffff00"), (0.33, "#00ff00"),
                            (0.50, "#00ffff"), (0.67, "#0000ff"), (0.83, "#ff00ff"), (1.0, "#ff0000")):
                grad.setColorAt(pos, QColor(hx))
        else:
            grad.setColorAt(0.0, self._start_color)
            grad.setColorAt(1.0, self._end_color)
        p.fillRect(track, grad)
        p.restore()

        p.setPen(QPen(QColor(0, 0, 0, 42), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(clip)

        ratio = (self._val - self._min) / float(self._max - self._min) if self._max > self._min else 0.0
        kc = QPointF(track.left() + ratio * track.width(), track.center().y())
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 35))
        p.drawEllipse(kc + QPointF(0, 1.0), 7.2, 7.2)
        p.setBrush(Qt.GlobalColor.white)
        p.setPen(QPen(QColor(0, 0, 0, 70), 1.0))
        p.drawEllipse(kc, 6.8, 6.8)
        p.end()


class _MacPanelPopUpButton(QWidget):
    currentIndexChanged = Signal(int)

    def __init__(self, items: list[str], parent=None):
        super().__init__(parent)
        self._items = items
        self._idx = 0
        self._pressed = False
        self.setFixedHeight(26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -1.5)
        pill = QPainterPath()
        pill.addRoundedRect(r, 6.0, 6.0)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 18))
        p.drawRoundedRect(r.translated(0, 1.0), 6.0, 6.0)

        p.setBrush(QColor("#ececef") if self._pressed else QColor("#ffffff"))
        p.setPen(QPen(QColor(0, 0, 0, 42), 1.0))
        p.drawPath(pill)

        badge = QRectF(r.right() - 21.0, r.top() + 3.0, 18.0, r.height() - 6.0)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#007aff"))
        p.drawRoundedRect(badge, 4.5, 4.5)

        c = badge.center()
        p.setPen(QPen(Qt.GlobalColor.white, 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.setBrush(Qt.BrushStyle.NoBrush)
        up = QPainterPath()
        up.moveTo(c.x() - 3.0, c.y() - 1.5)
        up.lineTo(c.x(), c.y() - 4.3)
        up.lineTo(c.x() + 3.0, c.y() - 1.5)
        p.drawPath(up)
        dn = QPainterPath()
        dn.moveTo(c.x() - 3.0, c.y() + 1.5)
        dn.lineTo(c.x(), c.y() + 4.3)
        dn.lineTo(c.x() + 3.0, c.y() + 1.5)
        p.drawPath(dn)

        text_r = QRectF(r.left() + 10.0, r.top(), r.width() - 36.0, r.height())
        p.setPen(QColor("#1d1d1f"))
        f = self.font()
        f.setPointSize(11)
        f.setWeight(QFont.Weight.Medium)
        p.setFont(f)
        lbl = self._items[self._idx] if 0 <= self._idx < len(self._items) else ""
        p.drawText(text_r, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, lbl)
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed = True
            self.update()
            self._open_popup()
            self._pressed = False
            self.update()
            event.accept()

    def _open_popup(self):
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { background: rgba(250,250,252,0.98); border: 1px solid rgba(0,0,0,0.16); border-radius: 9px; padding: 4px; }"
            "QMenu::item { padding: 5px 18px 5px 10px; border-radius: 6px; color: #1d1d1f; font-size: 12px; }"
            "QMenu::item:selected { background: #007aff; color: #ffffff; }"
        )
        for i, item in enumerate(self._items):
            t = ("✓  " if i == self._idx else "    ") + item
            act = menu.addAction(t)
            act.triggered.connect(lambda _c=False, idx=i: self._select(idx))
        menu.setMinimumWidth(self.width())
        menu.exec(self.mapToGlobal(QPoint(0, self.height() + 2)))

    def _select(self, idx: int):
        if self._idx != idx:
            self._idx = idx
            self.update()
            self.currentIndexChanged.emit(idx)


class MacColorPanel(QDialog):
    """Golden Gate NSColorPanel-faithful floating utility picker."""

    colorSelected = Signal(QColor)
    activationChanged = Signal(bool)

    def __init__(self, initial: QColor, title: str = "Colors", dark: bool = False, supports_opacity: bool = True, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title or "Colors")
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(284, 412)

        self._color = QColor(initial) if initial.isValid() else QColor("#007aff")
        self._supports_opacity = supports_opacity
        self._syncing = False
        self._slider_space = 0
        self._next_fav_idx = 0
        self._sampling_screen = False
        self._last_app_active = True

        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 8, 8, 8)
        card = QFrame(self)
        card.setObjectName("macColorPanelCard")
        card.setStyleSheet(
            "#macColorPanelCard { background: #f2f2f4; border: 1px solid rgba(0,0,0,0.18); border-radius: 12px; }"
            "QLabel { color: #1d1d1f; font-size: 12px; }"
            "QLineEdit { background: #ffffff; color: #1d1d1f; border: 1px solid rgba(0,0,0,0.16); border-radius: 6px; padding: 3px 8px; font-family: monospace; font-size: 12px; }"
            "QLineEdit:focus { border: 1.5px solid #007aff; }"
        )
        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(22)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(0, 0, 0, 80))
        card.setGraphicsEffect(shadow)
        outer.addWidget(card)

        lay = QVBoxLayout(card)
        lay.setContentsMargins(12, 8, 12, 12)
        lay.setSpacing(8)

        title_row = QHBoxLayout()
        title_row.setContentsMargins(0, 0, 0, 0)
        self._close_dot = TrafficLightButton("#FF5F57", "#E0443E", "x", "#4D0000", "Close", card)
        self._close_dot.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self._close_dot.setMouseTracking(True)
        self._close_dot.installEventFilter(self)
        self._close_dot.clicked.connect(self.hide)
        self._title_lbl = QLabel(title or "Colors", card)
        self._title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._title_lbl.setStyleSheet("font-weight: 600; font-size: 12px; color: #1d1d1f;")
        title_row.addWidget(self._close_dot)
        title_row.addStretch(1)
        title_row.addWidget(self._title_lbl)
        title_row.addStretch(1)
        title_row.addSpacing(12)
        lay.addLayout(title_row)

        mode_seg = QHBoxLayout()
        mode_seg.setSpacing(4)
        self._mode_btns = []
        for i, name in enumerate(("Wheel", "Sliders", "Palettes")):
            b = QPushButton(name, card)
            b.setCheckable(True)
            b.setChecked(i == 0)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(
                "QPushButton { background: transparent; color: #3c3c43; border: none; border-radius: 6px; padding: 4px 10px; font-size: 11px; font-weight: 500; }"
                "QPushButton:checked { background: #ffffff; color: #1d1d1f; border: 1px solid rgba(0,0,0,0.12); }"
            )
            b.clicked.connect(lambda _c=False, idx=i: self._set_mode(idx))
            self._mode_btns.append(b)
            mode_seg.addWidget(b)
        lay.addLayout(mode_seg)

        pages = QWidget(card)
        page_host = QVBoxLayout(pages)
        page_host.setContentsMargins(0, 0, 0, 0)

        self._page_wheel = QWidget(pages)
        pw_lay = QVBoxLayout(self._page_wheel)
        pw_lay.setContentsMargins(0, 0, 0, 0)
        pw_lay.setSpacing(6)
        self._wheel = _ColorWheelWidget(self._color, self._page_wheel)
        pw_lay.addWidget(self._wheel, 0, Qt.AlignmentFlag.AlignHCenter)
        val_row = QHBoxLayout()
        val_row.addWidget(QLabel("Brightness", self._page_wheel))
        self._val_slider = _MacGradientSlider(0, 100, self._page_wheel)
        val_row.addWidget(self._val_slider, 1)
        pw_lay.addLayout(val_row)
        page_host.addWidget(self._page_wheel)

        self._page_sliders = QWidget(pages)
        ps_lay = QVBoxLayout(self._page_sliders)
        ps_lay.setContentsMargins(0, 4, 0, 4)
        ps_lay.setSpacing(8)
        self._space_btn = _MacPanelPopUpButton(["RGB Sliders", "HSB Sliders", "Grayscale"], self._page_sliders)
        ps_lay.addWidget(self._space_btn)

        self._c_lbls, self._c_sliders, self._c_vals = [], [], []
        for cname in ("Red", "Green", "Blue"):
            row = QHBoxLayout()
            nl = QLabel(cname, self._page_sliders)
            nl.setFixedWidth(56)
            sl = _MacGradientSlider(0, 255, self._page_sliders)
            vl = QLabel("255", self._page_sliders)
            vl.setFixedWidth(36)
            vl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            vl.setStyleSheet("background: #ffffff; border: 1px solid rgba(0,0,0,0.14); border-radius: 5px; padding: 2px 4px; font-size: 11px;")
            row.addWidget(nl)
            row.addWidget(sl, 1)
            row.addWidget(vl)
            ps_lay.addLayout(row)
            self._c_lbls.append(nl)
            self._c_sliders.append(sl)
            self._c_vals.append(vl)

        hex_row = QHBoxLayout()
        hex_row.addWidget(QLabel("Hex Color #", self._page_sliders))
        self._hex_edit = QLineEdit(self._page_sliders)
        self._hex_edit.setPlaceholderText("007aff")
        hex_row.addWidget(self._hex_edit, 1)
        ps_lay.addLayout(hex_row)
        ps_lay.addStretch(1)
        self._page_sliders.hide()
        page_host.addWidget(self._page_sliders)

        self._page_palettes = QWidget(pages)
        pp_grid = QGridLayout(self._page_palettes)
        pp_grid.setContentsMargins(4, 8, 4, 8)
        pp_grid.setSpacing(6)
        crayons = [
            "#ff3b30", "#ff9500", "#ffcc00", "#34c759", "#00c7be", "#007aff",
            "#5856d6", "#af52de", "#ff2d55", "#a2845e", "#8e8e93", "#1d1d1f",
            "#ff6961", "#ffb340", "#ffd426", "#30d158", "#66d4cf", "#409cff",
            "#7d7aff", "#da8fff", "#ff6482", "#c7a987", "#d1d1d6", "#ffffff",
        ]
        for i, hx in enumerate(crayons):
            b = QPushButton(self._page_palettes)
            b.setFixedSize(33, 26)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(f"background: {hx}; border: 1px solid rgba(0,0,0,0.2); border-radius: 6px;")
            b.clicked.connect(lambda _c=False, col_hx=hx: self._pick_palette(col_hx))
            pp_grid.addWidget(b, i // 6, i % 6)
        self._page_palettes.hide()
        page_host.addWidget(self._page_palettes)
        lay.addWidget(pages, 1)

        self._opacity_row = QWidget(card)
        op_lay = QHBoxLayout(self._opacity_row)
        op_lay.setContentsMargins(0, 0, 0, 0)
        op_lay.addWidget(QLabel("Opacity", self._opacity_row))
        self._opacity_slider = _MacGradientSlider(0, 255, self._opacity_row)
        self._opacity_lbl = QLabel("100%", self._opacity_row)
        self._opacity_lbl.setFixedWidth(40)
        self._opacity_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._opacity_lbl.setStyleSheet("background: #ffffff; border: 1px solid rgba(0,0,0,0.14); border-radius: 5px; padding: 2px 4px; font-size: 11px;")
        op_lay.addWidget(self._opacity_slider, 1)
        op_lay.addWidget(self._opacity_lbl)
        lay.addWidget(self._opacity_row)

        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(5)
        self._preview_chip = QLabel(card)
        self._preview_chip.setFixedSize(34, 24)
        bottom_row.addWidget(self._preview_chip)

        eye_btn = QPushButton("⌖", card)
        eye_btn.setFixedSize(22, 22)
        eye_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        eye_btn.setToolTip("Sample color from screen (Eyedropper)")
        eye_btn.setStyleSheet("QPushButton { background: #ffffff; color: #1d1d1f; border: 1px solid rgba(0,0,0,0.18); border-radius: 5px; font-size: 13px; }")
        eye_btn.clicked.connect(self._start_eyedropper)
        bottom_row.addWidget(eye_btn)

        add_fav = QPushButton("+", card)
        add_fav.setFixedSize(22, 22)
        add_fav.setCursor(Qt.CursorShape.PointingHandCursor)
        add_fav.setToolTip("Save current color to Favorites")
        add_fav.setStyleSheet("QPushButton { background: #ffffff; color: #1d1d1f; border: 1px solid rgba(0,0,0,0.18); border-radius: 5px; font-weight: 600; }")
        add_fav.clicked.connect(self._save_favorite)
        bottom_row.addWidget(add_fav)

        self._fav_colors = [QColor(h) for h in ("#007aff", "#34c759", "#ff9500", "#ff3b30", "#af52de", "#ffffff")]
        self._fav_btns = []
        for i, fc in enumerate(self._fav_colors):
            fb = QPushButton(card)
            fb.setFixedSize(22, 22)
            fb.setCursor(Qt.CursorShape.PointingHandCursor)
            fb.setStyleSheet(f"background: {fc.name()}; border: 1px solid rgba(0,0,0,0.2); border-radius: 4px;")
            fb.clicked.connect(lambda _c=False, idx=i: self._pick_fav(idx))
            self._fav_btns.append(fb)
            bottom_row.addWidget(fb)
        bottom_row.addStretch(1)
        lay.addLayout(bottom_row)

        self._wheel.colorPicked.connect(self._on_wheel_picked)
        self._val_slider.valueChanged.connect(self._on_val_changed)
        self._space_btn.currentIndexChanged.connect(self._on_space_changed)
        for sl in self._c_sliders:
            sl.valueChanged.connect(self._on_channel_changed)
        self._opacity_slider.valueChanged.connect(self._on_opacity_changed)
        self._hex_edit.editingFinished.connect(self._on_hex)

        self.configure(self._color, self._supports_opacity)

    def configure(self, c: QColor, supports_opacity: bool) -> None:
        self._supports_opacity = supports_opacity
        self._opacity_row.setVisible(supports_opacity)
        self._apply_color(c, emit_signal=False)
        self.sync_focus_appearance(True)

    def sync_focus_appearance(self, app_active: bool) -> None:
        if self._last_app_active == app_active:
            return
        self._last_app_active = app_active
        self._close_dot.set_active_mix(1.0 if app_active else 0.0)
        self._title_lbl.setStyleSheet(
            f"font-weight: 600; font-size: 12px; color: {'#1d1d1f' if app_active else '#8e8e93'};"
        )

    def selected_color(self) -> QColor:
        return self._color

    def _set_mode(self, m: int) -> None:
        for i, b in enumerate(self._mode_btns):
            b.setChecked(i == m)
        self._page_wheel.setVisible(m == 0)
        self._page_sliders.setVisible(m == 1)
        self._page_palettes.setVisible(m == 2)

    def _start_eyedropper(self) -> None:
        self._sampling_screen = True
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.grabMouse(Qt.CursorShape.CrossCursor)

    def _save_favorite(self) -> None:
        self._fav_colors[self._next_fav_idx] = QColor(self._color)
        self._fav_btns[self._next_fav_idx].setStyleSheet(
            f"background: {self._color.name(QColor.NameFormat.HexArgb)}; border: 1px solid rgba(0,0,0,0.22); border-radius: 4px;"
        )
        self._next_fav_idx = (self._next_fav_idx + 1) % 6

    def _pick_fav(self, idx: int) -> None:
        c = QColor(self._fav_colors[idx])
        if not self._supports_opacity:
            c.setAlpha(255)
        self._apply_color(c, emit_signal=True)

    def _pick_palette(self, hx: str) -> None:
        c = QColor(hx)
        c.setAlpha(self._opacity_slider.value() if self._supports_opacity else 255)
        self._apply_color(c, emit_signal=True)

    def _on_wheel_picked(self, c: QColor) -> None:
        out = QColor(c)
        out.setAlpha(self._opacity_slider.value() if self._supports_opacity else 255)
        self._apply_color(out, emit_signal=True)

    def _on_val_changed(self, val: int) -> None:
        if self._syncing:
            return
        h, s, _v, _a = self._color.getHsvF()
        c = QColor.fromHsvF(0.0 if h < 0 else h, s, val / 100.0)
        c.setAlpha(self._opacity_slider.value() if self._supports_opacity else 255)
        self._apply_color(c, emit_signal=True)

    def _on_space_changed(self, idx: int) -> None:
        self._slider_space = idx
        self._apply_color(self._color, emit_signal=False)

    def _on_channel_changed(self, _v: int) -> None:
        if self._syncing:
            return
        a = self._opacity_slider.value() if self._supports_opacity else 255
        if self._slider_space == 0:
            c = QColor(self._c_sliders[0].value(), self._c_sliders[1].value(), self._c_sliders[2].value(), a)
        elif self._slider_space == 1:
            c = QColor.fromHsvF(self._c_sliders[0].value() / 360.0, self._c_sliders[1].value() / 100.0, self._c_sliders[2].value() / 100.0)
            c.setAlpha(a)
        else:
            g = self._c_sliders[0].value()
            c = QColor(g, g, g, a)
        self._apply_color(c, emit_signal=True)

    def _on_opacity_changed(self, a: int) -> None:
        if self._syncing:
            return
        c = QColor(self._color)
        c.setAlpha(a)
        self._apply_color(c, emit_signal=True)

    def _on_hex(self) -> None:
        if self._syncing:
            return
        t = self._hex_edit.text().strip()
        if not t.startswith("#"):
            t = "#" + t
        c = QColor(t)
        if c.isValid():
            if not self._supports_opacity:
                c.setAlpha(255)
            self._apply_color(c, emit_signal=True)

    def _apply_color(self, c: QColor, emit_signal: bool) -> None:
        if not c.isValid():
            return
        self._syncing = True
        self._color = QColor(c)
        if not self._supports_opacity:
            self._color.setAlpha(255)
        h, s, v, _a = self._color.getHsvF()
        if h < 0:
            h = 0.0
        self._wheel.set_hsv(h * 360.0, s, v)
        self._val_slider.set_value(int(round(v * 100.0)))
        self._val_slider.set_gradient(QColor(Qt.GlobalColor.black), QColor.fromHsvF(h, s, 1.0))

        if self._slider_space == 0:
            for lbl, name in zip(self._c_lbls, ("Red", "Green", "Blue")):
                lbl.setText(name)
            for idx in (1, 2):
                self._c_lbls[idx].setVisible(True)
                self._c_sliders[idx].setVisible(True)
                self._c_vals[idx].setVisible(True)
            for sl in self._c_sliders:
                sl.set_range(0, 255)
            r, g, b = self._color.red(), self._color.green(), self._color.blue()
            self._c_sliders[0].set_value(r)
            self._c_sliders[1].set_value(g)
            self._c_sliders[2].set_value(b)
            self._c_sliders[0].set_gradient(QColor(0, g, b), QColor(255, g, b))
            self._c_sliders[1].set_gradient(QColor(r, 0, b), QColor(r, 255, b))
            self._c_sliders[2].set_gradient(QColor(r, g, 0), QColor(r, g, 255))
            self._c_vals[0].setText(str(r))
            self._c_vals[1].setText(str(g))
            self._c_vals[2].setText(str(b))
        elif self._slider_space == 1:
            for lbl, name in zip(self._c_lbls, ("Hue", "Sat", "Bright")):
                lbl.setText(name)
            for idx in (1, 2):
                self._c_lbls[idx].setVisible(True)
                self._c_sliders[idx].setVisible(True)
                self._c_vals[idx].setVisible(True)
            self._c_sliders[0].set_range(0, 359)
            self._c_sliders[1].set_range(0, 100)
            self._c_sliders[2].set_range(0, 100)
            hd, sp, vp = int(round(h * 360.0)) % 360, int(round(s * 100.0)), int(round(v * 100.0))
            self._c_sliders[0].set_value(hd)
            self._c_sliders[1].set_value(sp)
            self._c_sliders[2].set_value(vp)
            self._c_sliders[0].set_rainbow(True)
            self._c_sliders[1].set_gradient(QColor.fromHsvF(h, 0.0, v), QColor.fromHsvF(h, 1.0, v))
            self._c_sliders[2].set_gradient(QColor(Qt.GlobalColor.black), QColor.fromHsvF(h, s, 1.0))
            self._c_vals[0].setText(f"{hd}°")
            self._c_vals[1].setText(f"{sp}%")
            self._c_vals[2].setText(f"{vp}%")
        else:
            self._c_lbls[0].setText("Gray")
            for idx in (1, 2):
                self._c_lbls[idx].setVisible(False)
                self._c_sliders[idx].setVisible(False)
                self._c_vals[idx].setVisible(False)
            from PySide6.QtGui import qGray
            gv = qGray(self._color.rgb())
            self._c_sliders[0].set_range(0, 255)
            self._c_sliders[0].set_value(gv)
            self._c_sliders[0].set_gradient(QColor(Qt.GlobalColor.black), QColor(Qt.GlobalColor.white))
            self._c_vals[0].setText(str(gv))

        self._opacity_slider.set_value(self._color.alpha())
        op0 = QColor(self._color); op0.setAlpha(0)
        op1 = QColor(self._color); op1.setAlpha(255)
        self._opacity_slider.set_gradient(op0, op1, checkerboard=True)
        self._opacity_lbl.setText(f"{int(round(self._color.alpha() * 100.0 / 255.0))}%")

        hx = _format_mac_color_hex(self._color, self._supports_opacity)
        self._hex_edit.setText(hx.lstrip("#"))
        self._preview_chip.setStyleSheet(
            f"background: {self._color.name(QColor.NameFormat.HexArgb)}; border: 1px solid rgba(0,0,0,0.22); border-radius: 5px;"
        )
        self._syncing = False
        if emit_signal:
            self.colorSelected.emit(QColor(self._color))

    def eventFilter(self, obj, event):
        if obj is self._close_dot:
            et = event.type()
            if et in (QEvent.Type.Enter, QEvent.Type.HoverEnter, QEvent.Type.HoverMove):
                self._close_dot.glyph_opacity = 1.0
                self._close_dot.update()
            elif et in (QEvent.Type.Leave, QEvent.Type.HoverLeave):
                self._close_dot.glyph_opacity = 0.0
                self._close_dot.update()
        return super().eventFilter(obj, event)

    def changeEvent(self, event):
        if event.type() == QEvent.Type.ActivationChange:
            self.activationChanged.emit(self.isActiveWindow())
        super().changeEvent(event)

    def hideEvent(self, event):
        super().hideEvent(event)
        self.activationChanged.emit(False)

    def mousePressEvent(self, event):
        if self._sampling_screen:
            self._sampling_screen = False
            self.releaseMouse()
            self.unsetCursor()
            if event.button() == Qt.MouseButton.LeftButton:
                gp = event.globalPosition().toPoint()
                scr = QGuiApplication.screenAt(gp) or QGuiApplication.primaryScreen()
                if scr is not None:
                    img = scr.grabWindow(0, gp.x(), gp.y(), 1, 1).toImage()
                    if not img.isNull():
                        sampled = img.pixelColor(0, 0)
                        if sampled.isValid():
                            sampled.setAlpha(self._opacity_slider.value() if self._supports_opacity else 255)
                            self._apply_color(sampled, emit_signal=True)
            event.accept()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            wh = self.windowHandle()
            if wh is not None and wh.startSystemMove():
                event.accept()
                return
        super().mousePressEvent(event)


class MacColorWell(QWidget):
    """macOS NSColorWell supporting .expanded, .minimal, and .compact styles."""

    colorChanged = Signal(QColor)

    def __init__(self, initial: QColor, supports_opacity: bool = True, style_mode: str = "expanded", on_open_panel=None, parent=None):
        super().__init__(parent)
        self._color = QColor(initial) if initial.isValid() else QColor("#007aff")
        self._supports_opacity = supports_opacity
        if not supports_opacity:
            self._color.setAlpha(255)
        self._style_mode = style_mode
        self._on_open_panel = on_open_panel
        self.setFixedSize(66 if style_mode == "expanded" else 46, 26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_color(self, c: QColor, emit_signal: bool = False) -> None:
        if not c.isValid():
            return
        self._color = QColor(c)
        if not self._supports_opacity:
            self._color.setAlpha(255)
        self.update()
        if emit_signal:
            self.colorChanged.emit(QColor(self._color))

    def current_color(self) -> QColor:
        return QColor(self._color)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform, True)
        full = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        frame_path = QPainterPath()
        frame_path.addRoundedRect(full, 6.0, 6.0)
        p.fillPath(frame_path, QColor(246, 246, 248))

        if self._style_mode != "expanded":
            sw = full.adjusted(2.5, 2.5, -2.5, -2.5)
            if self._color.alpha() < 255:
                _draw_checkerboard(p, sw, 4.0)
            sw_path = QPainterPath()
            sw_path.addRoundedRect(sw, 4.0, 4.0)
            p.fillPath(sw_path, self._color)
            p.setPen(QPen(QColor(0, 0, 0, 20), 0.75))
            p.drawPath(sw_path)
            p.setPen(QPen(QColor(0, 0, 0, 46), 1.0))
            p.drawPath(frame_path)
            p.end()
            return

        sw_rect = QRectF(full.left() + 2.5, full.top() + 2.5, 39.0, full.height() - 5.0)
        if self._color.alpha() < 255:
            _draw_checkerboard(p, sw_rect, 4.0)
        sw_path = QPainterPath()
        sw_path.addRoundedRect(sw_rect, 4.0, 4.0)
        p.fillPath(sw_path, self._color)
        p.setPen(QPen(QColor(0, 0, 0, 20), 0.75))
        p.drawPath(sw_path)

        div_x = full.right() - 21.0
        p.setPen(QPen(QColor(0, 0, 0, 32), 1.0))
        p.drawLine(QPointF(div_x, full.top() + 3.5), QPointF(div_x, full.bottom() - 3.5))

        center = QPointF(div_x + 10.5, full.center().y())
        grad = QConicalGradient(center, 0)
        for pos, hx in ((0.00, "#ff3b30"), (0.17, "#ff9500"), (0.33, "#ffcc00"),
                        (0.50, "#34c759"), (0.67, "#007aff"), (0.83, "#af52de"), (1.00, "#ff3b30")):
            grad.setColorAt(pos, QColor(hx))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        p.drawEllipse(center, 6.0, 6.0)
        p.setBrush(QColor(246, 246, 248))
        p.drawEllipse(center, 2.3, 2.3)

        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(0, 0, 0, 46), 1.0))
        p.drawPath(frame_path)
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self._style_mode == "minimal" or (self._style_mode == "expanded" and event.position().x() < self.width() - 22):
                self._open_quick_popover()
            elif self._on_open_panel is not None:
                self._on_open_panel(self)
            event.accept()
            return
        super().mousePressEvent(event)

    def _open_quick_popover(self):
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { background: rgba(250,250,252,0.98); border: 1px solid rgba(0,0,0,0.16); border-radius: 10px; padding: 6px; }"
            "QMenu::item { padding: 5px 10px; border-radius: 6px; color: #1d1d1f; }"
            "QMenu::item:selected { background: #007aff; color: #ffffff; }"
        )
        grid_w = QWidget(menu)
        grid = QGridLayout(grid_w)
        grid.setContentsMargins(4, 4, 4, 4)
        grid.setSpacing(4)
        swatches = [
            "#ff3b30", "#ff9500", "#ffcc00", "#34c759", "#00c7be", "#007aff",
            "#5856d6", "#af52de", "#ff2d55", "#a2845e", "#8e8e93", "#1d1d1f",
            "#ff8a80", "#ffd180", "#ffff8d", "#b9f6ca", "#80d8ff", "#82b1ff",
            "#b388ff", "#ea80fc", "#ff80ab", "#d7ccc8", "#e5e5ea", "#ffffff",
        ]
        for i, hx in enumerate(swatches):
            sb = QPushButton(grid_w)
            sb.setFixedSize(20, 20)
            sb.setCursor(Qt.CursorShape.PointingHandCursor)
            sb.setStyleSheet(f"background: {hx}; border: 1px solid rgba(0,0,0,0.22); border-radius: 4px;")
            sb.clicked.connect(lambda _c=False, col_hx=hx, m=menu: (self.set_color(QColor(col_hx), emit_signal=True), m.close()))
            grid.addWidget(sb, i // 6, i % 6)
        wa = QWidgetAction(menu)
        wa.setDefaultWidget(grid_w)
        menu.addAction(wa)
        menu.addSeparator()
        show_act = menu.addAction("Show Colors...")
        if self._on_open_panel is not None:
            show_act.triggered.connect(lambda _c=False: self._on_open_panel(self))
        menu.popup(self.mapToGlobal(QPoint(0, self.height() + 4)))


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


class MacBezierCanvasWidget(QWidget):
    """QPainterPath-backed canvas matching AppKit NSBezierPath (windingRule, contains, bounds)."""

    def __init__(self, paths=None, dark: bool = False, parent=None):
        super().__init__(parent)
        self.dark = dark
        self._paths = paths or []
        self.setMinimumSize(320, 180)

    def set_dark_mode(self, dark: bool) -> None:
        self.dark = dark
        self.update()

    @staticmethod
    def build_qpath(ops: list[dict], even_odd: bool = False) -> QPainterPath:
        qp = QPainterPath()
        qp.setFillRule(Qt.FillRule.OddEvenFill if even_odd else Qt.FillRule.WindingFill)
        for op in ops:
            k = op.get("op")
            if k == "move":
                qp.moveTo(float(op["x"]), float(op["y"]))
            elif k == "line":
                qp.lineTo(float(op["x"]), float(op["y"]))
            elif k == "curve":
                qp.cubicTo(
                    float(op["cp1x"]), float(op["cp1y"]),
                    float(op["cp2x"]), float(op["cp2y"]),
                    float(op["x"]), float(op["y"]),
                )
            elif k == "rect":
                qp.addRect(float(op["x"]), float(op["y"]), float(op["w"]), float(op["h"]))
            elif k == "oval":
                qp.addEllipse(float(op["x"]), float(op["y"]), float(op["w"]), float(op["h"]))
            elif k == "rounded_rect":
                qp.addRoundedRect(
                    float(op["x"]), float(op["y"]),
                    float(op["w"]), float(op["h"]),
                    float(op.get("rx", 4.0)), float(op.get("ry", 4.0)),
                )
            elif k == "close":
                qp.closeSubpath()
        return qp

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            bg = QColor("#181b22") if self.dark else QColor("#ffffff")
            p.fillRect(self.rect(), bg)
            for item in self._paths:
                qp = item.get("qpath")
                if qp is None:
                    qp = self.build_qpath(item.get("ops") or [], even_odd=bool(item.get("even_odd", False)))
                fill_hex = item.get("fill")
                stroke_hex = item.get("stroke", "#007aff")
                lw = float(item.get("line_width", 1.5))
                p.setBrush(QColor(fill_hex) if fill_hex else Qt.BrushStyle.NoBrush)
                p.setPen(QPen(QColor(stroke_hex), lw) if stroke_hex else Qt.PenStyle.NoPen)
                p.drawPath(qp)
