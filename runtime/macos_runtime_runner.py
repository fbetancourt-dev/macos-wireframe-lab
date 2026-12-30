#!/usr/bin/env python3
"""
Executable macOS-look-and-feel Runtime on Linux.
Turns parsed Swift / Objective-C / SwiftUI UI trees into real interactive frameless
macOS 27 (Golden Gate / Liquid Glass) Linux windows with working traffic lights,
draggable QSplitter, selectable sidebar lists, segmented pills, and clickable buttons.
"""

import argparse
import datetime
import json
import os
import sys

sys.path.insert(0, "/home/fbetancourt/Gemini/app-re-toolkit")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "previewer"))
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))

from macos_chrome import (
    MacCalendar,
    MacChartView,
    MacColorPanel,
    MacColorWell,
    MacDoubleStepper,
    MacLevelIndicator,
    MacLottieView,
    MacPathControl,
    MacPopUpButton,
    MacSegmentedControl,
    MacSpinner,
    MacStepper,
    MacSwitch,
    MacTokenField,
    TrafficLightGroup,
)
from re_kit.nib_renderer import parse_nib_archive_objects
from swift_objc_parser import parse_source_to_ui_tree


def launch_executable_window(source_path: str, out_png: str = None, theme: str = "auto") -> int:
    if out_png and "QT_QPA_PLATFORM" not in os.environ:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"

    from PySide6.QtCore import QDateTime, QEvent, QObject, QPoint, Qt, QTimer, QUrl, SLOT, Slot
    from PySide6.QtGui import QColor, QFont, QIcon, QKeySequence, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QShortcut
    from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest
    from PySide6.QtWidgets import (
        QApplication,
        QCheckBox,
        QColorDialog,
        QComboBox,
        QDateTimeEdit,
        QDialog,
        QFileDialog,
        QFrame,
        QGraphicsDropShadowEffect,
        QGridLayout,
        QGroupBox,
        QHBoxLayout,
        QHeaderView,
        QLabel,
        QLineEdit,
        QListWidget,
        QListWidgetItem,
        QMenuBar,
        QMessageBox,
        QPlainTextEdit,
        QProgressBar,
        QPushButton,
        QRadioButton,
        QScrollArea,
        QSizePolicy,
        QSlider,
        QSpinBox,
        QSplitter,
        QTabWidget,
        QTableWidget,
        QTableWidgetItem,
        QTextBrowser,
        QTextEdit,
        QVBoxLayout,
        QWidget,
    )

    def _safe_int(val, lo: int, hi: int, default: int) -> int:
        import math
        try:
            fv = float(val)
            if not math.isfinite(fv):
                return hi if fv > 0 else lo
            return max(lo, min(hi, int(round(fv))))
        except Exception:
            return default

    if source_path.lower().endswith(".nib"):
        tree = parse_nib_archive_objects(source_path)
        if tree.get("error") and not tree.get("roots"):
            tree["roots"] = [{
                "class": "NSWindow",
                "text": os.path.basename(source_path),
                "rect": (0, 0, 520, 260),
                "children": [{
                    "class": "NSTextField",
                    "text": f"NIB Load Error: {tree['error']}",
                    "font_size": 13.0,
                    "align": 2,
                }],
            }]
    else:
        tree = parse_source_to_ui_tree(source_path)
    roots_list = tree.get("roots") or []
    root_node = roots_list[0] if roots_list else {}
    rect = root_node.get("rect") or (0, 0, 780, 500)
    win_w = _safe_int(rect[2], 460, 980, 780)
    win_h = _safe_int(rect[3], 320, 680, 500)
    title = root_node.get("text") or os.path.basename(source_path)

    app = QApplication.instance() or QApplication(sys.argv)

    # Resolve appearance: CLI override -> source code (.preferredColorScheme / NSAppearance) -> Light default
    resolved_theme = theme.lower()
    if resolved_theme == "auto":
        src_app = str(root_node.get("appearance", "auto")).lower()
        if src_app in ("dark", "light"):
            resolved_theme = src_app
        else:
            try:
                resolved_theme = "dark" if app.styleHints().colorScheme() == Qt.ColorScheme.Dark else "light"
            except Exception:
                resolved_theme = "light"
    try:
        app.styleHints().setColorScheme(Qt.ColorScheme.Dark if resolved_theme == "dark" else Qt.ColorScheme.Light)
    except Exception:
        pass

    is_objc = source_path.endswith((".m", ".mm"))
    log_tag = "NSLog" if is_objc else "OSLog"
    proc_name = os.path.splitext(os.path.basename(source_path))[0]

    class XcodeConsoleWindow(QWidget):
        """Independent Xcode-style debug console with Memory/CPU Gauge & App Nap telemetry."""

        def __init__(self, dark: bool):
            super().__init__()
            self._dark = dark
            self._last_cpu_t = None
            self._last_wall_t = None
            self._last_chunk_col = None
            self.setWindowTitle(f"Xcode Debug Console — {proc_name} ({log_tag})")
            self.resize(580, 300)
            lay = QVBoxLayout(self)
            lay.setContentsMargins(10, 10, 10, 10)
            lay.setSpacing(8)

            hdr = QHBoxLayout()
            lbl = QLabel(f"Target: {os.path.basename(source_path)}  |  Logger: {log_tag}")
            self.app_nap_badge = QLabel("Active")
            act_fg = "#30d158" if dark else "#1b7f37"
            self.app_nap_badge.setStyleSheet(
                f"background: rgba(48,209,88,0.18); color: {act_fg}; font-size: 10px; font-weight: 700;"
                "border-radius: 6px; padding: 2px 8px;"
            )
            clear_btn = QPushButton("Clear")
            hdr.addWidget(lbl, 1)
            hdr.addWidget(self.app_nap_badge)
            hdr.addWidget(clear_btn)
            lay.addLayout(hdr)

            # Xcode-style Debug Memory & CPU Gauge
            gauge_box = QFrame()
            gauge_box.setStyleSheet(
                f"QFrame {{ background: {'rgba(255,255,255,0.04)' if dark else 'rgba(0,0,0,0.035)'};"
                f"border: 1px solid {'rgba(255,255,255,0.1)' if dark else 'rgba(0,0,0,0.08)'}; border-radius: 8px; }}"
            )
            gl = QVBoxLayout(gauge_box)
            gl.setContentsMargins(8, 6, 8, 6)
            gl.setSpacing(4)
            self.gauge_lbl = QLabel("Memory: -- MB  |  CPU: 0.0%  |  Widgets: 0")
            self.gauge_lbl.setStyleSheet("border: none; background: transparent; font-size: 11px; font-weight: 600;")
            self.mem_bar = QProgressBar()
            self.mem_bar.setTextVisible(False)
            self.mem_bar.setFixedHeight(6)
            self.mem_bar.setRange(0, 512)
            self.mem_bar.setValue(0)
            self.mem_bar.setStyleSheet(
                f"QProgressBar {{ border: none; border-radius: 3px; background: {'rgba(255,255,255,0.1)' if dark else 'rgba(0,0,0,0.09)'}; }}"
                "QProgressBar::chunk { border-radius: 3px; background: #30d158; }"
            )
            gl.addWidget(self.gauge_lbl)
            gl.addWidget(self.mem_bar)
            lay.addWidget(gauge_box)

            self.view = QPlainTextEdit()
            self.view.setReadOnly(True)
            mono = QFont("JetBrains Mono, Menlo, Consolas, monospace", 10)
            self.view.setFont(mono)
            clear_btn.clicked.connect(self.view.clear)
            lay.addWidget(self.view, 1)

            from PySide6.QtCore import QTimer
            self._gauge_timer = QTimer(self)
            self._gauge_timer.timeout.connect(self.refresh_metrics)
            self._gauge_timer.start(1000)

            if dark:
                self.setStyleSheet(
                    "QWidget { background: #14161b; color: #dce2ee; }"
                    "QPlainTextEdit { background: #0e1014; color: #cfd8ea; border: 1px solid #2b303c; border-radius: 8px; padding: 6px; }"
                    "QPushButton { background: #232733; border: 1px solid #353b4a; border-radius: 6px; padding: 4px 12px; color: #e5e9f0; }"
                    "QPushButton:hover { background: #2e3444; }"
                )
            else:
                self.setStyleSheet(
                    "QWidget { background: #f2f3f5; color: #1d1d1f; }"
                    "QPlainTextEdit { background: #ffffff; color: #1d1d1f; border: 1px solid #d2d4da; border-radius: 8px; padding: 6px; }"
                    "QPushButton { background: #ffffff; border: 1px solid #c9ccd4; border-radius: 6px; padding: 4px 12px; color: #1d1d1f; }"
                    "QPushButton:hover { background: #e9ebef; }"
                )

        def set_app_nap_state(self, nap: bool, deep: bool = False) -> None:
            if nap:
                nap_fg = "#ff9f0a" if self._dark else "#9a5b00"
                self.app_nap_badge.setText("App Nap (Suspended)" if deep else "App Nap (Low Power)")
                self.app_nap_badge.setStyleSheet(
                    f"background: rgba(255,159,10,0.20); color: {nap_fg}; font-size: 10px; font-weight: 700;"
                    "border-radius: 6px; padding: 2px 8px;"
                )
                if deep:
                    self._gauge_timer.stop()
                else:
                    if not self._gauge_timer.isActive():
                        self._gauge_timer.start(3000)
                    else:
                        self._gauge_timer.setInterval(3000)
            else:
                act_fg = "#30d158" if self._dark else "#1b7f37"
                self.app_nap_badge.setText("Active")
                self.app_nap_badge.setStyleSheet(
                    f"background: rgba(48,209,88,0.18); color: {act_fg}; font-size: 10px; font-weight: 700;"
                    "border-radius: 6px; padding: 2px 8px;"
                )
                if not self._gauge_timer.isActive():
                    self._gauge_timer.start(1000)
                else:
                    self._gauge_timer.setInterval(1000)
                self.refresh_metrics()

        def refresh_metrics(self) -> dict:
            import time
            rss_mb = 0.0
            peak_mb = 0.0
            cpu_pct = 0.0
            try:
                with open("/proc/self/status", "r", encoding="utf-8") as sf:
                    for ln in sf:
                        if ln.startswith("VmRSS:"):
                            rss_mb = int(ln.split()[1]) / 1024.0
                        elif ln.startswith("VmHWM:"):
                            peak_mb = int(ln.split()[1]) / 1024.0
            except Exception:
                pass
            try:
                now_t = time.monotonic()
                cpu_t = time.process_time()
                if self._last_cpu_t is not None and self._last_wall_t is not None:
                    dw = max(1e-6, now_t - self._last_wall_t)
                    cpu_pct = max(0.0, min(999.0, ((cpu_t - self._last_cpu_t) / dw) * 100.0))
                self._last_cpu_t = cpu_t
                self._last_wall_t = now_t
            except Exception:
                pass
            try:
                w_count = len(app.allWidgets())
            except RuntimeError:
                w_count = 0
            self.gauge_lbl.setText(f"Memory: {rss_mb:.1f} MB (Peak {peak_mb:.1f} MB)  |  CPU: {cpu_pct:.1f}%  |  Widgets: {w_count}")
            self.mem_bar.setValue(max(0, min(512, int(round(rss_mb)))))
            chunk_col = "#ff3b30" if rss_mb > 350 else ("#ff9f0a" if rss_mb > 200 else "#30d158")
            if chunk_col != self._last_chunk_col:
                self._last_chunk_col = chunk_col
                self.mem_bar.setStyleSheet(
                    f"QProgressBar {{ border: none; border-radius: 3px; background: {'rgba(255,255,255,0.1)' if self._dark else 'rgba(0,0,0,0.09)'}; }}"
                    f"QProgressBar::chunk {{ border-radius: 3px; background: {chunk_col}; }}"
                )
            return {"rss_mb": rss_mb, "peak_mb": peak_mb, "cpu_pct": cpu_pct, "widgets": w_count}

        def closeEvent(self, event):
            self._gauge_timer.stop()
            super().closeEvent(event)

        def append_log(self, message: str) -> None:
            ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            line = f"{ts} {proc_name}[{os.getpid()}] [{log_tag}] {message}"
            self.view.appendPlainText(line)
            print(line, flush=True)

    console_win = None if out_png else XcodeConsoleWindow(resolved_theme != "light")

    def emit_log(message: str) -> None:
        if console_win is not None:
            console_win.append_log(message)
        else:
            ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            print(f"{ts} {proc_name}[{os.getpid()}] [{log_tag}] {message}", flush=True)

    class RuntimeMacWindow(QWidget):
        def __init__(self):
            super().__init__()
            self.setWindowTitle(title)
            self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
            self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
            self.setMouseTracking(True)
            self.setMinimumSize(360, 240)
            self.resize(win_w, win_h)
            self._drag_pos = None
            self._resize_edges = Qt.Edge(0)
            self._resize_start_geom = None
            self._resize_start_pos = None
            self._dark = resolved_theme != "light"
            self._text_labels = []
            self._seg_boxes = []
            self._tables = []
            self._state_vars = dict(root_node.get("state_vars") or {})
            self._state_bindings = []
            self._tray_icon = None
            self._app_nap = False
            self._was_activated = False
            self._text_views = []
            self._net_mgr = QNetworkAccessManager(self)
            self._shared_color_panel = None
            self._active_color_well = None
            self._color_views = {}
            self._color_wells = {}
            self._initial_color_vars = {k: str(v) for k, v in (root_node.get("state_vars") or {}).items() if isinstance(v, str) and str(v).startswith("#")}

            outer = QVBoxLayout(self)
            outer.setContentsMargins(8, 8, 8, 8)
            self._outer_lay = outer

            shell = QFrame(self)
            shell.setObjectName("macRuntimeShell")
            shell.setMouseTracking(True)
            shell.setCursor(Qt.CursorShape.ArrowCursor)
            self._shell = shell

            def _shell_css(radius: int, dark: bool) -> str:
                if dark:
                    return f"""
                        QFrame#macRuntimeShell {{
                            background: #1c1c1e;
                            border: 1px solid rgba(255,255,255,0.14);
                            border-radius: {radius}px;
                        }}
                        QFrame#macGlassSidebar {{
                            background: rgba(255,255,255,0.06);
                            border: 1px solid rgba(255,255,255,0.12);
                            border-radius: 12px;
                        }}
                        QFrame#macContentCard {{
                            background: rgba(255,255,255,0.025);
                            border: 1px solid rgba(255,255,255,0.09);
                            border-radius: 12px;
                        }}
                        QFrame#macTransparentBox {{ background: transparent; border: none; }}
                        QListWidget {{ background: transparent; border: none; color: #dce2ee; font-size: 13px; outline: none; }}
                        QListWidget::item {{ padding: 7px 10px; border-radius: 8px; }}
                        QListWidget::item:selected {{ background: #0a84ff; color: white; font-weight: 600; }}
                        QPushButton {{
                            background: rgba(255,255,255,0.12);
                            border: 1px solid rgba(255,255,255,0.18);
                            border-radius: 7px;
                            padding: 5px 15px;
                            color: #f5f7fa;
                            font-size: 12px;
                            font-weight: 500;
                        }}
                        QPushButton:hover {{ background: rgba(255,255,255,0.18); border-color: #0a84ff; }}
                        QPushButton:disabled {{ opacity: 0.45; color: #7a808c; background: rgba(255,255,255,0.05); border-color: rgba(255,255,255,0.08); }}
                        QPushButton#primaryBtn {{ background-color: #0a84ff; border: 1px solid #0a84ff; color: white; font-weight: 600; }}
                        QPushButton#primaryBtn:hover {{ background-color: #409cff; }}
                        QPushButton#destructiveBtn {{ background: #ff453a; border: none; color: white; font-weight: 600; }}
                        QPushButton#destructiveBtn:hover {{ background: #ff6961; }}
                        QPushButton#borderlessBtn {{ background: transparent; border: none; color: #0a84ff; font-weight: 500; padding: 5px 10px; }}
                        QPushButton#borderlessBtn:hover {{ background: rgba(10,132,255,0.14); }}
                        QPushButton#pillBtn {{ border-radius: 14px; }}
                        QPushButton#segPill {{ background: transparent; border: none; border-radius: 10px; padding: 4px 14px; color: #9ea8ba; font-weight: 500; }}
                        QPushButton#segPill:hover {{ background: rgba(255,255,255,0.06); border: none; color: #e5e9f0; }}
                        QPushButton#segPill[active="true"] {{ background: rgba(255,255,255,0.20); border: none; color: white; font-weight: 600; }}
                        QPushButton#themeToggle {{ background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.14); border-radius: 10px; padding: 2px 10px; font-size: 11px; color: #dce2ee; }}
                        QLineEdit, QTextEdit, QSpinBox, QDoubleSpinBox, QDateTimeEdit {{
                            background: rgba(255,255,255,0.07);
                            border: 1px solid rgba(255,255,255,0.16);
                            border-radius: 8px;
                            padding: 5px 10px;
                            color: #f0f3f8;
                            font-size: 12px;
                        }}
                        QLineEdit:focus, QTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateTimeEdit:focus {{ border-color: #0a84ff; }}
                        QComboBox#macPopupButton {{ background: rgba(255,255,255,0.07); border: 1px solid rgba(255,255,255,0.18); border-radius: 6px; padding: 3px 26px 3px 9px; color: #f5f5f7; font-size: 12px; }}
                        QComboBox#macPopupButton:hover {{ background: rgba(255,255,255,0.11); }}
                        QComboBox#macPopupButton:focus {{ border-color: #0a84ff; }}
                        QComboBox#macPopupButton::drop-down {{ subcontrol-origin: padding; subcontrol-position: top right; width: 22px; border: none; }}
                        QComboBox#macPopupButton::down-arrow {{ image: none; }}
                        QComboBox#macPopupButton QAbstractItemView {{ background: #2c2c2e; color: #f5f5f7; border: 1px solid rgba(255,255,255,0.18); border-radius: 8px; padding: 4px; outline: none; selection-background-color: #0a84ff; selection-color: #ffffff; }}
                        QComboBox#macPopupButton QAbstractItemView::item {{ min-height: 22px; padding: 3px 9px; border-radius: 4px; }}
                        QComboBox#macPopupButton QAbstractItemView::item:hover {{ background: rgba(255,255,255,0.10); }}
                        QDateTimeEdit#macDatePicker {{ background: rgba(255,255,255,0.07); border: 1px solid rgba(255,255,255,0.16); border-radius: 6px; padding: 3px 8px; color: #f5f5f7; font-size: 12px; }}
                        QDateTimeEdit#macDatePicker:focus {{ border-color: #0a84ff; }}
                        QCalendarWidget#macCalendar {{ background: #28282b; color: #f5f5f7; border: 1px solid rgba(255,255,255,0.18); border-radius: 10px; }}
                        QCalendarWidget#macCalendar QWidget {{ background: #28282b; color: #f5f5f7; }}
                        QCalendarWidget#macCalendar QToolButton {{ color: #f5f5f7; background: transparent; border: none; border-radius: 5px; min-height: 24px; font-weight: 600; }}
                        QCalendarWidget#macCalendar QToolButton:hover {{ background: rgba(255,255,255,0.10); }}
                        QCalendarWidget#macCalendar QMenu {{ background: #28282b; color: #f5f5f7; }}
                        QCalendarWidget#macCalendar QSpinBox {{ background: transparent; color: #f5f5f7; border: none; }}
                        QCalendarWidget#macCalendar QAbstractItemView, QCalendarWidget#macCalendar QTableView {{ background: #28282b; color: #f5f5f7; border: none; gridline-color: transparent; selection-background-color: #0a84ff; selection-color: #ffffff; outline: none; }}
                        QCalendarWidget#macCalendar QTableView::item:selected {{ background: #0a84ff; color: #ffffff; border-radius: 12px; }}
                        QDateTimeEdit::drop-down {{ border: none; width: 20px; background: transparent; }}
                        QCheckBox, QRadioButton {{ color: #e5e9f0; font-size: 12px; spacing: 8px; }}
                        QGroupBox {{
                            border: 1px solid rgba(255,255,255,0.12);
                            border-radius: 10px;
                            margin-top: 14px;
                            padding-top: 10px;
                            color: #9ea8ba;
                            font-size: 11px;
                            font-weight: 600;
                        }}
                        QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 6px; }}
                        QTabWidget::tab-bar {{ alignment: center; }}
                        QTabWidget::pane {{ border: 1px solid rgba(255,255,255,0.10); border-radius: 10px; padding: 10px; margin-top: 4px; }}
                        QTabBar::tab {{ background: transparent; color: #9ea8ba; padding: 5px 14px; border-radius: 7px; margin: 0 2px; font-size: 12px; }}
                        QTabBar::tab:selected {{ background: rgba(255,255,255,0.16); color: #f5f7fa; font-weight: 600; }}
                        QProgressBar {{ background: rgba(255,255,255,0.12); border: none; border-radius: 3px; max-height: 6px; text-align: center; }}
                        QProgressBar::chunk {{ background: #0a84ff; border-radius: 3px; }}
                        QSlider::groove:horizontal {{ background: rgba(255,255,255,0.16); height: 4px; border-radius: 2px; }}
                        QSlider::sub-page:horizontal {{ background: #0a84ff; height: 4px; border-radius: 2px; }}
                        QSlider::add-page:horizontal {{ background: rgba(255,255,255,0.16); height: 4px; border-radius: 2px; }}
                        QSlider::handle:horizontal {{ background: #ffffff; width: 16px; height: 16px; margin: -6px 0; border-radius: 8px; }}
                        QHeaderView::section {{ background: rgba(255,255,255,0.04); color: #9ea8ba; border: none; border-right: 1px solid rgba(255,255,255,0.08); border-bottom: 1px solid rgba(255,255,255,0.10); padding: 4px 10px; font-size: 11px; font-weight: 600; }}
                        QHeaderView::section:last {{ border-right: none; }}
                        QTableWidget {{ background: transparent; border: 1px solid rgba(255,255,255,0.10); border-radius: 8px; color: #e5e9f0; font-size: 12px; alternate-background-color: rgba(255,255,255,0.03); }}
                        QTableWidget::item:selected {{ background: #0a84ff; color: #ffffff; }}
                        QScrollArea {{ background: transparent; border: none; }}
                        QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px 2px 2px 0; border: none; }}
                        QScrollBar::handle:vertical {{ background: rgba(255,255,255,0.26); min-height: 24px; border-radius: 4px; }}
                        QScrollBar::handle:vertical:hover {{ background: rgba(255,255,255,0.44); }}
                        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical, QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ height: 0px; background: transparent; border: none; }}
                        QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 0 2px 2px 2px; border: none; }}
                        QScrollBar::handle:horizontal {{ background: rgba(255,255,255,0.26); min-width: 24px; border-radius: 4px; }}
                        QScrollBar::handle:horizontal:hover {{ background: rgba(255,255,255,0.44); }}
                        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal, QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ width: 0px; background: transparent; border: none; }}
QAbstractScrollArea::corner, QTableCornerButton::section {{ background: transparent; border: none; }}
                    """
                return f"""
                    QFrame#macRuntimeShell {{
                        background: #f2f2f7;
                        border: 1px solid rgba(0,0,0,0.14);
                        border-radius: {radius}px;
                    }}
                    QFrame#macGlassSidebar {{
                        background: rgba(255,255,255,0.72);
                        border: 1px solid rgba(0,0,0,0.08);
                        border-radius: 12px;
                    }}
                    QFrame#macContentCard {{
                        background: #ffffff;
                        border: 1px solid rgba(0,0,0,0.08);
                        border-radius: 12px;
                    }}
                    QFrame#macTransparentBox {{ background: transparent; border: none; }}
                    QListWidget {{ background: transparent; border: none; color: #1d1d1f; font-size: 13px; outline: none; }}
                    QListWidget::item {{ padding: 7px 10px; border-radius: 8px; }}
                    QListWidget::item:selected {{ background: #007aff; color: white; font-weight: 600; }}
                    QPushButton {{
                        background: #ffffff;
                        border: 1px solid rgba(0,0,0,0.14);
                        border-radius: 7px;
                        padding: 5px 15px;
                        color: #1d1d1f;
                        font-size: 12px;
                        font-weight: 500;
                    }}
                    QPushButton:hover {{ background: #f0f0f5; border-color: #007aff; }}
                    QPushButton:disabled {{ color: #aeaeb2; background: rgba(0,0,0,0.04); border-color: rgba(0,0,0,0.08); }}
                    QPushButton#primaryBtn {{ background-color: #007aff; border: 1px solid #007aff; color: white; font-weight: 600; }}
                    QPushButton#primaryBtn:hover {{ background-color: #1a88ff; }}
                    QPushButton#destructiveBtn {{ background: #ff3b30; border: none; color: white; font-weight: 600; }}
                    QPushButton#destructiveBtn:hover {{ background: #ff574d; }}
                    QPushButton#borderlessBtn {{ background: transparent; border: none; color: #007aff; font-weight: 500; padding: 5px 10px; }}
                    QPushButton#borderlessBtn:hover {{ background: rgba(0,122,255,0.10); }}
                    QPushButton#pillBtn {{ border-radius: 14px; }}
                    QPushButton#segPill {{ background: transparent; border: none; border-radius: 10px; padding: 4px 14px; color: #6e6e73; font-weight: 500; }}
                    QPushButton#segPill:hover {{ background: rgba(0,0,0,0.04); border: none; color: #1d1d1f; }}
                    QPushButton#segPill[active="true"] {{ background: #ffffff; color: #1d1d1f; border: 1px solid rgba(0,0,0,0.08); font-weight: 600; }}
                    QPushButton#themeToggle {{ background: rgba(0,0,0,0.05); border: 1px solid rgba(0,0,0,0.10); border-radius: 10px; padding: 2px 10px; font-size: 11px; color: #1d1d1f; }}
                    QLineEdit, QTextEdit, QSpinBox, QDoubleSpinBox, QDateTimeEdit {{
                        background: #ffffff;
                        border: 1px solid rgba(0,0,0,0.16);
                        border-radius: 8px;
                        padding: 5px 10px;
                        color: #1d1d1f;
                        font-size: 12px;
                    }}
                    QLineEdit:focus, QTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateTimeEdit:focus {{ border-color: #007aff; }}
                    QComboBox#macPopupButton {{ background: #ffffff; border: 1px solid rgba(0,0,0,0.16); border-radius: 6px; padding: 3px 26px 3px 9px; color: #1d1d1f; font-size: 12px; }}
                    QComboBox#macPopupButton:hover {{ background: #f7f7fa; }}
                    QComboBox#macPopupButton:focus {{ border-color: #007aff; }}
                    QComboBox#macPopupButton::drop-down {{ subcontrol-origin: padding; subcontrol-position: top right; width: 22px; border: none; }}
                    QComboBox#macPopupButton::down-arrow {{ image: none; }}
                    QComboBox#macPopupButton QAbstractItemView {{ background: #ffffff; color: #1d1d1f; border: 1px solid rgba(0,0,0,0.16); border-radius: 8px; padding: 4px; outline: none; selection-background-color: #007aff; selection-color: #ffffff; }}
                    QComboBox#macPopupButton QAbstractItemView::item {{ min-height: 22px; padding: 3px 9px; border-radius: 4px; }}
                    QComboBox#macPopupButton QAbstractItemView::item:hover {{ background: rgba(0,0,0,0.06); }}
                    QDateTimeEdit#macDatePicker {{ background: #ffffff; border: 1px solid rgba(0,0,0,0.16); border-radius: 6px; padding: 3px 8px; color: #1d1d1f; font-size: 12px; }}
                    QDateTimeEdit#macDatePicker:focus {{ border-color: #007aff; }}
                    QCalendarWidget#macCalendar {{ background: #ffffff; color: #1d1d1f; border: 1px solid rgba(0,0,0,0.16); border-radius: 10px; }}
                    QCalendarWidget#macCalendar QWidget {{ background: #ffffff; color: #1d1d1f; }}
                    QCalendarWidget#macCalendar QToolButton {{ color: #1d1d1f; background: transparent; border: none; border-radius: 5px; min-height: 24px; font-weight: 600; }}
                    QCalendarWidget#macCalendar QToolButton:hover {{ background: rgba(0,0,0,0.06); }}
                    QCalendarWidget#macCalendar QMenu {{ background: #ffffff; color: #1d1d1f; }}
                    QCalendarWidget#macCalendar QSpinBox {{ background: transparent; color: #1d1d1f; border: none; }}
                    QCalendarWidget#macCalendar QAbstractItemView, QCalendarWidget#macCalendar QTableView {{ background: #ffffff; color: #1d1d1f; border: none; gridline-color: transparent; selection-background-color: #007aff; selection-color: #ffffff; outline: none; }}
                    QCalendarWidget#macCalendar QTableView::item:selected {{ background: #007aff; color: #ffffff; border-radius: 12px; }}
                    QDateTimeEdit::drop-down {{ border: none; width: 20px; background: transparent; }}
                    QCheckBox, QRadioButton {{ color: #1d1d1f; font-size: 12px; spacing: 8px; }}
                    QGroupBox {{
                        border: 1px solid rgba(0,0,0,0.12);
                        border-radius: 10px;
                        margin-top: 14px;
                        padding-top: 10px;
                        color: #6e6e73;
                        font-size: 11px;
                        font-weight: 600;
                    }}
                    QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 6px; }}
                    QTabWidget::tab-bar {{ alignment: center; }}
                    QTabWidget::pane {{ border: 1px solid rgba(0,0,0,0.09); border-radius: 10px; padding: 10px; margin-top: 4px; background: rgba(255,255,255,0.55); }}
                    QTabBar::tab {{ background: transparent; color: #6e6e73; padding: 5px 14px; border-radius: 7px; margin: 0 2px; font-size: 12px; }}
                    QTabBar::tab:selected {{ background: #ffffff; color: #1d1d1f; border: 1px solid rgba(0,0,0,0.08); font-weight: 600; }}
                    QProgressBar {{ background: rgba(0,0,0,0.10); border: none; border-radius: 3px; max-height: 6px; text-align: center; }}
                    QProgressBar::chunk {{ background: #007aff; border-radius: 3px; }}
                    QSlider::groove:horizontal {{ background: rgba(0,0,0,0.14); height: 4px; border-radius: 2px; }}
                    QSlider::sub-page:horizontal {{ background: #007aff; height: 4px; border-radius: 2px; }}
                    QSlider::add-page:horizontal {{ background: rgba(0,0,0,0.14); height: 4px; border-radius: 2px; }}
                    QSlider::handle:horizontal {{ background: #ffffff; border: 1px solid rgba(0,0,0,0.22); width: 16px; height: 16px; margin: -6px 0; border-radius: 8px; }}
                    QHeaderView::section {{ background: #f7f7f9; color: #6e6e73; border: none; border-right: 1px solid rgba(0,0,0,0.08); border-bottom: 1px solid rgba(0,0,0,0.10); padding: 4px 10px; font-size: 11px; font-weight: 600; }}
                    QHeaderView::section:last {{ border-right: none; }}
                    QTableWidget {{ background: #ffffff; border: 1px solid rgba(0,0,0,0.09); border-radius: 8px; color: #1d1d1f; font-size: 12px; alternate-background-color: rgba(0,0,0,0.02); }}
                    QTableWidget::item:selected {{ background: #007aff; color: #ffffff; }}
                    QScrollArea {{ background: transparent; border: none; }}
                    QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px 2px 2px 0; border: none; }}
                    QScrollBar::handle:vertical {{ background: rgba(0,0,0,0.24); min-height: 24px; border-radius: 4px; }}
                    QScrollBar::handle:vertical:hover {{ background: rgba(0,0,0,0.42); }}
                    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical, QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ height: 0px; background: transparent; border: none; }}
                    QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 0 2px 2px 2px; border: none; }}
                    QScrollBar::handle:horizontal {{ background: rgba(0,0,0,0.24); min-width: 24px; border-radius: 4px; }}
                    QScrollBar::handle:horizontal:hover {{ background: rgba(0,0,0,0.42); }}
                    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal, QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ width: 0px; background: transparent; border: none; }}
QAbstractScrollArea::corner, QTableCornerButton::section {{ background: transparent; border: none; }}
                """

            self._shell_css_fn = _shell_css
            shell.setStyleSheet(_shell_css(12, self._dark))
            shadow = QGraphicsDropShadowEffect(shell)
            shadow.setBlurRadius(18)
            shadow.setOffset(0, 3)
            shadow.setColor(QColor(0, 0, 0, 55))
            shell.setGraphicsEffect(shadow)
            s_lay = QVBoxLayout(shell)
            s_lay.setContentsMargins(0, 0, 0, 8)
            s_lay.setSpacing(0)

            # Titlebar with working traffic lights
            tbar = QFrame(shell)
            tbar.setObjectName("macTitlebar")
            tbar.setFixedHeight(30)
            self._tbar = tbar
            tlay = QHBoxLayout(tbar)
            tlay.setContentsMargins(14, 0, 14, 0)
            tlay.setSpacing(8)
            self._traffic_lights = TrafficLightGroup(self, tbar)
            self._traffic_lights.set_dark_mode(self._dark)
            tlay.addWidget(self._traffic_lights)
            tlbl = QLabel(title)
            tlbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            tlbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            self._tlbl = tlbl
            tlay.addWidget(tlbl, 1)
            # Spacer / Toolbar items (Apple HIG: unified in titlebar by default, or expanded below titlebar)
            tb_items = root_node.get("toolbar_items") or []
            tb_style = str(root_node.get("toolbar_style") or "unified").lower()
            if tb_items and tb_style != "expanded":
                tb_box = QWidget(tbar)
                tb_lay = QHBoxLayout(tb_box)
                tb_lay.setContentsMargins(0, 0, 0, 0)
                tb_lay.setSpacing(6)
                for tb_lbl in tb_items:
                    tbtn = QPushButton(tb_lbl)
                    tbtn.setStyleSheet(
                        "QPushButton { padding: 2px 10px; font-size: 11px; border-radius: 6px; }"
                    )
                    tbtn.clicked.connect(lambda _c=False, tl=tb_lbl: emit_log(f"NSToolbarItem [{tl}] clicked"))
                    tb_lay.addWidget(tbtn)
                tlay.addWidget(tb_box)
            else:
                right_pad = QWidget(tbar)
                right_pad.setFixedWidth(52)
                right_pad.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
                tlay.addWidget(right_pad)
            s_lay.addWidget(tbar)
            if tb_items and tb_style == "expanded":
                exp_tb = QFrame(shell)
                exp_lay = QHBoxLayout(exp_tb)
                exp_lay.setContentsMargins(12, 4, 12, 4)
                exp_lay.setSpacing(6)
                for tb_lbl in tb_items:
                    tbtn = QPushButton(tb_lbl)
                    tbtn.setStyleSheet("QPushButton { padding: 3px 10px; font-size: 12px; border-radius: 6px; }")
                    tbtn.clicked.connect(lambda _c=False, tl=tb_lbl: emit_log(f"NSToolbarItem [{tl}] clicked"))
                    exp_lay.addWidget(tbtn)
                exp_lay.addStretch(1)
                s_lay.addWidget(exp_tb)

            # Optional macOS Menu Bar (NSMenu / CommandMenu -> GNOME Global Menu DBus, QMenuBar fallback)
            self._menu_actions = {}
            self._menu_gen = 0
            self._dbus_listener = None
            if root_node.get("menus"):
                published = self._publish_global_menu_dbus()
                if not published:
                    mbar = QMenuBar(shell)
                    mbar.setObjectName("macMenuBar")
                    if self._dark:
                        mbar.setStyleSheet(
                            "QMenuBar { background: rgba(255,255,255,0.03); color: #e5e9f0; border-bottom: 1px solid rgba(255,255,255,0.08); padding: 2px 8px; font-size: 12px; }"
                            "QMenuBar::item { padding: 3px 10px; border-radius: 5px; }"
                            "QMenuBar::item:selected { background: #0a84ff; color: #ffffff; }"
                            "QMenu { background: #2c2c2e; color: #f5f5f7; border: 1px solid rgba(255,255,255,0.16); border-radius: 8px; padding: 4px; }"
                            "QMenu::item { padding: 5px 16px; border-radius: 5px; }"
                            "QMenu::item:selected { background: #0a84ff; color: #ffffff; }"
                        )
                    else:
                        mbar.setStyleSheet(
                            "QMenuBar { background: rgba(0,0,0,0.025); color: #1d1d1f; border-bottom: 1px solid rgba(0,0,0,0.08); padding: 2px 8px; font-size: 12px; }"
                            "QMenuBar::item { padding: 3px 10px; border-radius: 5px; }"
                            "QMenuBar::item:selected { background: #007aff; color: #ffffff; }"
                            "QMenu { background: #ffffff; color: #1d1d1f; border: 1px solid rgba(0,0,0,0.14); border-radius: 8px; padding: 4px; }"
                            "QMenu::item { padding: 5px 16px; border-radius: 5px; }"
                            "QMenu::item:selected { background: #007aff; color: #ffffff; }"
                        )
                    for mdef in root_node["menus"]:
                        qm = mbar.addMenu(mdef.get("title", "Menu"))
                        for raw_it in mdef.get("items", ["Action"]):
                            it_lbl = raw_it.get("title", "Action") if isinstance(raw_it, dict) else str(raw_it)
                            it_sc = raw_it.get("shortcut", "") if isinstance(raw_it, dict) else ""
                            act = qm.addAction(it_lbl)
                            if it_sc:
                                act.setShortcut(QKeySequence(it_sc))
                            act.triggered.connect(lambda _c=False, mt=mdef.get("title", "Menu"), il=it_lbl: emit_log(f"NSMenu [{mt} -> {il}] triggered"))
                    s_lay.addWidget(mbar)

                def _focus_top_menu():
                    try:
                        from PySide6.QtDBus import QDBus, QDBusConnection, QDBusInterface, QDBusMessage
                        bus = QDBusConnection.sessionBus()
                        if bus.isConnected() and bus.interface() and bus.interface().isServiceRegistered("org.macos.GlobalMenu"):
                            iface = QDBusInterface("org.macos.GlobalMenu", "/org/macos/GlobalMenu", "org.macos.GlobalMenu", bus)
                            if iface.isValid():
                                reply = iface.call(QDBus.CallMode.Block, "FocusMenu", 0)
                                if reply.type() != QDBusMessage.MessageType.ErrorMessage:
                                    return
                    except Exception:
                        pass
                    from PySide6.QtWidgets import QMenu
                    top_menu = QMenu(self)
                    top_menu.setStyleSheet(
                        "QMenu { background: rgba(250,250,252,0.98); border: 1px solid rgba(0,0,0,0.16); border-radius: 9px; padding: 4px; }"
                        "QMenu::item { padding: 5px 18px 5px 10px; border-radius: 6px; color: #1d1d1f; font-size: 12px; }"
                        "QMenu::item:selected { background: #007aff; color: #ffffff; }"
                    )
                    for mdef in root_node["menus"]:
                        mt = mdef.get("title", "Menu")
                        sub = top_menu.addMenu(mt)
                        for raw_it in mdef.get("items", ["Action"]):
                            it_lbl = raw_it.get("title", "Action") if isinstance(raw_it, dict) else str(raw_it)
                            it_sc = raw_it.get("shortcut", "") if isinstance(raw_it, dict) else ""
                            act = sub.addAction(it_lbl)
                            if it_sc:
                                act.setShortcut(QKeySequence(it_sc))
                            act.triggered.connect(lambda _c=False, m_t=mt, i_l=it_lbl: (
                                emit_log(f"NSMenu [{m_t} -> {i_l}] triggered"),
                                QApplication.quit() if i_l.lower() in ("quit", "exit") else None,
                            ))
                    top_menu.popup(self.mapToGlobal(QPoint(16, 36)))
                    if top_menu.actions():
                        top_menu.setActiveAction(top_menu.actions()[0])
                sc_f10 = QShortcut(QKeySequence("F10"), self)
                sc_f10.setContext(Qt.ShortcutContext.ApplicationShortcut)
                sc_f10.activated.connect(_focus_top_menu)
                sc_cf2 = QShortcut(QKeySequence("Ctrl+F2"), self)
                sc_cf2.setContext(Qt.ShortcutContext.ApplicationShortcut)
                sc_cf2.activated.connect(_focus_top_menu)
                self._menu_shortcuts = [sc_f10, sc_cf2]

            body_host = QWidget(shell)
            body_lay = QVBoxLayout(body_host)
            body_lay.setContentsMargins(10, 10, 10, 10)

            visited_ids = set()

            class _OverlayScrollWatcher(QObject):
                """macOS default Overlay Scrollbar behavior: show on hover/scroll, auto-hide after 1s."""

                def __init__(self, scroll_area):
                    super().__init__(scroll_area)
                    self._sa = scroll_area
                    self._timer = QTimer(self)
                    self._timer.setSingleShot(True)
                    self._timer.timeout.connect(self._hide)
                    self._hide()
                    scroll_area.installEventFilter(self)
                    if scroll_area.viewport() is not None:
                        scroll_area.viewport().installEventFilter(self)
                    scroll_area.verticalScrollBar().installEventFilter(self)
                    scroll_area.horizontalScrollBar().installEventFilter(self)
                    scroll_area.verticalScrollBar().valueChanged.connect(lambda _v: self._reveal())
                    scroll_area.horizontalScrollBar().valueChanged.connect(lambda _v: self._reveal())

                def _hide(self):
                    if self._sa.verticalScrollBar().underMouse() or self._sa.horizontalScrollBar().underMouse():
                        self._timer.start(800)
                        return
                    self._sa.verticalScrollBar().setVisible(False)
                    self._sa.horizontalScrollBar().setVisible(False)

                def _reveal(self):
                    vsb = self._sa.verticalScrollBar()
                    hsb = self._sa.horizontalScrollBar()
                    vsb.setVisible(vsb.maximum() > vsb.minimum())
                    hsb.setVisible(hsb.maximum() > hsb.minimum())
                    self._timer.start(1000)

                def eventFilter(self, obj, ev):
                    et = ev.type()
                    if et in (QEvent.Type.Wheel, QEvent.Type.Enter, QEvent.Type.HoverEnter, QEvent.Type.MouseMove):
                        self._reveal()
                    elif et == QEvent.Type.Leave:
                        self._timer.start(600)
                    return False

            def _attach_overlay_scroll(sa):
                _OverlayScrollWatcher(sa)
                return sa

            def _refresh_state_bindings():
                alive = []
                for w_ref, key, negated in self._state_bindings:
                    bw = w_ref()
                    if bw is None:
                        continue
                    val = bool(self._state_vars.get(key, False))
                    try:
                        bw.setVisible((not val) if negated else val)
                        alive.append((w_ref, key, negated))
                    except RuntimeError:
                        pass
                self._state_bindings = alive

            def _finalize_widget(w: QWidget, node: dict) -> QWidget:
                import weakref
                from PySide6.QtWidgets import QSizePolicy
                fsz_pair = node.get("frame_size")
                if fsz_pair:
                    fw, fh = fsz_pair
                    if fw is not None:
                        w.setMinimumWidth(_safe_int(fw, 16, 2000, 100))
                    if fh is not None:
                        w.setMinimumHeight(_safe_int(fh, 16, 2000, 28))
                bdg = node.get("badge")
                if bdg is not None and str(bdg) != "":
                    wrap = QWidget()
                    wrap.setStyleSheet("background: transparent;")
                    wrap.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum)
                    gl = QGridLayout(wrap)
                    gl.setContentsMargins(0, 0, 0, 0)
                    gl.addWidget(w, 0, 0, Qt.AlignmentFlag.AlignCenter)
                    pill = QLabel(str(bdg))
                    pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    pill.setStyleSheet(
                        "background: #ff3b30; color: #ffffff; font-size: 10px; font-weight: 700;"
                        "border-radius: 8px; padding: 1px 5px; min-width: 14px;"
                    )
                    gl.addWidget(pill, 0, 0, Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight)
                    w = wrap
                if "visible_if" in node:
                    self._state_bindings.append((weakref.ref(w), node["visible_if"], False))
                    if not bool(self._state_vars.get(node["visible_if"], False)):
                        w.setVisible(False)
                elif "visible_if_not" in node:
                    self._state_bindings.append((weakref.ref(w), node["visible_if_not"], True))
                    if bool(self._state_vars.get(node["visible_if_not"], False)):
                        w.setVisible(False)
                cm_items = node.get("context_menu")
                if cm_items:
                    w.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
                    def _show_ctx(pos, target_w=w, items=list(cm_items)):
                        from PySide6.QtWidgets import QMenu
                        menu = QMenu(target_w)
                        for it_lbl in items:
                            act = menu.addAction(it_lbl)
                            act.triggered.connect(lambda _=False, lbl=it_lbl: emit_log(f"ContextMenu action -> [{lbl}]"))
                        try:
                            menu.exec(target_w.mapToGlobal(pos))
                        finally:
                            try:
                                menu.deleteLater()
                            except RuntimeError:
                                pass
                    w.customContextMenuRequested.connect(_show_ctx)
                return w

            def _build_widget(node: dict) -> QWidget:
                return _finalize_widget(_build_inner(node), node)

            def _build_inner(node: dict) -> QWidget:
                nid = id(node)
                if nid in visited_ids:
                    return QWidget()
                visited_ids.add(nid)
                cls = node.get("class", "NSView")
                txt = node.get("text", "")
                kids = node.get("children", [])

                if "SplitView" in cls and len(kids) >= 2:
                    orient = Qt.Orientation.Horizontal if node.get("stack_orient", 0) == 0 else Qt.Orientation.Vertical
                    sp = QSplitter(orient)
                    sp.setHandleWidth(6)
                    for k in kids:
                        sp.addWidget(_build_widget(k))
                    if orient == Qt.Orientation.Horizontal and len(kids) == 2:
                        sp.setSizes([int(win_w * 0.27), int(win_w * 0.73)])
                    return sp

                if "TableView" in cls:
                    cols = node.get("columns") or (["ID", "Package", "Version"] if root_node.get("has_sqlite") else ["Property", "Value"])
                    if root_node.get("has_sqlite"):
                        import sqlite3
                        conn = sqlite3.connect(":memory:")
                        conn.execute("CREATE TABLE deps (id TEXT, pkg TEXT, ver TEXT)")
                        conn.executemany(
                            "INSERT INTO deps VALUES (?, ?, ?)",
                            [("1", "Alamofire", "5.9.1"), ("2", "Kingfisher", "7.11.0"), ("3", "Lottie", "4.4.3"), ("4", "GRDB.swift", "6.27.0")],
                        )
                        rows = conn.execute("SELECT id, pkg, ver FROM deps").fetchall()
                        conn.close()
                        sample_bank = [{"ID": r[0], "Package": r[1], "Version": r[2]} for r in rows]
                    else:
                        sample_bank = [
                            {"Symbol": "_objc_msgSend", "Arch": "arm64", "Size": "12 KB", "Status": "Loaded", "Property": "Titlebar", "Value": "Transparent"},
                            {"Symbol": "_NSApplicationMain", "Arch": "arm64", "Size": "24 KB", "Status": "Active", "Property": "Appearance", "Value": "Aqua Light"},
                            {"Symbol": "_CFRunLoopRun", "Arch": "x86_64", "Size": "96 KB", "Status": "Idle", "Property": "Constraints", "Value": "16 active"},
                            {"Symbol": "_mh_execute_header", "Arch": "universal", "Size": "48 KB", "Status": "Verified", "Property": "Mach-O", "Value": "64-bit"},
                            {"Symbol": "_swift_allocObject", "Arch": "arm64", "Size": "18 KB", "Status": "Active", "Property": "Runtime", "Value": "Swift 6"},
                        ]
                    tw = QTableWidget(len(sample_bank), len(cols))
                    tw.setHorizontalHeaderLabels(cols)
                    tw.setShowGrid(False)
                    tw.setAlternatingRowColors(True)
                    tw.verticalHeader().setVisible(False)
                    tw.verticalHeader().setDefaultSectionSize(24)
                    tw.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
                    tw.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
                    tw.setSortingEnabled(False)
                    hdr = tw.horizontalHeader()
                    hdr.setFixedHeight(26)
                    hdr.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                    hdr.setHighlightSections(False)
                    hdr.setSortIndicatorShown(True)
                    hdr.setSectionsMovable(True)
                    hdr.setStretchLastSection(True)
                    hdr.setSectionResizeMode(QHeaderView.ResizeMode.Stretch if len(cols) <= 4 else QHeaderView.ResizeMode.Interactive)
                    for r, row_map in enumerate(sample_bank):
                        rid = str(row_map.get("id") or f"row_{r}")
                        for c, cname in enumerate(cols):
                            val_txt = row_map.get(cname, f"{cname} #{r + 1}")
                            it = QTableWidgetItem(val_txt)
                            if c == 0:
                                it.setData(Qt.ItemDataRole.UserRole, rid)
                            tw.setItem(r, c, it)
                    tw.setSortingEnabled(True)
                    def _sync_table_rows(row_ids: list[str], rows_data: list[list[str]], selected_id: str | None = None, _tw=tw):
                        saved_scroll = _tw.verticalScrollBar().value() if _tw.verticalScrollBar() else 0
                        target_id = selected_id
                        if not target_id and _tw.currentRow() >= 0 and _tw.item(_tw.currentRow(), 0):
                            target_id = _tw.item(_tw.currentRow(), 0).data(Qt.ItemDataRole.UserRole)
                        _tw.blockSignals(True)
                        _tw.setSortingEnabled(False)
                        _tw.setRowCount(len(rows_data))
                        match_r = -1
                        for r_idx, r_cells in enumerate(rows_data):
                            rid = row_ids[r_idx] if r_idx < len(row_ids) else str(r_idx)
                            for c_idx in range(min(len(r_cells), _tw.columnCount())):
                                it = _tw.item(r_idx, c_idx)
                                if it is None:
                                    it = QTableWidgetItem(str(r_cells[c_idx]))
                                    _tw.setItem(r_idx, c_idx, it)
                                elif it.text() != str(r_cells[c_idx]):
                                    it.setText(str(r_cells[c_idx]))
                                if c_idx == 0:
                                    it.setData(Qt.ItemDataRole.UserRole, rid)
                            if target_id and rid == target_id:
                                match_r = r_idx
                        if match_r >= 0:
                            _tw.selectRow(match_r)
                        else:
                            _tw.clearSelection()
                        _tw.setSortingEnabled(True)
                        _tw.blockSignals(False)
                        if _tw.verticalScrollBar():
                            _tw.verticalScrollBar().setValue(saved_scroll)
                    tw.setProperty("sync_table_rows", _sync_table_rows)
                    hdr.sortIndicatorChanged.connect(
                        lambda col_i, order, c_list=cols: emit_log(
                            f"NSTableView sorted by '{c_list[col_i] if col_i < len(c_list) else col_i}' ({'Asc' if order == Qt.SortOrder.AscendingOrder else 'Desc'})"
                        )
                    )
                    hdr.sectionMoved.connect(
                        lambda _log_i, old_v, new_v: emit_log(f"NSTableView column reordered ({old_v} -> {new_v})")
                    )
                    tw.itemSelectionChanged.connect(
                        lambda t=tw: emit_log(f"NSTableView selected row -> {t.currentRow()}")
                    )
                    self._tables.append(tw)
                    return _attach_overlay_scroll(tw)

                if "OutlineView" in cls:
                    lw = QListWidget()
                    items = [c.get("text") for c in kids if c.get("text")]
                    if not items:
                        items = ["Overview", "Inspector", "Assets"]
                    for idx, lbl_txt in enumerate(items):
                        it = QListWidgetItem(lbl_txt)
                        it.setData(Qt.ItemDataRole.UserRole, str(idx))
                        lw.addItem(it)
                    lw.setCurrentRow(0)
                    def _sync_outline_rows(new_items: list[str], row_ids: list[str] | None = None, selected_id: str | None = None, _lw=lw):
                        saved_scroll = _lw.verticalScrollBar().value() if _lw.verticalScrollBar() else 0
                        target_id = selected_id
                        if not target_id and _lw.currentItem():
                            target_id = _lw.currentItem().data(Qt.ItemDataRole.UserRole)
                        _lw.blockSignals(True)
                        _lw.clear()
                        match_r = -1
                        for i_idx, lbl_txt in enumerate(new_items):
                            rid = row_ids[i_idx] if row_ids and i_idx < len(row_ids) else str(i_idx)
                            it = QListWidgetItem(lbl_txt)
                            it.setData(Qt.ItemDataRole.UserRole, rid)
                            _lw.addItem(it)
                            if target_id and rid == target_id:
                                match_r = i_idx
                        if match_r >= 0:
                            _lw.setCurrentRow(match_r)
                        elif _lw.count() > 0:
                            _lw.setCurrentRow(0)
                        _lw.blockSignals(False)
                        if _lw.verticalScrollBar():
                            _lw.verticalScrollBar().setValue(saved_scroll)
                    lw.setProperty("sync_outline_rows", _sync_outline_rows)
                    lw.currentTextChanged.connect(lambda t: emit_log(f"OutlineView selection changed -> {t!r}"))
                    return _attach_overlay_scroll(lw)

                if cls == "WKWebView":
                    use_webengine = not out_png and os.environ.get("QT_QPA_PLATFORM") != "offscreen" and os.environ.get("MACOS_EMU_NO_WEBENGINE") != "1"
                    if use_webengine:
                        try:
                            from PySide6.QtWebEngineWidgets import QWebEngineView
                            wv = QWebEngineView()
                            wv.setMinimumSize(320, 180)
                            if txt.strip().startswith("<"):
                                wv.setHtml(txt)
                            else:
                                wv.setUrl(QUrl(txt or "https://apple.com"))
                            emit_log(f"WKWebView (QWebEngineView) loaded -> {txt or 'https://apple.com'}")
                            return wv
                        except Exception:
                            pass
                    wbox = QFrame()
                    wbox.setObjectName("macContentCard")
                    wbox.setMinimumSize(320, 180)
                    wl = QVBoxLayout(wbox)
                    wl.setContentsMargins(8, 8, 8, 8)
                    wl.setSpacing(6)
                    url_bar = QLineEdit(txt or "https://apple.com")
                    url_bar.setReadOnly(True)
                    url_bar.setStyleSheet("border-radius: 6px; padding: 3px 8px; font-size: 11px;")
                    tb = QTextBrowser()
                    tb.setOpenExternalLinks(True)
                    if txt.strip().startswith("<"):
                        tb.setHtml(txt)
                    else:
                        tb.setHtml(f"<h3>WKWebView</h3><p>URL: <a href='{txt or 'https://apple.com'}'>{txt or 'https://apple.com'}</a></p>")
                    wl.addWidget(url_bar)
                    wl.addWidget(tb, 1)
                    emit_log(f"WKWebView (QTextBrowser fallback) loaded -> {txt or 'https://apple.com'}")
                    return wbox

                if "GlassEffectView" in cls or "VisualEffectView" in cls:
                    fr = QFrame()
                    fr.setObjectName("macGlassSidebar")
                    fr.setMinimumWidth(180)
                    fr.setMaximumWidth(280)
                    fl = QVBoxLayout(fr)
                    fl.setContentsMargins(8, 10, 8, 10)
                    for k in kids:
                        kc = k.get("class", "")
                        kw = _build_widget(k)
                        if isinstance(kw, QLabel):
                            kw.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                            kw.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {'#8e8e93' if self._dark else '#6e6e73'}; padding: 6px 10px 2px 10px;")
                        stretch = 1 if ("Outline" in kc or "List" in kc or "Table" in kc) else 0
                        fl.addWidget(kw, stretch)
                    return fr

                if "SegmentedControl" in cls:
                    labels = [s.strip() for s in (txt or "View 1 | View 2").split("|") if s.strip()]
                    seg = MacSegmentedControl(labels, dark=self._dark)
                    seg.segmentChanged.connect(lambda _idx, lab: emit_log(f"SegmentedControl switched -> {lab!r}"))
                    self._seg_boxes.append(seg)
                    return seg

                if cls == "MacChartView":
                    return MacChartView(bars=node.get("chart_bars"), dark=self._dark)

                if cls == "MacBezierCanvasView":
                    from macos_chrome import MacBezierCanvasWidget
                    return MacBezierCanvasWidget(paths=node.get("bezier_paths"), dark=self._dark)

                if cls == "NSLevelIndicator":
                    li = MacLevelIndicator(
                        value=int(node.get("value", 3)),
                        max_value=int(node.get("max_val", 5)),
                        dark=self._dark,
                    )
                    li.levelChanged.connect(lambda v: emit_log(f"NSLevelIndicator levelChanged -> {v}"))
                    return li

                if cls == "NSPathControl":
                    pc = MacPathControl(path_str=txt or "/Users/Demo/Projects", dark=self._dark)
                    pc.segmentClicked.connect(lambda s: emit_log(f"NSPathControl clicked -> {s!r}"))
                    return pc

                if cls == "NSTokenField":
                    tok_init = node["options"] if "options" in node else ["SwiftUI", "AppKit"]
                    tf = MacTokenField(tokens=tok_init, dark=self._dark)
                    tf.tokensChanged.connect(lambda toks: emit_log(f"NSTokenField tokens -> {toks}"))
                    return tf

                if cls == "MacLottieView":
                    lot = MacLottieView(anim_name=txt or "pulse", dark=self._dark)
                    emit_log(f"LottieView [{txt or 'pulse'}] started")
                    return lot

                if cls == "MacAsyncImageView":
                    lbl = QLabel("Loading image..." if txt else "KFImage")
                    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    lbl.setFixedSize(96, 96)
                    lbl.setStyleSheet(
                        f"background: {'rgba(255,255,255,0.06)' if self._dark else '#ffffff'}; border: 1px solid {'rgba(255,255,255,0.14)' if self._dark else 'rgba(0,0,0,0.12)'}; border-radius: 12px; color: #8e8e93; font-size: 11px;"
                    )
                    def _apply_rounded_bytes(target_lbl, raw_bytes: bytes) -> bool:
                        pm = QPixmap()
                        if not pm.loadFromData(raw_bytes):
                            return False
                        scaled = pm.scaled(94, 94, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
                        rounded = QPixmap(94, 94)
                        rounded.fill(Qt.GlobalColor.transparent)
                        rp = QPainter(rounded)
                        rp.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                        clip = QPainterPath()
                        clip.addRoundedRect(0, 0, 94, 94, 11, 11)
                        rp.setClipPath(clip)
                        rp.drawPixmap((94 - scaled.width()) // 2, (94 - scaled.height()) // 2, scaled)
                        rp.end()
                        target_lbl.setPixmap(rounded)
                        return True

                    if txt and txt.startswith("http") and not out_png:
                        cache_dict = getattr(launch_executable_window, "_kf_cache", None)
                        if cache_dict is None:
                            cache_dict = {}
                            launch_executable_window._kf_cache = cache_dict
                        if txt in cache_dict and _apply_rounded_bytes(lbl, cache_dict[txt]):
                            emit_log(f"KFImage cache hit -> {txt}")
                            return lbl

                        import weakref
                        lbl_ref = weakref.ref(lbl)
                        req = QNetworkRequest(QUrl(txt))
                        req.setTransferTimeout(4000)
                        rep = self._net_mgr.get(req)

                        def _on_img(r=rep, ref=lbl_ref, u=txt, cache=cache_dict):
                            try:
                                target_lbl = ref()
                                if target_lbl is None:
                                    return
                                if r.error() == r.NetworkError.NoError:
                                    raw = bytes(r.readAll())
                                    if _apply_rounded_bytes(target_lbl, raw):
                                        if len(cache) >= 64:
                                            cache.pop(next(iter(cache)))
                                        cache[u] = raw
                                        emit_log(f"KFImage loaded -> {u}")
                                        return
                                target_lbl.setText("Cached Icon")
                            except RuntimeError:
                                pass
                            finally:
                                try:
                                    r.deleteLater()
                                except RuntimeError:
                                    pass

                        rep.finished.connect(_on_img)
                    return lbl

                if cls == "MarkdownView":
                    tb = QTextBrowser()
                    tb.setOpenExternalLinks(True)
                    tb.setMarkdown(txt or "# MarkdownUI\nRendered natively.")
                    tb.setMaximumHeight(110)
                    tb.setStyleSheet(
                        f"QTextBrowser {{ background: {'rgba(255,255,255,0.04)' if self._dark else '#ffffff'}; color: {'#e5e9f0' if self._dark else '#1d1d1f'}; border: 1px solid {'rgba(255,255,255,0.12)' if self._dark else 'rgba(0,0,0,0.09)'}; border-radius: 8px; padding: 8px; }}"
                    )
                    return tb

                if cls in ("NSComboBox", "NSPopUpButton"):
                    items = [s.strip() for s in (txt or "Option 1 | Option 2").split("|") if s.strip()]
                    cbx = MacPopUpButton(items=items, dark=self._dark, single_chevron=(cls == "NSComboBox"))
                    cbx.setObjectName("macPopupButton")
                    if cls == "NSPopUpButton":
                        cbx.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
                    cbx.currentTextChanged.connect(lambda v, c=cls: emit_log(f"{c} selected -> {v!r}"))
                    return cbx

                if cls == "NSRadioButton":
                    rb = QRadioButton(txt or "Choice")
                    rb.toggled.connect(lambda st, t=rb.text(): emit_log(f"NSRadioButton [{t}] -> {st}"))
                    return rb

                if "Button" in cls:
                    btn = QPushButton(txt or "Action")
                    btn.setMinimumHeight(26)
                    btn.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
                    bstyle = node.get("btn_style")
                    if bstyle == "primary" or (not bstyle and txt in ("Continue", "Inspect Binary", "New Comparison", "Export Wireframe", "Apply Settings", "Run Build")):
                        btn.setObjectName("primaryBtn")
                        btn.setStyleSheet(
                            "QPushButton { background-color: #0a84ff; border: 1px solid #0a84ff; border-radius: 7px; padding: 5px 15px; color: white; font-size: 12px; font-weight: 600; } QPushButton:hover { background-color: #409cff; }"
                            if self._dark else
                            "QPushButton { background-color: #007aff; border: 1px solid #007aff; border-radius: 7px; padding: 5px 15px; color: white; font-size: 12px; font-weight: 600; } QPushButton:hover { background-color: #1a88ff; }"
                        )
                    elif bstyle == "destructive":
                        btn.setObjectName("destructiveBtn")
                    elif bstyle == "borderless":
                        btn.setObjectName("borderlessBtn")
                    if node.get("disabled"):
                        btn.setEnabled(False)
                    def _on_btn_click(_checked=False, b=btn, n=node):
                        emit_log(f"NSButton action triggered: [{b.text()}]")
                        act_t = n.get("action_type")
                        act_p = n.get("action_payload", "")
                        b_low = b.text().lower()

                        if act_t == "popover" or (root_node.get("has_popover") and "popover" in b_low):
                            pop = QFrame(self, Qt.WindowType.Popup)
                            pop.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
                            pop.setStyleSheet(
                                f"QFrame {{ background: {'#2c2c2e' if self._dark else '#ffffff'}; border: 1px solid {'rgba(255,255,255,0.18)' if self._dark else 'rgba(0,0,0,0.16)'}; border-radius: 10px; padding: 10px; }}"
                                f"QLabel {{ color: {'#f5f5f7' if self._dark else '#1d1d1f'}; font-size: 12px; border: none; }}"
                            )
                            pl = QVBoxLayout(pop)
                            pl.addWidget(QLabel(act_p or "macOS NSPopover Details"))
                            pop.adjustSize()
                            gp = b.mapToGlobal(b.rect().bottomLeft())
                            pop.move(gp.x(), gp.y() + 6)
                            pop.show()
                            emit_log(f"NSPopover opened -> {act_p or 'Details'!r}")
                            return

                        if act_t == "sheet" or "sheet" in b_low:
                            dlg = QDialog(self)
                            dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
                            dlg.setWindowTitle("Sheet")
                            dlg.setWindowFlags(Qt.WindowType.Sheet | Qt.WindowType.Dialog)
                            dlg.setStyleSheet(
                                f"QDialog {{ background: {'#28282b' if self._dark else '#f2f2f7'}; color: {'#f5f5f7' if self._dark else '#1d1d1f'}; border-radius: 12px; }}"
                                f"QLabel {{ color: {'#f5f5f7' if self._dark else '#1d1d1f'}; font-size: 13px; }}"
                            )
                            dl = QVBoxLayout(dlg)
                            dl.setContentsMargins(20, 18, 20, 16)
                            dl.setSpacing(12)
                            dl.addWidget(QLabel(act_p or "Modal Sheet Presentation"))
                            close_b = QPushButton("Done")
                            close_b.setObjectName("primaryBtn")
                            close_b.clicked.connect(dlg.accept)
                            dl.addWidget(close_b, 0, Qt.AlignmentFlag.AlignRight)
                            dlg.exec()
                            emit_log("NSSheet dismissed")
                            return

                        if act_t == "file_picker" or (root_node.get("has_open_panel") and "open" in b_low) or (root_node.get("has_save_panel") and "save" in b_low):
                            if act_p == "save" or (act_p != "open" and "save" in b_low):
                                path_sel, _ = QFileDialog.getSaveFileName(self, "Save File")
                            else:
                                path_sel, _ = QFileDialog.getOpenFileName(self, "Open File")
                            emit_log(f"NSOpenPanel/NSSavePanel -> {path_sel or '(cancelled)'}")
                            return

                        if (root_node.get("has_sparkle") and "update" in b_low):
                            mb = QMessageBox(self)
                            mb.setWindowTitle("Software Update (Sparkle)")
                            mb.setText("You’re up to date!")
                            mb.setInformativeText("Golden Gate Emulator v1.0 is currently the newest version available.")
                            mb.addButton("OK", QMessageBox.ButtonRole.AcceptRole)
                            try:
                                mb.exec()
                            finally:
                                mb.deleteLater()
                            emit_log("Sparkle SPUStandardUpdaterController -> Up to date")
                            return

                        if root_node.get("http_url") and any(k in b_low for k in ("fetch", "request", "load", "alamofire")):
                            import weakref
                            url = root_node["http_url"]
                            emit_log(f"Alamofire AF.request({url!r}) -> sending...")
                            b.setEnabled(False)
                            req = QNetworkRequest(QUrl(url))
                            req.setHeader(QNetworkRequest.KnownHeaders.UserAgentHeader, "macOS-Runtime-Emulator/1.0")
                            req.setTransferTimeout(5000)
                            reply = self._net_mgr.get(req)
                            b_ref = weakref.ref(b)
                            win_ref = weakref.ref(self)

                            def _on_http_done(rep=reply, br=b_ref, wr=win_ref):
                                try:
                                    w_obj = wr()
                                    if rep.error() == rep.NetworkError.NoError:
                                        status = rep.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute) or 200
                                        body_txt = bytes(rep.readAll()[:4096]).decode("utf-8", errors="replace")
                                        emit_log(f"Alamofire HTTP {status} ({len(body_txt)} bytes)")
                                        if w_obj is not None:
                                            for tv in w_obj._text_views:
                                                try:
                                                    tv.setPlainText(body_txt)
                                                except RuntimeError:
                                                    pass
                                    else:
                                        emit_log(f"Alamofire error -> {rep.errorString()}")
                                except RuntimeError:
                                    pass
                                finally:
                                    b_obj = br()
                                    if b_obj is not None:
                                        try:
                                            b_obj.setEnabled(True)
                                        except RuntimeError:
                                            pass
                                    try:
                                        rep.deleteLater()
                                    except RuntimeError:
                                        pass

                            reply.finished.connect(_on_http_done)
                            return

                        if "clear" in b_low and self._text_views:
                            for tv in self._text_views:
                                tv.clear()
                            emit_log("NSTextView cleared")
                            return

                        al_cfg = root_node.get("alert")
                        if al_cfg and ("alert" in b_low or "show" in b_low):
                            mb = QMessageBox(self)
                            mb.setWindowTitle(al_cfg.get("title", "Alert"))
                            mb.setText(al_cfg.get("title", "Alert"))
                            if al_cfg.get("message"):
                                mb.setInformativeText(al_cfg["message"])
                            for btxt in al_cfg.get("buttons", ["OK"]):
                                mb.addButton(btxt, QMessageBox.ButtonRole.AcceptRole)
                            try:
                                mb.exec()
                                clicked_txt = mb.clickedButton().text() if mb.clickedButton() else "OK"
                            finally:
                                mb.deleteLater()
                            emit_log(f"NSAlert dismissed -> [{clicked_txt}]")
                    btn.clicked.connect(_on_btn_click)
                    return btn

                if "ImageView" in cls:
                    _sf_map = {
                        "star.fill": ("★", "#ff9f0a"), "star": ("☆", "#ff9f0a"),
                        "heart.fill": ("♥", "#ff375f"), "heart": ("♡", "#ff375f"),
                        "gear": ("⚙", "#8e8e93"), "gearshape": ("⚙", "#8e8e93"), "gearshape.fill": ("⚙", "#8e8e93"),
                        "folder": ("📁", "#0a84ff"), "folder.fill": ("📁", "#0a84ff"),
                        "doc.text": ("📄", "#0a84ff"), "magnifyingglass": ("🔍", "#8e8e93"),
                        "plus": ("＋", "#0a84ff"), "trash": ("🗑", "#ff453a"),
                        "checkmark.circle.fill": ("✓", "#30d158"), "xmark.circle.fill": ("✕", "#ff453a"),
                        "exclamationmark.triangle.fill": ("⚠", "#ffd60a"),
                        "bell.fill": ("🔔", "#ff9f0a"), "person.circle": ("👤", "#0a84ff"),
                        "arrow.down.circle": ("⬇", "#0a84ff"), "play.fill": ("▶", "#0a84ff"),
                        "pause.fill": ("⏸", "#0a84ff"), "network": ("🌐", "#0a84ff"),
                        "cpu": ("▣", "#5e5ce6"), "sparkles": ("✦", "#bf5af2"),
                        "info.circle": ("ℹ", "#0a84ff"), "swift": ("🕊", "#ff6b35"),
                    }
                    lbl = QLabel()
                    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    if node.get("is_sf_symbol") and txt not in ("prism.fill", "sf:prism.fill"):
                        sym_char, sym_col = _sf_map.get(txt, ("❖", "#0a84ff"))
                        lbl.setText(sym_char)
                        lbl.setFixedSize(56, 56)
                        lbl.setStyleSheet(
                            f"background: {'rgba(255,255,255,0.08)' if self._dark else 'rgba(0,0,0,0.05)'};"
                            f"color: {sym_col}; font-size: 26px; border-radius: 14px;"
                            f"border: 1px solid {'rgba(255,255,255,0.14)' if self._dark else 'rgba(0,0,0,0.08)'};"
                        )
                        lbl.setToolTip(f"SF Symbol: {txt}")
                        return lbl
                    if txt:
                        lbl.setToolTip(f"Asset: {txt}")
                    pm = QPixmap(72, 72)
                    pm.fill(Qt.GlobalColor.transparent)
                    qp = QPainter(pm)
                    qp.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                    path = QPainterPath()
                    path.moveTo(36, 6)
                    path.quadTo(62, 26, 64, 58)
                    path.quadTo(36, 70, 8, 58)
                    path.quadTo(10, 26, 36, 6)
                    gr = QLinearGradient(8, 6, 64, 64)
                    gr.setColorAt(0.0, QColor("#30d158"))
                    gr.setColorAt(0.5, QColor("#0a84ff"))
                    gr.setColorAt(1.0, QColor("#bf5af2"))
                    qp.setPen(QPen(QColor(255, 255, 255, 160), 1.5))
                    qp.setBrush(gr)
                    qp.drawPath(path)
                    qp.end()
                    lbl.setPixmap(pm)
                    lbl.setStyleSheet("background: transparent;")
                    return lbl

                if cls in ("NSEditableTextField", "NSSecureTextField", "NSSearchField"):
                    le = QLineEdit()
                    le.setPlaceholderText(txt or ("Search" if cls == "NSSearchField" else "Enter text..."))
                    if cls == "NSSecureTextField":
                        le.setEchoMode(QLineEdit.EchoMode.Password)
                        le.textChanged.connect(lambda _v: emit_log("NSSecureTextField textChanged (redacted)"))
                    elif cls == "NSSearchField":
                        le.setClearButtonEnabled(True)
                        # Vector magnifying glass icon on the left (macOS NSSearchField)
                        pm = QPixmap(16, 16)
                        pm.fill(Qt.GlobalColor.transparent)
                        sp_p = QPainter(pm)
                        sp_p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                        ico_col = QColor("#9ea8ba") if self._dark else QColor("#8e8e93")
                        sp_p.setPen(QPen(ico_col, 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                        sp_p.drawEllipse(3, 3, 7, 7)
                        sp_p.drawLine(9, 9, 13, 13)
                        sp_p.end()
                        le.addAction(QIcon(pm), QLineEdit.ActionPosition.LeadingPosition)
                        le.setStyleSheet("QLineEdit { border-radius: 10px; padding: 4px 10px 4px 4px; }")
                        def _on_search(q: str):
                            emit_log(f"NSSearchField filter -> {q!r}")
                            ql = q.strip().lower()
                            for tbl in self._tables:
                                for r in range(tbl.rowCount()):
                                    row_txt = " ".join(
                                        (tbl.item(r, c).text().lower() if tbl.item(r, c) else "")
                                        for c in range(tbl.columnCount())
                                    )
                                    tbl.setRowHidden(r, bool(ql) and ql not in row_txt)
                        le.textChanged.connect(_on_search)
                    else:
                        le.textChanged.connect(lambda v, c=cls: emit_log(f"{c} textChanged -> {v!r}"))
                    return le

                if cls == "NSTextView":
                    te = QTextEdit()
                    te.setPlaceholderText(txt or "Multiline editor...")
                    te.setMinimumHeight(80)
                    te.textChanged.connect(lambda: emit_log("NSTextView textChanged"))
                    self._text_views.append(te)
                    return _attach_overlay_scroll(te)

                if cls == "NSSwitch":
                    sw = MacSwitch(txt or "Toggle", checked=bool(node.get("checked", False)), dark=self._dark)
                    s_key = node.get("state_key")
                    def _on_sw_toggled(st, t=sw.text(), sk=s_key):
                        emit_log(f"NSSwitch [{t}] toggled -> {st}")
                        if sk:
                            self._state_vars[sk] = bool(st)
                            _refresh_state_bindings()
                    sw.toggled.connect(_on_sw_toggled)
                    return sw

                if cls == "NSCheckBox":
                    cb = QCheckBox(txt or "Option")
                    cb.setChecked(bool(node.get("checked", False)))
                    cb.toggled.connect(lambda st, t=cb.text(): emit_log(f"NSCheckBox [{t}] toggled -> {st}"))
                    return cb

                if cls == "NSSlider":
                    sl = QSlider(Qt.Orientation.Horizontal)
                    mn = float(node.get("min_val", 0.0))
                    mx = float(node.get("max_val", 100.0))
                    if mx <= mn:
                        mx = mn + 1.0
                    val = float(node.get("value", (mn + mx) / 2.0))
                    val = max(mn, min(mx, val))
                    sl.setRange(0, 1000)
                    sl.setValue(int(round(((val - mn) / (mx - mn)) * 1000)))
                    sl.valueChanged.connect(
                        lambda tick, lo=mn, hi=mx: emit_log(f"NSSlider valueChanged -> {lo + (tick / 1000.0) * (hi - lo):.2f}")
                    )
                    return sl

                if cls == "NSStepper":
                    step_v = node.get("step")
                    if isinstance(step_v, float) and not step_v.is_integer():
                        sp = MacDoubleStepper(dark=self._dark)
                        sp.setDecimals(2)
                        sp.setSingleStep(step_v)
                        sp.setMinimum(float(node.get("min_val", 0.0)))
                        sp.setMaximum(float(node.get("max_val", 100.0)))
                        sp.setValue(float(node.get("value", node.get("min_val", 0.0))))
                        sp.valueChanged.connect(lambda v, t=txt: emit_log(f"NSStepper [{t or 'value'}] -> {v:.2f}"))
                    else:
                        sp = MacStepper(dark=self._dark)
                        mn_i = _safe_int(node.get("min_val", 0), -2_000_000_000, 2_000_000_000, 0)
                        mx_i = _safe_int(node.get("max_val", 999), -2_000_000_000, 2_000_000_000, 999)
                        if mx_i < mn_i:
                            mx_i = mn_i
                        sp.setMinimum(mn_i)
                        sp.setMaximum(mx_i)
                        if step_v is not None:
                            sp.setSingleStep(max(1, _safe_int(step_v, 1, 2_000_000_000, 1)))
                        sp.setValue(_safe_int(node.get("value", mn_i), mn_i, mx_i, mn_i))
                        sp.valueChanged.connect(lambda v, t=txt: emit_log(f"NSStepper [{t or 'value'}] -> {v}"))
                    if txt:
                        row = QWidget()
                        rl = QHBoxLayout(row)
                        rl.setContentsMargins(0, 0, 0, 0)
                        lbl = QLabel(txt)
                        self._text_labels.append((lbl, 13, "400"))
                        rl.addWidget(lbl, 1)
                        rl.addWidget(sp)
                        return row
                    return sp

                if cls == "NSProgressIndicator":
                    if "value" in node:
                        import math
                        pb = QProgressBar()
                        pb.setTextVisible(False)
                        pb.setFixedHeight(6)
                        v = float(node["value"])
                        pb.setRange(0, 100)
                        if not math.isfinite(v):
                            pct = 100 if v > 0 else 0
                        elif v <= 1.0:
                            pct = int(round(max(0.0, v) * 100))
                        else:
                            pct = int(round(min(100.0, max(0.0, v))))
                        pb.setValue(max(0, min(100, pct)))
                        return pb
                    spn = MacSpinner(size=24, dark=self._dark)
                    if txt:
                        row = QWidget()
                        rl = QHBoxLayout(row)
                        rl.setContentsMargins(0, 0, 0, 0)
                        rl.addWidget(spn)
                        lbl = QLabel(txt)
                        self._text_labels.append((lbl, 13, "400"))
                        rl.addWidget(lbl)
                        rl.addStretch(1)
                        return row
                    return spn

                if cls == "NSDivider":
                    line = QFrame()
                    line.setFrameShape(QFrame.Shape.HLine)
                    line.setFixedHeight(1)
                    line.setStyleSheet("background: rgba(128,128,128,0.28); border: none;")
                    return line

                if cls == "NSSpacer":
                    sp_w = QWidget()
                    sp_w.setMinimumHeight(8)
                    return sp_w

                if cls == "NSBox":
                    gb = QGroupBox((txt or "").replace("&", "&&"))
                    gl = QVBoxLayout(gb)
                    gl.setContentsMargins(12, 12, 12, 12)
                    gl.setSpacing(8)
                    for k in kids:
                        gl.addWidget(_build_widget(k))
                    return gb

                if cls == "NSScrollView":
                    sa = QScrollArea()
                    sa.setWidgetResizable(True)
                    inner = QWidget()
                    inner.setStyleSheet("background: transparent;")
                    il = QVBoxLayout(inner)
                    il.setContentsMargins(4, 4, 4, 4)
                    il.setSpacing(10)
                    for k in kids:
                        il.addWidget(_build_widget(k))
                    il.addStretch(1)
                    sa.setWidget(inner)
                    return _attach_overlay_scroll(sa)

                if cls == "NSDatePicker":
                    row = QWidget()
                    rl = QHBoxLayout(row)
                    rl.setContentsMargins(0, 0, 0, 0)
                    if txt:
                        lbl = QLabel(txt)
                        self._text_labels.append((lbl, 13, "400"))
                        rl.addWidget(lbl, 1)
                    dt = QDateTimeEdit(QDateTime.currentDateTime())
                    dt.setObjectName("macDatePicker")
                    dt.setCalendarPopup(True)
                    cal = MacCalendar()
                    cal.setObjectName("macCalendar")
                    dt.setCalendarWidget(cal)
                    cal.set_dark_mode(self._dark)
                    dt.dateTimeChanged.connect(lambda v, t=txt: emit_log(f"NSDatePicker [{t or 'date'}] -> {v.toString(Qt.DateFormat.ISODate)}"))
                    rl.addWidget(dt)
                    return row

                if cls == "ColorView":
                    hx = node.get("color_hex") or "#007aff"
                    bind_var = node.get("bind_var")
                    if bind_var and bind_var in self._state_vars:
                        hx = str(self._state_vars[bind_var])
                    cw_v = QFrame()
                    cw_v.setMinimumSize(64, 36)
                    cw_v.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
                    cw_v.setStyleSheet(f"background: {hx}; border-radius: 6px;")
                    if bind_var:
                        self._color_views.setdefault(bind_var, []).append(cw_v)
                    return cw_v

                if cls == "NSColorWell":
                    row = QWidget()
                    rl = QHBoxLayout(row)
                    rl.setContentsMargins(0, 0, 0, 0)
                    if txt:
                        lbl = QLabel(txt)
                        self._text_labels.append((lbl, 13, "400"))
                        rl.addWidget(lbl, 1)
                    init_hex = node.get("color_hex") or "#007aff"
                    bind_var = node.get("bind_var")
                    if bind_var and bind_var in self._state_vars:
                        init_hex = str(self._state_vars[bind_var])
                    supports_op = bool(node.get("supports_opacity", True))
                    well_style = node.get("well_style") or "expanded"
                    initial_col = QColor(init_hex) if QColor(init_hex).isValid() else QColor("#007aff")

                    def _apply_well_color(col: QColor, bvar=bind_var, label_txt=txt, sup_op=supports_op):
                        out_hx = col.name(QColor.NameFormat.HexArgb) if (sup_op and col.alpha() < 255) else col.name(QColor.NameFormat.HexRgb)
                        if bvar:
                            self._state_vars[bvar] = out_hx
                            for cv in self._color_views.get(bvar, []):
                                cv.setStyleSheet(f"background: {out_hx}; border-radius: 6px;")
                            _refresh_state_bindings()
                        emit_log(f"NSColorWell [{label_txt or 'color'}] -> {out_hx}")

                    def _open_shared_panel(well_ref: MacColorWell, sup_op=supports_op):
                        self._active_color_well = well_ref
                        if self._shared_color_panel is None:
                            self._shared_color_panel = MacColorPanel(
                                well_ref.current_color(),
                                title="Colors",
                                dark=self._dark,
                                supports_opacity=sup_op,
                                parent=self,
                            )
                            def _on_panel_color(c: QColor):
                                if self._active_color_well is not None:
                                    self._active_color_well.set_color(c, emit_signal=True)
                            def _on_panel_act(panel_active: bool):
                                if panel_active:
                                    self._set_app_nap(False)
                                    self._publish_global_menu_dbus()
                                elif not self.isActiveWindow():
                                    self._set_app_nap(True, deep=self.isMinimized())
                                    self._shared_color_panel.sync_focus_appearance(False)
                                    QTimer.singleShot(120, lambda: self._clear_global_menu_dbus() if QApplication.activeWindow() is None else None)
                            self._shared_color_panel.colorSelected.connect(_on_panel_color)
                            self._shared_color_panel.activationChanged.connect(_on_panel_act)
                        self._shared_color_panel.configure(well_ref.current_color(), sup_op)
                        self._shared_color_panel.move(well_ref.mapToGlobal(well_ref.rect().topRight()) + QPoint(10, -20))
                        self._shared_color_panel.show()
                        self._shared_color_panel.raise_()
                        self._shared_color_panel.activateWindow()

                    well = MacColorWell(
                        initial_col,
                        supports_opacity=supports_op,
                        style_mode=well_style,
                        on_open_panel=_open_shared_panel,
                    )
                    well.colorChanged.connect(_apply_well_color)
                    if bind_var:
                        self._color_wells[bind_var] = well
                    rl.addWidget(well)
                    return row

                if cls in ("NSGridView", "NSMatrix", "NSForm"):
                    gw = QWidget()
                    gl = QGridLayout(gw)
                    gl.setContentsMargins(4, 4, 4, 4)
                    gl.setSpacing(10)
                    cols = 2
                    for idx, k in enumerate(kids):
                        gl.addWidget(_build_widget(k), idx // cols, idx % cols)
                    return gw

                if cls == "NSTabView":
                    tw = QTabWidget()
                    for idx, k in enumerate(kids):
                        tab_lbl = k.get("tab_title") or k.get("text") or f"Tab {idx + 1}"
                        tw.addTab(_build_widget(k), tab_lbl)
                    tw.currentChanged.connect(lambda idx: emit_log(f"NSTabView switched -> tab {idx}"))
                    return tw

                if "TextField" in cls:
                    lbl = QLabel(txt)
                    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    lbl.setWordWrap(True)
                    fsz = int(round(node.get("font_size") or 13))
                    wt = "700" if node.get("is_bold") else "400"
                    self._text_labels.append((lbl, fsz, wt))
                    return lbl

                if cls == "NSZStackView":
                    _z_align_map = {
                        "topLeading": Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft,
                        "top": Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter,
                        "topTrailing": Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight,
                        "leading": Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                        "center": Qt.AlignmentFlag.AlignCenter,
                        "trailing": Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                        "bottomLeading": Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignLeft,
                        "bottom": Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter,
                        "bottomTrailing": Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight,
                    }
                    z_flag = _z_align_map.get(node.get("z_align", "center"), Qt.AlignmentFlag.AlignCenter)
                    zbox = QFrame()
                    zbox.setObjectName("macTransparentBox")
                    zl = QGridLayout(zbox)
                    zl.setContentsMargins(8, 8, 8, 8)
                    for k in kids:
                        zl.addWidget(_build_widget(k), 0, 0, z_flag)
                    return zbox

                # StackView or generic container
                box = QFrame()
                box.setObjectName("macTransparentBox")
                if "StackView" in cls and not kids:
                    return box
                lay = QHBoxLayout(box) if node.get("stack_orient", 1) == 0 else QVBoxLayout(box)
                lay.setContentsMargins(16, 10, 16, 10)
                lay.setSpacing(12)
                lay.addStretch(1)
                for k in kids:
                    w = _build_widget(k)
                    if "Button" in k.get("class", "") or "SegmentedControl" in k.get("class", "") or "ImageView" in k.get("class", ""):
                        lay.addWidget(w, 0, Qt.AlignmentFlag.AlignCenter)
                    else:
                        lay.addWidget(w)
                lay.addStretch(1)
                return box

            # Build top-level window body directly on the window surface (no redundant inner card)
            root_kids = root_node.get("children", [])
            if len(root_kids) == 1 and root_kids[0].get("class") == "NSView" and root_node.get("constraints"):
                root_kids = root_kids[0].get("children", [])
            if len(root_kids) == 1 and "SplitView" in root_kids[0].get("class", ""):
                body_lay.addWidget(_build_widget(root_kids[0]), 1)
            elif root_kids and (
                (all(k.get("rect") is not None for k in root_kids) and (len(root_kids) == 1 or any((k["rect"][0] != 0.0 or k["rect"][1] != 0.0) for k in root_kids)))
                or bool(root_node.get("constraints"))
            ):
                # Explicit AppKit Cocoa coordinates (bottom-left origin) + Auto Layout constraints solver
                canvas = QWidget()
                canvas.setMinimumSize(win_w - 20, win_h - 36)
                c_list = root_node.get("constraints") or []
                geom_by_id = {}
                for k in root_kids:
                    rx, ry, rkw, rkh = k.get("rect") or (20.0, 20.0, 160.0, 32.0)
                    geom_by_id[k.get("id", "")] = [float(rx), float(ry), float(rkw), float(rkh)]
                # Pass 1: resolve width & height
                for c in c_list:
                    fid = c.get("first_id", "")
                    if fid not in geom_by_id:
                        continue
                    g = geom_by_id[fid]
                    attr = c.get("first_attr", 0)
                    cv = float(c.get("const", 0.0))
                    if attr == 7:
                        g[2] = max(16.0, cv)
                    elif attr == 8:
                        g[3] = max(16.0, cv)
                # Pass 2: resolve positional anchors (including sibling second_id references)
                for _pass in range(2):
                    for c in c_list:
                        fid = c.get("first_id", "")
                        if fid not in geom_by_id:
                            continue
                        g = geom_by_id[fid]
                        attr = c.get("first_attr", 0)
                        if attr in (7, 8):
                            continue
                        sid = c.get("second_id")
                        sattr = c.get("second_attr", 0)
                        cv = float(c.get("const", 0.0))
                        ref_val = 0.0
                        if sid and sid in geom_by_id:
                            sg = geom_by_id[sid]
                            if sattr in (1, 5):
                                ref_val = sg[0]
                            elif sattr in (2, 6):
                                ref_val = sg[0] + sg[2]
                            elif sattr == 3:
                                ref_val = sg[1] + sg[3]
                            elif sattr == 4:
                                ref_val = sg[1]
                            elif sattr == 9:
                                ref_val = sg[0] + sg[2] / 2.0
                            elif sattr == 10:
                                ref_val = sg[1] + sg[3] / 2.0
                        if attr in (1, 5):  # left / leading
                            g[0] = ref_val + cv
                        elif attr in (2, 6):  # right / trailing
                            base_r = ref_val if (sid and sid in geom_by_id) else (win_w - 20)
                            g[0] = base_r + cv - g[2]
                        elif attr == 3:  # top (Cocoa bottom-left y)
                            top_ref = ref_val if (sid and sid in geom_by_id) else (win_h - 36)
                            g[1] = max(0.0, top_ref - cv - g[3])
                        elif attr == 4:  # bottom
                            g[1] = ref_val + cv
                        elif attr == 9:  # centerX
                            cx_ref = ref_val if (sid and sid in geom_by_id) else ((win_w - 20) / 2.0)
                            g[0] = cx_ref - g[2] / 2.0 + cv
                        elif attr == 10:  # centerY
                            cy_ref = ref_val if (sid and sid in geom_by_id) else ((win_h - 36) / 2.0)
                            g[1] = cy_ref - g[3] / 2.0 - cv
                for k in root_kids:
                    x, y, kw, kh = geom_by_id.get(k.get("id", ""), k.get("rect") or (20.0, 20.0, 160.0, 32.0))
                    w = _build_widget(k)
                    w.setParent(canvas)
                    cx = _safe_int(x, -10000, 10000, 0)
                    cw = _safe_int(kw, 1, 4000, 100)
                    ch = _safe_int(kh, 1, 4000, 28)
                    cy = _safe_int(y, -10000, 10000, 0)
                    qt_y = max(0, min(4000, win_h - 36 - cy - ch))
                    w.setGeometry(cx, qt_y, cw, ch)
                body_lay.addWidget(canvas, 1)
            else:
                body_lay.setContentsMargins(24, 16, 24, 20)
                body_lay.setSpacing(12)
                body_lay.addStretch(1)
                for k in root_kids:
                    w = _build_widget(k)
                    if "Button" in k.get("class", "") or "SegmentedControl" in k.get("class", ""):
                        body_lay.addWidget(w, 0, Qt.AlignmentFlag.AlignHCenter)
                    else:
                        body_lay.addWidget(w)
                body_lay.addStretch(1)

            s_lay.addWidget(body_host, 1)
            outer.addWidget(shell)

            self._apply_theme()
            if tree.get("error"):
                emit_log(f"NIB Error: {tree['error']}")
            elif not roots_list:
                emit_log(f"Warning: {os.path.basename(source_path)} returned 0 UI roots")
            emit_log(f"Window initialized: {title!r} ({win_w}x{win_h})")
            for dyn in root_node.get("objc_dynamic") or []:
                emit_log(f"ObjC Dynamic Runtime -> {dyn}")
            si_cfg = root_node.get("status_item")
            if si_cfg:
                from PySide6.QtWidgets import QMenu, QSystemTrayIcon
                pm_tray = QPixmap(22, 22)
                pm_tray.fill(Qt.GlobalColor.transparent)
                tp = QPainter(pm_tray)
                tp.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                tp.setPen(Qt.PenStyle.NoPen)
                tp.setBrush(QColor("#0a84ff"))
                tp.drawEllipse(3, 3, 16, 16)
                tp.end()
                tray = QSystemTrayIcon(QIcon(pm_tray), self)
                tray.setToolTip(si_cfg.get("title", "macOS Status Item"))
                tmenu = QMenu(self)
                for it_lbl in si_cfg.get("items", ["Show Window", "Quit"]):
                    act = tmenu.addAction(it_lbl)
                    act.triggered.connect(lambda _=False, lbl=it_lbl: emit_log(f"NSStatusItem action -> [{lbl}]"))
                tray.setContextMenu(tmenu)
                if QSystemTrayIcon.isSystemTrayAvailable():
                    tray.show()
                self._tray_icon = tray
                self._tray_menu = tmenu
                emit_log(f"NSStatusItem initialized -> {si_cfg.get('title', 'Status')!r}")

        def _apply_theme(self):
            rad = 0 if self.isMaximized() else 12
            self._shell.setStyleSheet(self._shell_css_fn(rad, self._dark))
            self._traffic_lights.set_dark_mode(self._dark)
            for w in self.findChildren(QWidget):
                if hasattr(w, "set_dark_mode") and w is not self._traffic_lights:
                    w.set_dark_mode(self._dark)
            if self._dark:
                self._tbar.setStyleSheet(f"QFrame#macTitlebar {{ background: rgba(255,255,255,0.035); border: none; border-top-left-radius: {rad}px; border-top-right-radius: {rad}px; }}")
                self._tlbl.setStyleSheet("color: #e5e9f0; font-weight: 600; font-size: 12px; background: transparent;")
                if hasattr(self, "_sb_hdr"):
                    self._sb_hdr.setStyleSheet("color: #8f9bb3; font-size: 10px; font-weight: 700; padding-left: 8px; background: transparent;")
                for sb in self._seg_boxes:
                    sb.set_dark_mode(True)
                for lbl, fsz, wt in self._text_labels:
                    lbl.setStyleSheet(f"color: #f0f3f8; font-size: {fsz}px; font-weight: {wt}; background: transparent;")
            else:
                self._tbar.setStyleSheet(f"QFrame#macTitlebar {{ background: rgba(0,0,0,0.03); border: none; border-top-left-radius: {rad}px; border-top-right-radius: {rad}px; }}")
                self._tlbl.setStyleSheet("color: #1d1d1f; font-weight: 600; font-size: 12px; background: transparent;")
                if hasattr(self, "_sb_hdr"):
                    self._sb_hdr.setStyleSheet("color: #6e6e73; font-size: 10px; font-weight: 700; padding-left: 8px; background: transparent;")
                for sb in self._seg_boxes:
                    sb.set_dark_mode(False)
                for lbl, fsz, wt in self._text_labels:
                    lbl.setStyleSheet(f"color: #1d1d1f; font-size: {fsz}px; font-weight: {wt}; background: transparent;")

        def _set_app_nap(self, nap: bool, deep: bool = False) -> None:
            nap = bool(nap)
            deep = bool(deep) and nap
            if nap == self._app_nap and (not nap or deep == getattr(self, "_app_nap_deep", False)):
                return
            self._app_nap = nap
            self._app_nap_deep = deep
            for w in self.findChildren(QWidget):
                if hasattr(w, "set_app_nap"):
                    w.set_app_nap(nap)
            if console_win is not None:
                console_win.set_app_nap_state(nap, deep=deep)
            emit_log("[App Nap] Entered low-power state (timers suspended)" if nap else "[App Nap] Resumed active state (full timer rate)")

        def changeEvent(self, event):
            from PySide6.QtCore import QEvent
            et = event.type()
            if et == QEvent.Type.WindowStateChange:
                if self.isMaximized():
                    self._outer_lay.setContentsMargins(0, 0, 0, 0)
                else:
                    self._outer_lay.setContentsMargins(8, 8, 8, 8)
                self._apply_theme()
                if self.isMinimized():
                    self._set_app_nap(True, deep=True)
                elif self.isActiveWindow():
                    self._set_app_nap(False)
            elif et == QEvent.Type.ActivationChange:
                panel_active = bool(self._shared_color_panel is not None and self._shared_color_panel.isVisible() and self._shared_color_panel.isActiveWindow())
                if self.isActiveWindow() or panel_active:
                    self._was_activated = True
                    if not self.isMinimized():
                        self._set_app_nap(False)
                    if self._shared_color_panel is not None and self._shared_color_panel.isVisible():
                        self._shared_color_panel.sync_focus_appearance(True)
                    self._publish_global_menu_dbus()
                elif self._was_activated or self.isMinimized():
                    self._set_app_nap(True, deep=self.isMinimized())
                    if self._shared_color_panel is not None and self._shared_color_panel.isVisible():
                        self._shared_color_panel.sync_focus_appearance(False)
                    QTimer.singleShot(120, lambda: self._clear_global_menu_dbus() if QApplication.activeWindow() is None else None)
            super().changeEvent(event)

        def _publish_global_menu_dbus(self) -> bool:
            menus_def = root_node.get("menus")
            if not menus_def:
                return False
            try:
                from PySide6.QtDBus import QDBus, QDBusConnection, QDBusInterface
                bus = QDBusConnection.sessionBus()
                if not bus.isConnected() or not bus.interface() or not bus.interface().isServiceRegistered("org.macos.GlobalMenu"):
                    return False
                iface = QDBusInterface("org.macos.GlobalMenu", "/org/macos/GlobalMenu", "org.macos.GlobalMenu", bus)
                if not iface.isValid():
                    return False
                if self._dbus_listener is None:
                    win_ref = self
                    class _PyGlobalMenuListener(QObject):
                        @Slot(str)
                        def onActionTriggered(self, action_id: str):
                            parts = action_id.split(":")
                            if len(parts) < 3 or parts[0] != str(os.getpid()):
                                return
                            if parts[1].startswith("g") and parts[1][1:] == str(win_ref._menu_gen):
                                item_id = int(parts[2]) if parts[2].isdigit() else -1
                                entry = win_ref._menu_actions.get(item_id)
                                if entry:
                                    mt, il = entry
                                    win_ref._trigger_menu_action(mt, il)
                    self._dbus_listener = _PyGlobalMenuListener(self)
                    bus.connect("org.macos.GlobalMenu", "/org/macos/GlobalMenu", "org.macos.GlobalMenu", "ActionTriggered", self._dbus_listener, SLOT("onActionTriggered(QString)"))
                if self._menu_gen == 0:
                    self._menu_gen = 1
                self._menu_actions.clear()
                next_id = 1
                serialized = []
                register_shortcuts = not hasattr(self, "_registered_menu_shortcuts")
                if register_shortcuts:
                    self._registered_menu_shortcuts = []
                for mdef in menus_def:
                    mt = mdef.get("title", "Menu")
                    sub_items = []
                    for raw_it in mdef.get("items", ["Action"]):
                        il = raw_it.get("title", "Action") if isinstance(raw_it, dict) else str(raw_it)
                        sc = raw_it.get("shortcut", "") if isinstance(raw_it, dict) else ""
                        aid = next_id
                        next_id += 1
                        self._menu_actions[aid] = (mt, il)
                        item_obj = {"id": aid, "title": il, "enabled": True}
                        if sc:
                            item_obj["shortcut"] = sc
                            if register_shortcuts:
                                qs = QShortcut(QKeySequence(sc), self)
                                qs.setContext(Qt.ShortcutContext.ApplicationShortcut)
                                qs.activated.connect(lambda mt_c=mt, il_c=il: self._trigger_menu_action(mt_c, il_c))
                                self._registered_menu_shortcuts.append(qs)
                        sub_items.append(item_obj)
                    serialized.append({"title": mt, "enabled": True, "items": sub_items})
                payload = {
                    "pid": os.getpid(),
                    "gen": self._menu_gen,
                    "app": self.windowTitle() or "SwiftUI Window",
                    "menus": serialized,
                }
                iface.call(QDBus.CallMode.NoBlock, "SetMenu", json.dumps(payload, separators=(",", ":")))
                return True
            except Exception:
                return False

        def _trigger_menu_action(self, mt: str, il: str) -> None:
            emit_log(f"NSMenu [{mt} -> {il}] triggered")
            low = il.lower()
            if low in ("quit", "exit"):
                self._clear_global_menu_dbus()
                QApplication.quit()
                return
            if "reset" in low and getattr(self, "_color_wells", None):
                defaults = getattr(self, "_initial_color_vars", {})
                for bvar, w_ref in self._color_wells.items():
                    if bvar in defaults:
                        w_ref.set_color(QColor(defaults[bvar]), emit_signal=True)
            elif "apple blue" in low and getattr(self, "_color_wells", None):
                for bvar in ("expandedColor", "minimalColor", "compactColor"):
                    if bvar in self._color_wells:
                        self._color_wells[bvar].set_color(QColor("#007aff"), emit_signal=True)
            elif "emerald green" in low and getattr(self, "_color_wells", None):
                for bvar in ("expandedColor", "minimalColor", "opaqueColor"):
                    if bvar in self._color_wells:
                        self._color_wells[bvar].set_color(QColor("#34c759"), emit_signal=True)
            elif "sunset orange" in low and getattr(self, "_color_wells", None):
                if "expandedColor" in self._color_wells:
                    self._color_wells["expandedColor"].set_color(QColor("#ff9500"), emit_signal=True)
                if "customColor" in self._color_wells:
                    self._color_wells["customColor"].set_color(QColor("#ccff9500"), emit_signal=True)

        def _clear_global_menu_dbus(self) -> None:
            try:
                from PySide6.QtDBus import QDBus, QDBusConnection, QDBusInterface
                bus = QDBusConnection.sessionBus()
                if not bus.isConnected() or not bus.interface() or not bus.interface().isServiceRegistered("org.macos.GlobalMenu"):
                    return
                iface = QDBusInterface("org.macos.GlobalMenu", "/org/macos/GlobalMenu", "org.macos.GlobalMenu", bus)
                if iface.isValid():
                    iface.call(QDBus.CallMode.NoBlock, "ClearMenu", str(os.getpid()))
            except Exception:
                pass

        def _hit_edges(self, pos) -> Qt.Edge:
            if self.isMaximized():
                return Qt.Edge(0)
            m = 12
            x, y, w, h = pos.x(), pos.y(), self.width(), self.height()
            edges = Qt.Edge(0)
            if x <= m:
                edges |= Qt.Edge.LeftEdge
            elif x >= w - m:
                edges |= Qt.Edge.RightEdge
            if y <= m:
                edges |= Qt.Edge.TopEdge
            elif y >= h - m:
                edges |= Qt.Edge.BottomEdge
            return edges

        def _update_resize_cursor(self, edges: Qt.Edge) -> None:
            horiz = bool(edges & (Qt.Edge.LeftEdge | Qt.Edge.RightEdge))
            vert = bool(edges & (Qt.Edge.TopEdge | Qt.Edge.BottomEdge))
            if (edges & Qt.Edge.LeftEdge and edges & Qt.Edge.TopEdge) or (
                edges & Qt.Edge.RightEdge and edges & Qt.Edge.BottomEdge
            ):
                self.setCursor(Qt.CursorShape.SizeFDiagCursor)
            elif (edges & Qt.Edge.RightEdge and edges & Qt.Edge.TopEdge) or (
                edges & Qt.Edge.LeftEdge and edges & Qt.Edge.BottomEdge
            ):
                self.setCursor(Qt.CursorShape.SizeBDiagCursor)
            elif horiz:
                self.setCursor(Qt.CursorShape.SizeHorCursor)
            elif vert:
                self.setCursor(Qt.CursorShape.SizeVerCursor)
            else:
                self.unsetCursor()

        def event(self, ev):
            if ev.type() == QEvent.Type.HoverMove and self._drag_pos is None and not self._resize_edges:
                self._update_resize_cursor(self._hit_edges(ev.position()))
            elif ev.type() == QEvent.Type.HoverLeave and self._drag_pos is None and not self._resize_edges:
                self.unsetCursor()
            elif ev.type() == QEvent.Type.KeyPress:
                mods = ev.modifiers()
                if mods & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier):
                    key_txt = QKeySequence(ev.key()).toString().upper()
                    for mdef in (root_node.get("menus") or []):
                        mt = mdef.get("title", "Menu")
                        for raw_it in mdef.get("items", []):
                            if isinstance(raw_it, dict) and raw_it.get("shortcut"):
                                sc = raw_it["shortcut"].split("+")[-1].upper()
                                if sc == key_txt:
                                    self._trigger_menu_action(mt, raw_it.get("title", "Action"))
                                    return True
            return super().event(ev)

        def leaveEvent(self, event):
            if self._drag_pos is None and not self._resize_edges:
                self.unsetCursor()
            super().leaveEvent(event)

        def mouseDoubleClickEvent(self, event):
            if event.button() == Qt.MouseButton.LeftButton and event.position().y() <= 52 and not self._hit_edges(event.position()):
                self.showNormal() if self.isMaximized() else self.showMaximized()

        def mousePressEvent(self, event):
            if event.button() == Qt.MouseButton.LeftButton:
                edges = self._hit_edges(event.position())
                if edges:
                    wh = self.windowHandle()
                    if wh is not None and wh.startSystemResize(edges):
                        return
                    self._resize_edges = edges
                    self._resize_start_geom = self.geometry()
                    self._resize_start_pos = event.globalPosition().toPoint()
                    return
                if event.position().y() <= 52:
                    wh = self.windowHandle()
                    if wh is not None and wh.startSystemMove():
                        return
                    self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

        def mouseMoveEvent(self, event):
            if self._resize_edges and self._resize_start_geom is not None:
                delta = event.globalPosition().toPoint() - self._resize_start_pos
                g = self._resize_start_geom.adjusted(0, 0, 0, 0)
                min_w, min_h = self.minimumWidth(), self.minimumHeight()
                if self._resize_edges & Qt.Edge.LeftEdge:
                    new_left = min(g.right() - min_w + 1, g.left() + delta.x())
                    g.setLeft(new_left)
                elif self._resize_edges & Qt.Edge.RightEdge:
                    g.setRight(max(g.left() + min_w - 1, g.right() + delta.x()))
                if self._resize_edges & Qt.Edge.TopEdge:
                    new_top = min(g.bottom() - min_h + 1, g.top() + delta.y())
                    g.setTop(new_top)
                elif self._resize_edges & Qt.Edge.BottomEdge:
                    g.setBottom(max(g.top() + min_h - 1, g.bottom() + delta.y()))
                self.setGeometry(g)
                return
            if self._drag_pos is not None:
                self.move(event.globalPosition().toPoint() - self._drag_pos)

        def mouseReleaseEvent(self, event):
            self._drag_pos = None
            self._resize_edges = Qt.Edge(0)
            self._resize_start_geom = None
            self._resize_start_pos = None

        def closeEvent(self, event):
            emit_log("Window closing.")
            self._clear_global_menu_dbus()
            if getattr(self, "_tray_icon", None) is not None:
                self._tray_icon.hide()
                self._tray_icon.deleteLater()
                self._tray_icon = None
            if getattr(self, "_tray_menu", None) is not None:
                self._tray_menu.deleteLater()
                self._tray_menu = None
            if console_win is not None:
                console_win.close()
            super().closeEvent(event)

    win = RuntimeMacWindow()
    if out_png:
        from PySide6.QtCore import QEvent
        win.show()
        app.processEvents()
        sh = win.sizeHint()
        win.resize(max(win.width(), sh.width() + 6), max(win.height(), sh.height() + 6))
        app.processEvents()
        ok = win.grab().save(out_png)
        win.close()
        win.deleteLater()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        app.processEvents()
        print({"saved": ok, "out_png": out_png, "source": source_path})
        return 0 if ok else 1

    if console_win is not None:
        console_win.show()
    win.show()
    app.processEvents()
    sh = win.sizeHint()
    win.resize(max(win.width(), sh.width() + 6), max(win.height(), sh.height() + 6))
    win.raise_()
    win.activateWindow()
    return app.exec()


def main() -> int:
    ap = argparse.ArgumentParser(description="Execute macOS Swift/ObjC/SwiftUI windows natively on Linux")
    ap.add_argument("source", help="Path to .swift or .m file")
    ap.add_argument("--png", help="Render headless PNG instead of opening live interactive window")
    ap.add_argument("--theme", choices=("auto", "dark", "light"), default="auto", help="macOS appearance mode (default: auto from source/OS)")
    args = ap.parse_args()
    return launch_executable_window(args.source, out_png=args.png, theme=args.theme)


if __name__ == "__main__":
    raise SystemExit(main())
