#!/usr/bin/env python3
"""
macOS 27 ("Golden Gate" / Liquid Glass) Interactive Dock Prototype for Ubuntu.
Loads real Ubuntu favorite apps (.desktop), renders a translucent Liquid Glass capsule
with specular optical rim, Gaussian magnification curve, 60fps spring interpolation,
squircle tooltips, running indicator dots, and real app launching on click.
"""

import argparse
import configparser
import math
import os
import shlex
import subprocess
import sys
import urllib.parse
from typing import Dict, List, Optional

from PySide6.QtCore import QEasingCurve, QPoint, QPointF, QPropertyAnimation, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetrics, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QWidget


DESKTOP_DIRS = [
    os.path.expanduser("~/.local/share/applications"),
    "/var/lib/snapd/desktop/applications",
    "/usr/share/applications",
    "/usr/local/share/applications",
]


def _find_desktop_file(desktop_id: str) -> Optional[str]:
    for d in DESKTOP_DIRS:
        p = os.path.join(d, desktop_id)
        if os.path.isfile(p):
            return p
    return None


def _parse_desktop_entry(path: str) -> Optional[Dict[str, str]]:
    cp = configparser.ConfigParser(interpolation=None)
    try:
        cp.read(path, encoding="utf-8")
        if "Desktop Entry" not in cp:
            return None
        sec = cp["Desktop Entry"]
        name = sec.get("Name", os.path.basename(path))
        icon = sec.get("Icon", "")
        exe = sec.get("Exec", "")
        return {"name": name, "icon": icon, "exec": exe}
    except Exception:
        return None


def _load_icon_pixmap(icon_name: str, size: int = 128) -> QPixmap:
    if not icon_name:
        return QIcon.fromTheme("application-x-executable").pixmap(size, size)
    if os.path.isfile(icon_name):
        pm = QPixmap(icon_name)
        if not pm.isNull():
            return pm.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    ic = QIcon.fromTheme(icon_name)
    if ic.isNull():
        ic = QIcon.fromTheme("application-x-executable")
    pm = ic.pixmap(size, size)
    return pm


def _make_show_apps_pixmap(size: int = 128) -> QPixmap:
    """Load Ubuntu's official Show Apps logo SVG (view-app-grid-ubuntu-symbolic.svg) tinted crisp white."""
    svg_path = "/usr/share/icons/Yaru/scalable/actions/view-app-grid-ubuntu-symbolic.svg"
    if os.path.isfile(svg_path):
        try:
            from PySide6.QtSvg import QSvgRenderer
            with open(svg_path, "r", encoding="utf-8", errors="replace") as f:
                svg_txt = f.read().replace("currentColor", "#f5f7fa").replace("#808080", "#f5f7fa")
            renderer = QSvgRenderer(svg_txt.encode("utf-8"))
            if renderer.isValid():
                pm = QPixmap(size, size)
                pm.fill(Qt.GlobalColor.transparent)
                p = QPainter(pm)
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                pad = -size * 0.13
                renderer.render(p, QRectF(pad, pad, size - pad * 2, size - pad * 2))
                # Ensure crisp white tint across all opaque SVG pixels
                p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
                p.fillRect(pm.rect(), QColor("#f5f7fa"))
                p.end()
                return pm
        except Exception:
            pass
    return _load_icon_pixmap("view-app-grid-ubuntu-symbolic", size)


def _get_running_process_info() -> tuple[str, List[Dict[str, str]]]:
    """Return (all_proc_text_lower, extra_gui_apps) from current user processes."""
    proc_blob = ""
    extras: List[Dict[str, str]] = []
    seen_extras = set()
    try:
        r = subprocess.run(
            ["ps", "-u", os.environ.get("USER", "fbetancourt"), "-o", "pid=,comm=,args="],
            capture_output=True, text=True, timeout=2,
        )
        proc_blob = r.stdout.lower()
        for line in r.stdout.splitlines():
            parts = line.strip().split(None, 2)
            if len(parts) < 3:
                continue
            comm, args = parts[1].lower(), parts[2]
            if "python" in comm and "macos-wireframe-lab" in args and "liquid_glass_dock" not in args:
                tokens = shlex.split(args)
                py_tok = next((t for t in tokens if t.endswith(".py")), tokens[-1])
                base_py = os.path.basename(py_tok)
                name = "macOS Runtime" if base_py == "macos_runtime_runner.py" else base_py
                if name not in seen_extras:
                    seen_extras.add(name)
                    extras.append({"name": name, "icon": "application-x-executable", "exec": ""})
    except Exception:
        pass
    return proc_blob, extras


