#!/usr/bin/env python3
"""
Live Previewer with Hot-Reload for Swift, Objective-C, and SwiftUI macOS windows on Linux.
Supports both headless PNG export (--png) and live interactive window with auto-reload on file save.
"""

import argparse
import os
import sys

sys.path.insert(0, "/home/fbetancourt/Gemini/app-re-toolkit")
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))

from re_kit.nib_renderer import render_ui_trees
from swift_objc_parser import parse_source_to_ui_tree


def run_interactive(targets: list[str], wireframe: bool = True) -> int:
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

    app = QApplication.instance() or QApplication(sys.argv)
    state = {"wireframe": wireframe, "mtimes": {}}

    host = QWidget()
    host.setWindowTitle(f"macOS Live Previewer — {', '.join(os.path.basename(t) for t in targets)}")
    host.resize(900, 740)
    vlay = QVBoxLayout(host)

    bar = QHBoxLayout()
    status_lbl = QLabel("Ready (auto-reload active)")
    toggle_btn = QPushButton("Switch to Liquid Glass" if wireframe else "Switch to Wireframe")
    reload_btn = QPushButton("Reload Now")
    bar.addWidget(status_lbl, 1)
    bar.addWidget(toggle_btn)
    bar.addWidget(reload_btn)
    vlay.addLayout(bar)

    preview_holder = QVBoxLayout()
    vlay.addLayout(preview_holder, 1)

    def _rebuild():
        while preview_holder.count():
            item = preview_holder.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        trees = [parse_source_to_ui_tree(t) for t in targets]
        # Render embedded widget via render_ui_trees in-memory? Use offscreen PNG or direct widget
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
            tmp_png = tf.name
        try:
            render_ui_trees(trees, title_label="Live", out_png=tmp_png, wireframe=state["wireframe"])
            from PySide6.QtGui import QPixmap
            from PySide6.QtCore import Qt
            img_lbl = QLabel()
            img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            img_lbl.setPixmap(QPixmap(tmp_png).scaled(860, 660, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            preview_holder.addWidget(img_lbl)
        finally:
            if os.path.exists(tmp_png):
                os.unlink(tmp_png)
        mode_name = "Golden Gate Wireframe" if state["wireframe"] else "Liquid Glass"
        status_lbl.setText(f"Mode: {mode_name} | Watching {len(targets)} file(s)")

    def _toggle():
        state["wireframe"] = not state["wireframe"]
        toggle_btn.setText("Switch to Liquid Glass" if state["wireframe"] else "Switch to Wireframe")
        _rebuild()

    def _check_mtimes():
        changed = False
        for t in targets:
            try:
                mt = os.stat(t).st_mtime
            except OSError:
                mt = 0.0
            if state["mtimes"].get(t) != mt:
                state["mtimes"][t] = mt
                changed = True
        if changed:
            _rebuild()

    toggle_btn.clicked.connect(_toggle)
    reload_btn.clicked.connect(_rebuild)
    _check_mtimes()

    timer = QTimer(host)
    timer.timeout.connect(_check_mtimes)
    timer.start(500)

    host.show()
    return app.exec()


def main() -> int:
    ap = argparse.ArgumentParser(description="Live Previewer for Swift/ObjC/SwiftUI macOS UI files")
    ap.add_argument("files", nargs="+", help="One or more .swift or .m source files")
    ap.add_argument("--png", help="Render headless PNG instead of interactive window")
    ap.add_argument("--styled", action="store_true", help="Use Liquid Glass dark style instead of Golden Gate Wireframe")
    args = ap.parse_args()

    wireframe = not args.styled
    if args.png:
        trees = [parse_source_to_ui_tree(f) for f in args.files]
        res = render_ui_trees(trees, title_label="Source Preview", out_png=args.png, wireframe=wireframe)
        print(res)
        return 0 if res.get("saved") else 1

    return run_interactive(args.files, wireframe=wireframe)


if __name__ == "__main__":
    raise SystemExit(main())
