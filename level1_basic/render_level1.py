#!/usr/bin/env python3
"""Render Level 1 (Objective-C NSFrame) and Level 2 (Swift NSLayoutConstraint) windows via re-kit wireframe engine."""

import os
import sys

sys.path.insert(0, "/home/fbetancourt/Gemini/app-re-toolkit")
from re_kit.nib_renderer import render_ui_trees

OUT_DIR = "/home/fbetancourt/Gemini/macos-wireframe-lab/out"
os.makedirs(OUT_DIR, exist_ok=True)

objc_tree = {
    "path": "/home/fbetancourt/Gemini/macos-wireframe-lab/level1_basic/01_objc_basic_window.m",
    "object_count": 6,
    "roots": [
        {
            "id": "objc_win",
            "class": "NSWindow",
            "rect": (0.0, 0.0, 480.0, 320.0),
            "text": "Level 1 — ObjC Basic Window",
            "align": 0,
            "font_size": 13.0,
            "is_bold": False,
            "stack_orient": 1,
            "constraints": [],
            "children": [
                {"id": "icon", "class": "NSImageView", "rect": (200.0, 188.0, 80.0, 80.0), "text": "NSApplicationIcon", "align": 0, "font_size": 13.0, "is_bold": False, "stack_orient": 1, "constraints": [], "children": []},
                {"id": "title", "class": "NSTextField", "rect": (40.0, 140.0, 400.0, 26.0), "text": "Hello from AppKit (Objective-C)", "align": 2, "font_size": 16.0, "is_bold": True, "stack_orient": 1, "constraints": [], "children": []},
                {"id": "sub", "class": "NSTextField", "rect": (40.0, 112.0, 400.0, 20.0), "text": "Cocoa origin is bottom-left (x=0, y=0).", "align": 2, "font_size": 12.0, "is_bold": False, "stack_orient": 1, "constraints": [], "children": []},
                {"id": "cancel", "class": "NSButton", "rect": (130.0, 24.0, 100.0, 32.0), "text": "Cancel", "align": 2, "font_size": 13.0, "is_bold": False, "stack_orient": 1, "constraints": [], "children": []},
                {"id": "ok", "class": "NSButton", "rect": (250.0, 24.0, 100.0, 32.0), "text": "Continue", "align": 2, "font_size": 13.0, "is_bold": True, "stack_orient": 1, "constraints": [], "children": []},
            ],
        }
    ],
}

# Pure NSLayoutConstraint tree (no NSFrame rects on children — solved at render time!)
swift_tree = {
    "path": "/home/fbetancourt/Gemini/macos-wireframe-lab/level1_basic/02_swift_autolayout_window.swift",
    "object_count": 5,
    "roots": [
        {
            "id": "swift_win",
            "class": "NSWindow",
            "rect": (0.0, 0.0, 520.0, 340.0),
            "text": "Level 2 — Swift Auto Layout (Constraints Only)",
            "align": 0,
            "font_size": 13.0,
            "is_bold": False,
            "stack_orient": 1,
            "constraints": [
                # iconView: width=88, height=88, top=36, centerX=parent.centerX
                {"first_id": "sw_icon", "first_attr": 7, "second_id": None, "second_attr": 0, "mult": 1.0, "const": 88.0},
                {"first_id": "sw_icon", "first_attr": 8, "second_id": None, "second_attr": 0, "mult": 1.0, "const": 88.0},
                {"first_id": "sw_icon", "first_attr": 3, "second_id": "swift_win", "second_attr": 3, "mult": 1.0, "const": 36.0},
                {"first_id": "sw_icon", "first_attr": 9, "second_id": "swift_win", "second_attr": 9, "mult": 1.0, "const": 0.0},
                # titleLabel: leading=32, trailing=-32, top=sw_icon.bottom+18, height=26
                {"first_id": "sw_title", "first_attr": 5, "second_id": "swift_win", "second_attr": 5, "mult": 1.0, "const": 32.0},
                {"first_id": "sw_title", "first_attr": 6, "second_id": "swift_win", "second_attr": 6, "mult": 1.0, "const": -32.0},
                {"first_id": "sw_title", "first_attr": 3, "second_id": "sw_icon", "second_attr": 4, "mult": 1.0, "const": 18.0},
                {"first_id": "sw_title", "first_attr": 8, "second_id": None, "second_attr": 0, "mult": 1.0, "const": 26.0},
                # secondaryButton: leading=140, bottom=-24, w=110, h=32
                {"first_id": "sw_btn2", "first_attr": 7, "second_id": None, "second_attr": 0, "mult": 1.0, "const": 110.0},
                {"first_id": "sw_btn2", "first_attr": 8, "second_id": None, "second_attr": 0, "mult": 1.0, "const": 32.0},
                {"first_id": "sw_btn2", "first_attr": 5, "second_id": "swift_win", "second_attr": 5, "mult": 1.0, "const": 140.0},
                {"first_id": "sw_btn2", "first_attr": 4, "second_id": "swift_win", "second_attr": 4, "mult": 1.0, "const": -24.0},
                # actionButton: trailing=-140, bottom=-24, w=110, h=32
                {"first_id": "sw_btn1", "first_attr": 7, "second_id": None, "second_attr": 0, "mult": 1.0, "const": 110.0},
                {"first_id": "sw_btn1", "first_attr": 8, "second_id": None, "second_attr": 0, "mult": 1.0, "const": 32.0},
                {"first_id": "sw_btn1", "first_attr": 6, "second_id": "swift_win", "second_attr": 6, "mult": 1.0, "const": -140.0},
                {"first_id": "sw_btn1", "first_attr": 4, "second_id": "swift_win", "second_attr": 4, "mult": 1.0, "const": -24.0},
            ],
            "children": [
                {"id": "sw_icon", "class": "NSImageView", "rect": None, "text": "AppIcon", "align": 0, "font_size": 13.0, "is_bold": False, "stack_orient": 1, "constraints": [], "children": []},
                {"id": "sw_title", "class": "NSTextField", "rect": None, "text": "Swift AppKit + NSLayoutConstraint", "align": 2, "font_size": 17.0, "is_bold": True, "stack_orient": 1, "constraints": [], "children": []},
                {"id": "sw_btn2", "class": "NSButton", "rect": None, "text": "Wireframe", "align": 2, "font_size": 13.0, "is_bold": False, "stack_orient": 1, "constraints": [], "children": []},
                {"id": "sw_btn1", "class": "NSButton", "rect": None, "text": "Inspect Binary", "align": 2, "font_size": 13.0, "is_bold": True, "stack_orient": 1, "constraints": [], "children": []},
            ],
        }
    ],
}

print(render_ui_trees([objc_tree, swift_tree], title_label="Lab Level 1 & 2", out_png=os.path.join(OUT_DIR, "level1_objc_swift_wireframe.png"), wireframe=True))