def _get_network_volumes() -> List[Dict[str, str]]:
    """Detect shared volumes / network mounts via gio mount -l (e.g. Jetson_Downloads)."""
    vols: List[Dict[str, str]] = []
    try:
        r = subprocess.run(["gio", "mount", "-l"], capture_output=True, text=True, timeout=2)
        for line in r.stdout.splitlines():
            s = line.strip()
            if s.startswith("Volume(") or s.startswith("Mount("):
                vname = s.split(":", 1)[1].strip() if ":" in s else ""
                if vname and "Samsung" not in vname and "APPLE" not in vname:
                    vols.append({
                        "name": vname,
                        "icon": "folder-remote",
                        "exec": f"nautilus {shlex.quote(os.path.expanduser('~/Downloads'))}",
                    })
    except Exception:
        pass
    return vols


def _read_ubuntu_dock_settings() -> Dict[str, object]:
    """Read live Ubuntu Desktop -> Dock settings from org.gnome.shell.extensions.dash-to-dock."""
    cfg: Dict[str, object] = {"icon_size": 46.0, "auto_hide": False, "show_trash": True, "show_mounts": True}
    try:
        r = subprocess.run(
            ["gsettings", "list-recursively", "org.gnome.shell.extensions.dash-to-dock"],
            capture_output=True, text=True, timeout=2,
        )
        for line in r.stdout.splitlines():
            parts = line.split(None, 2)
            if len(parts) < 3:
                continue
            key, val = parts[1], parts[2].strip()
            if key == "dash-max-icon-size":
                cfg["icon_size"] = float(max(24, min(64, int(val))))
            elif key == "dock-fixed":
                cfg["auto_hide"] = (val == "false")
            elif key == "show-trash":
                cfg["show_trash"] = (val == "true")
            elif key == "show-mounts":
                cfg["show_mounts"] = (val == "true")
    except Exception:
        pass
    return cfg


def get_ubuntu_dock_items(dock_cfg: Optional[Dict[str, object]] = None) -> List[Dict]:
    items: List[Dict] = []
    # Show Apps (macOS 27 / Ubuntu official logo)
    items.append({
        "kind": "app",
        "id": "show-apps",
        "name": "Show Apps",
        "exec": "gdbus call --session --dest org.gnome.Shell --object-path /org/gnome/Shell --method org.gnome.Shell.ShowApplications",
        "pixmap": _make_show_apps_pixmap(128),
        "running": False,
    })
    favs: List[str] = []
    try:
        r = subprocess.run(
            ["gsettings", "get", "org.gnome.shell", "favorite-apps"],
            capture_output=True,
            text=True,
            timeout=2,
        )
        raw = r.stdout.strip()
        if raw.startswith("["):
            import ast
            favs = list(ast.literal_eval(raw))
    except Exception:
        favs = []

    if not favs:
        favs = ["google-chrome.desktop", "org.gnome.Nautilus.desktop", "org.gnome.Terminal.desktop"]

    proc_blob, extra_apps = _get_running_process_info()
    match_tokens = {
        "google-chrome.desktop": "chrome",
        "org.gnome.Nautilus.desktop": "nautilus",
        "thunderbird_thunderbird.desktop": "thunderbird",
        "libreoffice-writer.desktop": "soffice",
        "spotify_spotify.desktop": "spotify",
        "snap-store_snap-store.desktop": "snap-store",
        "org.gnome.Settings.desktop": "gnome-control-center",
        "code_code.desktop": "/code",
        "antigravity.desktop": "antigravity",
        "linmerge.desktop": "linmerge",
        "darktower.desktop": "darktower",
        "org.gnome.Terminal.desktop": "gnome-terminal",
    }
    for did in favs:
        p = _find_desktop_file(did)
        if not p:
            continue
        meta = _parse_desktop_entry(p)
        if not meta:
            continue
        tok = match_tokens.get(did, did.split(".")[0].lower())
        items.append({
            "kind": "app",
            "id": did,
            "pinned": True,
            "name": meta["name"],
            "exec": meta["exec"],
            "pixmap": _load_icon_pixmap(meta["icon"], 128),
            "running": tok in proc_blob,
        })

    # Separator + Running extra apps + Shared/Network volumes + Downloads + Trash
    items.append({"kind": "sep"})
    for ex in extra_apps:
        items.append({
            "kind": "app",
            "id": f"extra_{ex['name']}",
            "pinned": False,
            "name": ex["name"],
            "exec": ex["exec"],
            "pixmap": _load_icon_pixmap(ex["icon"], 128),
            "running": True,
        })
    if dock_cfg is None:
        dock_cfg = _read_ubuntu_dock_settings()
    if dock_cfg.get("show_mounts", True):
        for vol in _get_network_volumes():
            items.append({
                "kind": "app",
                "id": f"vol_{vol['name']}",
                "name": vol["name"],
                "exec": vol["exec"],
                "pixmap": _load_icon_pixmap(vol["icon"], 128),
                "running": False,
            })
    items.append({
        "kind": "app",
        "id": "downloads",
        "name": "Downloads",
        "exec": f"nautilus {shlex.quote(os.path.expanduser('~/Downloads'))}",
        "pixmap": _load_icon_pixmap("folder-download", 128),
        "running": False,
    })
    if dock_cfg.get("show_trash", True):
        items.append({
            "kind": "app",
            "id": "trash",
            "name": "Trash",
            "exec": "nautilus trash:///",
            "pixmap": _load_icon_pixmap("user-trash", 128),
            "running": False,
        })
    return items


