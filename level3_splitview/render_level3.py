#!/usr/bin/env python3
"""Render Level 3 (macOS 27 Golden Gate NSSplitView + NSGlassEffectView) in Wireframe and Liquid Glass modes."""

import os
import sys

sys.path.insert(0, "/home/fbetancourt/Gemini/app-re-toolkit")
from re_kit.nib_renderer import render_ui_trees

OUT_DIR = "/home/fbetancourt/Gemini/macos-wireframe-lab/out"
os.makedirs(OUT_DIR, exist_ok=True)

split_tree = {
    "path": "/home/fbetancourt/Gemini/macos-wireframe-lab/level3_splitview/03_swift_golden_gate_splitview.swift",
    "object_count": 14,
    "roots": [
        {
            "id": "gg_win",
            "class": "NSWindow",
            "rect": (0.0, 0.0, 780.0, 500.0),
            "text": "Level 3 — macOS 27 Golden Gate SplitView",
            "align": 0,
            "font_size": 13.0,
            "is_bold": False,
            "stack_orient": 1,
            "split_vertical": True,
            "constraints": [],
            "children": [
                {
                    "id": "main_split",
                    "class": "NSSplitView",
                    "rect": (8.0, 8.0, 764.0, 484.0),
                    "text": "",
                    "align": 0,
                    "font_size": 13.0,
                    "is_bold": False,
                    "stack_orient": 0,  # horizontal split (left | right)
                    "split_ratios": [0.28, 0.72],
                    "constraints": [],
                    "children": [
                        {
                            "id": "sidebar_glass",
                            "class": "NSGlassEffectView",
                            "rect": None,
                            "text": "Liquid Glass Sidebar",
                            "align": 0,
                            "font_size": 12.0,
                            "is_bold": False,
                            "stack_orient": 1,
                            "constraints": [
                                {"first_id": "sb_hdr", "first_attr": 5, "second_id": "sidebar_glass", "second_attr": 5, "mult": 1.0, "const": 14.0},
                                {"first_id": "sb_hdr", "first_attr": 6, "second_id": "sidebar_glass", "second_attr": 6, "mult": 1.0, "const": -14.0},
                                {"first_id": "sb_hdr", "first_attr": 3, "second_id": "sidebar_glass", "second_attr": 3, "mult": 1.0, "const": 14.0},
                                {"first_id": "sb_hdr", "first_attr": 8, "second_id": None, "second_attr": 0, "mult": 1.0, "const": 20.0},
                                {"first_id": "sb_list", "first_attr": 5, "second_id": "sidebar_glass", "second_attr": 5, "mult": 1.0, "const": 10.0},
                                {"first_id": "sb_list", "first_attr": 6, "second_id": "sidebar_glass", "second_attr": 6, "mult": 1.0, "const": -10.0},
                                {"first_id": "sb_list", "first_attr": 3, "second_id": "sb_hdr", "second_attr": 4, "mult": 1.0, "const": 8.0},
                                {"first_id": "sb_list", "first_attr": 4, "second_id": "sb_btn", "second_attr": 3, "mult": 1.0, "const": -10.0},
                                {"first_id": "sb_btn", "first_attr": 5, "second_id": "sidebar_glass", "second_attr": 5, "mult": 1.0, "const": 14.0},
                                {"first_id": "sb_btn", "first_attr": 6, "second_id": "sidebar_glass", "second_attr": 6, "mult": 1.0, "const": -14.0},
                                {"first_id": "sb_btn", "first_attr": 4, "second_id": "sidebar_glass", "second_attr": 4, "mult": 1.0, "const": -14.0},
                                {"first_id": "sb_btn", "first_attr": 8, "second_id": None, "second_attr": 0, "mult": 1.0, "const": 30.0},
                            ],
                            "children": [
                                {"id": "sb_hdr", "class": "NSTextField", "rect": None, "text": "WORKSPACE", "align": 0, "font_size": 11.0, "is_bold": True, "stack_orient": 1, "constraints": [], "children": []},
                                {"id": "sb_list", "class": "NSOutlineView", "rect": None, "text": "Sources / Views", "align": 0, "font_size": 12.0, "is_bold": False, "stack_orient": 1, "constraints": [], "children": []},
                                {"id": "sb_btn", "class": "NSButton", "rect": None, "text": "New Comparison", "align": 2, "font_size": 12.0, "is_bold": True, "stack_orient": 1, "constraints": [], "children": []},
                            ],
                        },
                        {
                            "id": "right_split",
                            "class": "NSSplitView",
                            "rect": None,
                            "text": "",
                            "align": 0,
                            "font_size": 13.0,
                            "is_bold": False,
                            "stack_orient": 1,  # vertical split (top | bottom)
                            "split_ratios": [0.58, 0.42],
                            "constraints": [],
                            "children": [
                                {
                                    "id": "top_pane",
                                    "class": "NSView",
                                    "rect": None,
                                    "text": "",
                                    "align": 0,
                                    "font_size": 13.0,
                                    "is_bold": False,
                                    "stack_orient": 1,
                                    "constraints": [
                                        {"first_id": "top_seg", "first_attr": 9, "second_id": "top_pane", "second_attr": 9, "mult": 1.0, "const": 0.0},
                                        {"first_id": "top_seg", "first_attr": 3, "second_id": "top_pane", "second_attr": 3, "mult": 1.0, "const": 14.0},
                                        {"first_id": "top_seg", "first_attr": 7, "second_id": None, "second_attr": 0, "mult": 1.0, "const": 260.0},
                                        {"first_id": "top_seg", "first_attr": 8, "second_id": None, "second_attr": 0, "mult": 1.0, "const": 28.0},
                                        {"first_id": "top_img", "first_attr": 9, "second_id": "top_pane", "second_attr": 9, "mult": 1.0, "const": 0.0},
                                        {"first_id": "top_img", "first_attr": 3, "second_id": "top_seg", "second_attr": 4, "mult": 1.0, "const": 18.0},
                                        {"first_id": "top_img", "first_attr": 7, "second_id": None, "second_attr": 0, "mult": 1.0, "const": 84.0},
                                        {"first_id": "top_img", "first_attr": 8, "second_id": None, "second_attr": 0, "mult": 1.0, "const": 84.0},
                                        {"first_id": "top_lbl", "first_attr": 5, "second_id": "top_pane", "second_attr": 5, "mult": 1.0, "const": 24.0},
                                        {"first_id": "top_lbl", "first_attr": 6, "second_id": "top_pane", "second_attr": 6, "mult": 1.0, "const": -24.0},
                                        {"first_id": "top_lbl", "first_attr": 3, "second_id": "top_img", "second_attr": 4, "mult": 1.0, "const": 14.0},
                                        {"first_id": "top_lbl", "first_attr": 8, "second_id": None, "second_attr": 0, "mult": 1.0, "const": 24.0},
                                    ],
                                    "children": [
                                        {"id": "top_seg", "class": "NSSegmentedControl", "rect": None, "text": "Wireframe | Preview | Disasm", "align": 2, "font_size": 12.0, "is_bold": True, "stack_orient": 0, "constraints": [], "children": []},
                                        {"id": "top_img", "class": "NSImageView", "rect": None, "text": "NSApplicationIcon", "align": 2, "font_size": 13.0, "is_bold": False, "stack_orient": 1, "constraints": [], "children": []},
                                        {"id": "top_lbl", "class": "NSTextField", "rect": None, "text": "Concentric Liquid Glass & NSSplitView Layout", "align": 2, "font_size": 15.0, "is_bold": True, "stack_orient": 1, "constraints": [], "children": []},
                                    ],
                                },
                                {
                                    "id": "bot_pane",
                                    "class": "NSView",
                                    "rect": None,
                                    "text": "",
                                    "align": 0,
                                    "font_size": 13.0,
                                    "is_bold": False,
                                    "stack_orient": 1,
                                    "constraints": [
                                        {"first_id": "bot_lbl", "first_attr": 5, "second_id": "bot_pane", "second_attr": 5, "mult": 1.0, "const": 14.0},
                                        {"first_id": "bot_lbl", "first_attr": 6, "second_id": "bot_pane", "second_attr": 6, "mult": 1.0, "const": -14.0},
                                        {"first_id": "bot_lbl", "first_attr": 3, "second_id": "bot_pane", "second_attr": 3, "mult": 1.0, "const": 10.0},
                                        {"first_id": "bot_lbl", "first_attr": 8, "second_id": None, "second_attr": 0, "mult": 1.0, "const": 20.0},
                                        {"first_id": "bot_tbl", "first_attr": 5, "second_id": "bot_pane", "second_attr": 5, "mult": 1.0, "const": 12.0},
                                        {"first_id": "bot_tbl", "first_attr": 6, "second_id": "bot_pane", "second_attr": 6, "mult": 1.0, "const": -12.0},
                                        {"first_id": "bot_tbl", "first_attr": 3, "second_id": "bot_lbl", "second_attr": 4, "mult": 1.0, "const": 6.0},
                                        {"first_id": "bot_tbl", "first_attr": 4, "second_id": "bot_pane", "second_attr": 4, "mult": 1.0, "const": -10.0},
                                    ],
                                    "children": [
                                        {"id": "bot_lbl", "class": "NSTextField", "rect": None, "text": "Inspector / Constraints Console", "align": 0, "font_size": 12.0, "is_bold": True, "stack_orient": 1, "constraints": [], "children": []},
                                        {"id": "bot_tbl", "class": "NSTableView", "rect": None, "text": "Constraints", "align": 2, "font_size": 12.0, "is_bold": False, "stack_orient": 1, "constraints": [], "children": []},
                                    ],
                                },
                            ],
                        },
                    ],
                }
            ],
        }
    ],
}

print(render_ui_trees([split_tree], title_label="Golden Gate SplitView (Wireframe)", out_png=os.path.join(OUT_DIR, "level3_goldengate_wireframe.png"), wireframe=True))
print(render_ui_trees([split_tree], title_label="Golden Gate SplitView (Liquid Glass)", out_png=os.path.join(OUT_DIR, "level3_goldengate_styled.png"), wireframe=False))