class LiquidGlassDock(QWidget):
    def __init__(self, items: List[Dict], base_size: float = 46.0, max_scale: float = 1.72):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)

        self.items = items
        self.base_size = base_size
        self.max_scale = max_scale
        self.spacing = 9.0
        self.pad_x = 16.0
        self.dock_h = 66.0
        self.top_headroom = 68.0  # room for magnification lift + floating squircle tooltip
        self.bottom_margin = 10.0

        self.scales = [1.0] * len(items)
        self.target_scales = [1.0] * len(items)
        self.hover_x: Optional[float] = None
        self.hovered_idx: int = -1
        self._item_rects: List[QRectF] = [QRectF() for _ in items]
        self._drag_idx: int = -1
        self._drag_start_x: float = 0.0
        self._drag_moved: bool = False
        self._blurred_bg: Optional[QPixmap] = None
        self._screen_pos = (0, 0)
        self._load_blurred_wallpaper()

        self._resize_for_items()

        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._tick_spring)
        self._anim_timer.start(16)

        self._refresh_timer = QTimer(self)
        self._refresh_timer.timeout.connect(self._refresh_dynamic_items)
        self._refresh_timer.start(2500)

        self._badges: Dict[str, int] = {}
        self._glib_ctx = None
        self._init_unity_badge_listener()

        dock_cfg = _read_ubuntu_dock_settings()
        self.base_size = float(dock_cfg.get("icon_size", base_size))
        self.dock_h = self.base_size + 20.0
        self.auto_hide = bool(dock_cfg.get("auto_hide", False))
        self._is_hidden = False
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._slide_hide)
        self._slide_anim = QPropertyAnimation(self, b"pos", self)
        self._slide_anim.setDuration(200)
        self._slide_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._resize_for_items()

    def _init_unity_badge_listener(self):
        """Subscribe to com.canonical.Unity.LauncherEntry Update signals for live notification badges."""
        try:
            from gi.repository import Gio, GLib
            bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            def _on_signal(_conn, _sender, _path, _iface, _signal, params):
                try:
                    app_uri, props = params.unpack()
                    did = app_uri.replace("application://", "")
                    cnt = int(props.get("count", 0)) if props.get("count-visible", False) else 0
                    self._badges[did] = cnt
                    for it in self.items:
                        if it.get("id") == did:
                            it["badge"] = cnt
                    self.update()
                except Exception:
                    pass
            bus.signal_subscribe(
                None, "com.canonical.Unity.LauncherEntry", "Update", None, None,
                Gio.DBusSignalFlags.NONE, _on_signal,
            )
            self._glib_ctx = GLib.MainContext.default()
            self._dbus_timer = QTimer(self)
            self._dbus_timer.timeout.connect(lambda: self._glib_ctx.iteration(False))
            self._dbus_timer.start(200)
        except Exception:
            pass

    def _slide_hide(self):
        if not self.auto_hide or self._is_hidden:
            return
        scr = QApplication.primaryScreen()
        if not scr:
            return
        geo = scr.availableGeometry()
        x = geo.x() + (geo.width() - self.width()) // 2
        # Keep a 6px hover trigger strip at bottom edge
        y_hidden = geo.y() + geo.height() - 6
        self._is_hidden = True
        self._slide_anim.stop()
        self._slide_anim.setStartValue(self.pos())
        self._slide_anim.setEndValue(QPoint(x, y_hidden))
        self._slide_anim.start()

    def _slide_show(self):
        self._hide_timer.stop()
        if not self._is_hidden:
            return
        scr = QApplication.primaryScreen()
        if not scr:
            return
        geo = scr.availableGeometry()
        x = geo.x() + (geo.width() - self.width()) // 2
        y_shown = geo.y() + geo.height() - self.height() - 4
        self._is_hidden = False
        self._slide_anim.stop()
        self._slide_anim.setStartValue(self.pos())
        self._slide_anim.setEndValue(QPoint(x, y_shown))
        self._slide_anim.start()

    def _resize_for_items(self):
        base_w = self.pad_x * 2 + sum(
            (14.0 if it["kind"] == "sep" else self.base_size) for it in self.items
        ) + self.spacing * max(0, len(self.items) - 1)
        self.win_w = int(base_w + 110)
        self.win_h = int(self.top_headroom + self.dock_h + self.bottom_margin)
        self.resize(self.win_w, self.win_h)
        self.position_bottom_center()

    def _save_pinned_to_gsettings(self):
        pinned = [it["id"] for it in self.items if it.get("pinned") and it.get("id", "").endswith(".desktop")]
        try:
            subprocess.run(["gsettings", "set", "org.gnome.shell", "favorite-apps", repr(pinned)], check=False, timeout=2)
        except Exception:
            pass

    def _refresh_dynamic_items(self):
        if self._drag_idx != -1:
            return
        dock_cfg = _read_ubuntu_dock_settings()
        new_sz = float(dock_cfg.get("icon_size", self.base_size))
        new_ah = bool(dock_cfg.get("auto_hide", self.auto_hide))
        cfg_changed = (abs(new_sz - self.base_size) > 0.5) or (new_ah != self.auto_hide)
        if cfg_changed:
            self.base_size = new_sz
            self.dock_h = new_sz + 20.0
            self.auto_hide = new_ah
            if not self.auto_hide:
                self._slide_show()

        new_items = get_ubuntu_dock_items(dock_cfg)
        for it in new_items:
            if it.get("id") in self._badges:
                it["badge"] = self._badges[it["id"]]
        old_sig = [(it.get("id"), it.get("running")) for it in self.items]
        new_sig = [(it.get("id"), it.get("running")) for it in new_items]
        if old_sig != new_sig or cfg_changed:
            self.items = new_items
            self.scales = [1.0] * len(new_items)
            self.target_scales = [1.0] * len(new_items)
            self._item_rects = [QRectF() for _ in new_items]
            self._resize_for_items()
            self.update()

    def _load_blurred_wallpaper(self):
        """Load active GNOME wallpaper and pre-blur its bottom strip for realistic Liquid Glass refraction."""
        wp_path = ""
        for key in ("picture-uri-dark", "picture-uri"):
            try:
                r = subprocess.run(
                    ["gsettings", "get", "org.gnome.desktop.background", key],
                    capture_output=True, text=True, timeout=2,
                )
                raw = r.stdout.strip().strip("'\"")
                if raw.startswith("file://"):
                    cand = urllib.parse.unquote(raw[7:])
                    if os.path.isfile(cand):
                        wp_path = cand
                        break
            except Exception:
                pass
        if not wp_path:
            return
        pm = QPixmap(wp_path)
        if pm.isNull():
            return
        scr = QApplication.primaryScreen()
        sw, sh = (scr.size().width(), scr.size().height()) if scr else (1920, 1080)
        scaled = pm.scaled(sw, sh, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
        ox = max(0, (scaled.width() - sw) // 2)
        oy = max(0, (scaled.height() - sh) // 2)
        screen_pm = scaled.copy(ox, oy, sw, sh)
        # Dual-pass smooth downscale/upscale Gaussian-like blur
        small = screen_pm.scaled(max(12, sw // 30), max(8, sh // 30), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self._blurred_bg = small.scaled(sw, sh, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)

    def position_bottom_center(self):
        scr = QApplication.primaryScreen()
        if scr:
            geo = scr.availableGeometry()
            x = geo.x() + (geo.width() - self.width()) // 2
            y = geo.y() + geo.height() - self.height() - 4
            self._screen_pos = (x, y)
            self.move(x, y)

    def _compute_layout(self, scales: List[float]):
        widths = [
            14.0 if it["kind"] == "sep" else self.base_size * scales[i]
            for i, it in enumerate(self.items)
        ]
        total_w = self.pad_x * 2 + sum(widths) + self.spacing * max(0, len(self.items) - 1)
        start_x = (self.width() - total_w) / 2.0
        dock_top = self.top_headroom
        dock_rect = QRectF(start_x, dock_top, total_w, self.dock_h)

        cx = start_x + self.pad_x
        rects: List[QRectF] = []
        for i, it in enumerate(self.items):
            w = widths[i]
            if it["kind"] == "sep":
                rects.append(QRectF(cx, dock_top + 14.0, w, self.dock_h - 28.0))
            else:
                lift = (scales[i] - 1.0) * 26.0
                y = dock_top + self.dock_h - 11.0 - w - lift
                rects.append(QRectF(cx, y, w, w))
            cx += w + self.spacing
        return dock_rect, rects

    def _update_targets(self):
        if self.hover_x is None:
            self.target_scales = [1.0] * len(self.items)
            self.hovered_idx = -1
            return

        _, rects = self._compute_layout([1.0] * len(self.items))
        sigma = self.base_size * 1.45
        best_idx = -1
        best_dist = 1e9
        for i, it in enumerate(self.items):
            if it["kind"] == "sep":
                self.target_scales[i] = 1.0
                continue
            center_x = rects[i].center().x()
            dist = abs(self.hover_x - center_x)
            if dist < best_dist:
                best_dist = dist
                best_idx = i
            # Gaussian / bell curve falloff across ~5-7 items
            falloff = math.exp(-(dist * dist) / (2.0 * sigma * sigma))
            self.target_scales[i] = 1.0 + (self.max_scale - 1.0) * falloff

        self.hovered_idx = best_idx if best_dist < self.base_size * 1.15 else -1

    def _tick_spring(self):
        changed = False
        for i in range(len(self.scales)):
            diff = self.target_scales[i] - self.scales[i]
            if abs(diff) > 0.004:
                self.scales[i] += diff * 0.28
                changed = True
            elif self.scales[i] != self.target_scales[i]:
                self.scales[i] = self.target_scales[i]
                changed = True
        if changed:
            self.update()

    def mouseMoveEvent(self, event):
        pos = event.position()
        if self._drag_idx != -1:
            if abs(pos.x() - self._drag_start_x) > 14.0:
                self._drag_moved = True
            if self._drag_moved:
                # Swap pinned item horizontally with neighbor under cursor
                for j, r in enumerate(self._item_rects):
                    if j != self._drag_idx and self.items[j].get("pinned") and r.left() <= pos.x() <= r.right():
                        self.items[self._drag_idx], self.items[j] = self.items[j], self.items[self._drag_idx]
                        self.scales[self._drag_idx], self.scales[j] = self.scales[j], self.scales[self._drag_idx]
                        self._drag_idx = j
                        break
        if pos.y() >= self.top_headroom - 12:
            self.hover_x = pos.x()
        else:
            self.hover_x = None
        self._update_targets()
        self.update()

    def enterEvent(self, event):
        if self.auto_hide:
            self._slide_show()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.hover_x = None
        self._update_targets()
        self.update()
        if self.auto_hide and self._drag_idx == -1:
            self._hide_timer.start(550)

    def _launch_item(self, idx: int):
        it = self.items[idx]
        exe = it.get("exec", "")
        if exe:
            parts = [p for p in shlex.split(exe) if not p.startswith("%")]
            if parts:
                try:
                    subprocess.Popen(parts, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    it["running"] = True
                    self.update()
                except Exception:
                    pass

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            menu = QMenu(self)
            menu.setStyleSheet("QMenu { background: #24262e; color: #f0f2f5; border: 1px solid #3f4352; border-radius: 8px; padding: 4px; } QMenu::item:selected { background: #0a84ff; border-radius: 5px; }")
            if 0 <= self.hovered_idx < len(self.items) and self.items[self.hovered_idx]["kind"] == "app":
                idx = self.hovered_idx
                it = self.items[idx]
                act_open = menu.addAction(f"Open {it['name']}")
                act_pin = None
                act_left = None
                act_right = None
                if it.get("pinned"):
                    act_pin = menu.addAction("Unpin from Dock")
                    act_left = menu.addAction("Move Left")
                    act_right = menu.addAction("Move Right")
                menu.addSeparator()
                act_ah = menu.addAction("Disable Auto-hide" if self.auto_hide else "Enable Auto-hide")
                act_quit = menu.addAction("Close Dock Preview")
                chosen = menu.exec(event.globalPosition().toPoint())
                if chosen == act_open:
                    self._launch_item(idx)
                elif chosen and chosen == act_pin:
                    self.items.pop(idx)
                    self._save_pinned_to_gsettings()
                    self._resize_for_items()
                elif chosen and chosen == act_left and idx > 1 and self.items[idx - 1].get("pinned"):
                    self.items[idx], self.items[idx - 1] = self.items[idx - 1], self.items[idx]
                    self._save_pinned_to_gsettings()
                elif chosen and chosen == act_right and idx + 1 < len(self.items) and self.items[idx + 1].get("pinned"):
                    self.items[idx], self.items[idx + 1] = self.items[idx + 1], self.items[idx]
                    self._save_pinned_to_gsettings()
                elif chosen == act_ah:
                    self.auto_hide = not self.auto_hide
                    if not self.auto_hide:
                        self._slide_show()
                elif chosen == act_quit:
                    self.close()
            else:
                act_ah = menu.addAction("Disable Auto-hide" if self.auto_hide else "Enable Auto-hide")
                act_quit = menu.addAction("Close Dock Preview")
                chosen = menu.exec(event.globalPosition().toPoint())
                if chosen == act_ah:
                    self.auto_hide = not self.auto_hide
                    if not self.auto_hide:
                        self._slide_show()
                elif chosen == act_quit:
                    self.close()
            return

        if event.button() == Qt.MouseButton.LeftButton and 0 <= self.hovered_idx < len(self.items):
            if self.items[self.hovered_idx].get("pinned"):
                self._drag_idx = self.hovered_idx
                self._drag_start_x = event.position().x()
                self._drag_moved = False
            else:
                self._launch_item(self.hovered_idx)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._drag_idx != -1:
            if self._drag_moved:
                self._save_pinned_to_gsettings()
            else:
                self._launch_item(self._drag_idx)
            self._drag_idx = -1
            self._drag_moved = False

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        dock_rect, rects = self._compute_layout(self.scales)
        self._item_rects = rects

        # 1. Soft outer drop shadow beneath dock capsule
        for i in range(3):
            sh = dock_rect.adjusted(-i * 1.2, i * 1.2, i * 1.2, i * 2.0)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, 24 - i * 7))
            p.drawRoundedRect(sh, 21 + i, 21 + i)

        # 2. True uniform compositor-backed translucent Liquid Glass capsule (reflects real content behind)
        p.setBrush(QColor(68, 72, 84, 148))
        rim_grad = QLinearGradient(dock_rect.topLeft(), dock_rect.bottomLeft())
        rim_grad.setColorAt(0.0, QColor(255, 255, 255, 72))
        rim_grad.setColorAt(0.5, QColor(255, 255, 255, 24))
        rim_grad.setColorAt(1.0, QColor(255, 255, 255, 16))
        p.setPen(QPen(rim_grad, 0.85))
        p.drawRoundedRect(dock_rect, 20.0, 20.0)

        # 3. Draw icons, separators, and running indicator dots
        for i, it in enumerate(self.items):
            r = rects[i]
            if it["kind"] == "sep":
                sx = r.center().x()
                p.setPen(QPen(QColor(14, 16, 20, 160), 1.4))
                p.drawLine(QPointF(sx, r.top() - 2.0), QPointF(sx, r.bottom() + 2.0))
                continue

            pm: QPixmap = it["pixmap"]
            if not pm.isNull():
                p.drawPixmap(r.toRect(), pm)

            if it.get("running"):
                dot_x = r.center().x()
                dot_y = dock_rect.bottom() - 5.5
                p.setBrush(QColor(16, 18, 22, 220))
                p.setPen(QPen(QColor(255, 255, 255, 45), 0.6))
                p.drawEllipse(QPointF(dot_x, dot_y), 2.0, 2.0)

            badge_cnt = int(it.get("badge") or 0)
            if badge_cnt > 0:
                b_txt = str(badge_cnt) if badge_cnt < 100 else "99+"
                b_w = max(18.0, 10.0 + len(b_txt) * 6.5)
                b_h = 18.0
                bx = r.right() - b_w * 0.72
                by = r.top() - b_h * 0.18
                brect = QRectF(bx, by, b_w, b_h)
                p.setPen(QPen(QColor(255, 255, 255, 190), 1.0))
                p.setBrush(QColor("#ff3b30"))
                p.drawRoundedRect(brect, b_h / 2.0, b_h / 2.0)
                p.setPen(QColor("#ffffff"))
                p.setFont(QFont("Ubuntu", 9, QFont.Weight.Bold))
                p.drawText(brect, Qt.AlignmentFlag.AlignCenter, b_txt)

        # 4. Floating squircle tooltip (6-8pt corner radius) over hovered icon
        if 0 <= self.hovered_idx < len(self.items):
            it = self.items[self.hovered_idx]
            if it["kind"] == "app":
                r = rects[self.hovered_idx]
                label = it["name"]
                font = QFont("Ubuntu", 10, QFont.Weight.DemiBold)
                p.setFont(font)
                fm = QFontMetrics(font)
                tw = fm.horizontalAdvance(label) + 22
                th = 26
                tx = max(6.0, min(self.width() - tw - 6.0, r.center().x() - tw / 2.0))
                ty = max(4.0, r.top() - th - 10.0)
                tip_rect = QRectF(tx, ty, tw, th)

                p.setBrush(QColor(34, 37, 46, 220))
                p.setPen(QPen(QColor(255, 255, 255, 75), 1.0))
                p.drawRoundedRect(tip_rect, 8.0, 8.0)
                p.setPen(QColor("#f5f7fa"))
                p.drawText(tip_rect, Qt.AlignmentFlag.AlignCenter, label)

        p.end()


def main() -> int:
    ap = argparse.ArgumentParser(description="macOS 27 Liquid Glass Dock prototype for Ubuntu")
    ap.add_argument("--png", help="Render headless PNG preview with simulated hover magnification")
    args = ap.parse_args()

    if args.png and "QT_QPA_PLATFORM" not in os.environ:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"

    app = QApplication.instance() or QApplication(sys.argv)
    items = get_ubuntu_dock_items()
    dock = LiquidGlassDock(items)

    if args.png:
        # Simulate cursor hover near middle icon for PNG preview
        mid = len(items) // 2
        _, rects = dock._compute_layout([1.0] * len(items))
        dock.hover_x = rects[mid].center().x()
        dock._update_targets()
        dock.scales = list(dock.target_scales)
        dock.show()
        app.processEvents()
        ok = dock.grab().save(args.png)
        print({"saved": ok, "out_png": args.png, "apps": len(items)})
        return 0 if ok else 1

    dock.position_bottom_center()
    dock.show()
    dock.raise_()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
