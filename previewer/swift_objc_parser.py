#!/usr/bin/env python3
"""
Lightweight static parser converting Objective-C (AppKit), Swift (AppKit + NSLayoutConstraint),
and SwiftUI (NavigationSplitView/VStack/HStack/Text/Button/Image/List) source files into
re_kit.nib_renderer UI trees.
"""

import os
import re
from typing import Any, Dict, List, Optional, Tuple


_ATTR_MAP = {
    "leftAnchor": 1,
    "rightAnchor": 2,
    "topAnchor": 3,
    "bottomAnchor": 4,
    "leadingAnchor": 5,
    "trailingAnchor": 6,
    "widthAnchor": 7,
    "heightAnchor": 8,
    "centerXAnchor": 9,
    "centerYAnchor": 10,
}


def _make_node(
    nid: str,
    cls: str,
    rect: Optional[Tuple[float, float, float, float]] = None,
    text: str = "",
    align: int = 0,
    font_size: float = 13.0,
    is_bold: bool = False,
    stack_orient: int = 1,
    constraints: Optional[List[Dict[str, Any]]] = None,
    children: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    return {
        "id": nid,
        "class": cls,
        "rect": rect,
        "text": text,
        "align": align,
        "font_size": font_size,
        "is_bold": is_bold,
        "stack_orient": stack_orient,
        "constraints": constraints or [],
        "children": children or [],
    }


def _parse_swiftui(src: str, path: str) -> Dict[str, Any]:
    """Parse SwiftUI view body (NavigationSplitView / VStack / HStack / controls) into UI tree."""
    win_title = os.path.splitext(os.path.basename(path))[0]
    m_title = re.search(r'\.navigationTitle\(\s*"([^"]+)"\s*\)', src)
    if m_title:
        win_title = m_title.group(1)

    m_frame = re.search(r'\.frame\(\s*minWidth\s*:\s*(\d+)[^)]*minHeight\s*:\s*(\d+)', src)
    if not m_frame:
        m_frame = re.search(r'\.frame\(\s*(?:idealWidth|maxWidth)\s*:\s*(\d+)[^)]*(?:idealHeight|maxHeight)\s*:\s*(\d+)', src)
    win_w = float(m_frame.group(1)) if m_frame else 780.0
    win_h = float(m_frame.group(2)) if m_frame else 500.0

    m_scheme = re.search(r'\.preferredColorScheme\(\s*\.(dark|light)\s*\)', src)
    appearance = m_scheme.group(1) if m_scheme else "auto"

    # Extract optional menu bar items (CommandMenu("Title") { ... } with balanced brace scan)
    menus: List[Dict[str, Any]] = []
    for cm in re.finditer(r'CommandMenu\(\s*"([^"]+)"\s*\)\s*\{', src):
        pos = cm.end()
        depth = 1
        in_str = False
        esc = False
        while pos < len(src) and depth > 0:
            ch = src[pos]
            if esc:
                esc = False
            elif ch == "\\" and in_str:
                esc = True
            elif ch == '"':
                in_str = not in_str
            elif not in_str:
                if src.startswith("//", pos):
                    nl = src.find("\n", pos)
                    pos = len(src) if nl == -1 else nl + 1
                    continue
                if src.startswith("/*", pos):
                    end_c = src.find("*/", pos + 2)
                    pos = len(src) if end_c == -1 else end_c + 2
                    continue
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
            pos += 1
        body_block = src[cm.end():max(cm.end(), pos - 1)]
        m_items = []
        for bm in re.finditer(r'Button\(\s*"([^"]+)"\s*\)\s*\{', body_block):
            b_pos = bm.end()
            b_depth = 1
            while b_pos < len(body_block) and b_depth > 0:
                if body_block[b_pos] == "{":
                    b_depth += 1
                elif body_block[b_pos] == "}":
                    b_depth -= 1
                b_pos += 1
            tail = body_block[b_pos:b_pos + 60].lstrip()
            m_ks = re.match(r'\.keyboardShortcut\(\s*"([^"]+)"', tail)
            if m_ks:
                m_items.append({"title": bm.group(1), "shortcut": f"Ctrl+{m_ks.group(1).upper()}"})
            else:
                m_items.append({"title": bm.group(1), "shortcut": ""})
        menus.append({"title": cm.group(1), "items": m_items or [{"title": "Action", "shortcut": ""}]})
    if not menus and ("CommandGroup" in src or ".commands" in src):
        menus = [{"title": "File", "items": ["New", "Open...", "Close"]}, {"title": "View", "items": ["Reload", "Zoom"]}]

    # Extract body { ... }
    body_idx = src.find("var body:")
    body_src = src[body_idx:] if body_idx != -1 else src
    b_start = body_src.find("{")
    lines = body_src[b_start + 1 :].splitlines() if b_start != -1 else body_src.splitlines()

    _COLOR_MAP = {
        "blue": "#007aff", "red": "#ff3b30", "green": "#34c759", "orange": "#ff9500",
        "purple": "#af52de", "yellow": "#ffcc00", "pink": "#ff2d55", "cyan": "#32ade6",
        "mint": "#00c7be", "teal": "#30b0c7", "indigo": "#5856d6", "brown": "#a2845e",
        "gray": "#8e8e93", "white": "#ffffff", "black": "#000000", "clear": "#00000000",
    }

    def _resolve_color_expr(expr: str) -> str:
        ex = expr.strip()
        op = 1.0
        m_op = re.search(r'\.opacity\(\s*([0-9.]+)\s*\)', ex)
        if m_op:
            op = max(0.0, min(1.0, float(m_op.group(1))))
            ex = ex[:m_op.start()].strip()
        name = ex.replace("Color.", "").lstrip(".").strip()
        base = _COLOR_MAP.get(name, "#007aff")
        if op < 0.999 and len(base) == 7:
            a = int(round(op * 255.0))
            return f"#{a:02x}{base[1:]}"
        return base

    color_state_vars = {}
    for m in re.finditer(r'@State\s+(?:private\s+)?var\s+(\w+)\s*(?::\s*Color\s*)?=\s*((?:Color)?\.\w+(?:\.opacity\([0-9.]+\))?)', src):
        color_state_vars[m.group(1)] = _resolve_color_expr(m.group(2))

    root_win = _make_node("swui_win", "NSWindow", (0.0, 0.0, win_w, win_h), win_title)
    state_vars = {
        m.group(1): (m.group(2) == "true")
        for m in re.finditer(r'@State\s+(?:private\s+)?var\s+(\w+)\s*(?::\s*\w+\s*)?=\s*(true|false)', src)
    }
    for m in re.finditer(r'@State\s+(?:private\s+)?var\s+(\w+)\s*(?::\s*Int\s*)?=\s*(-?\d+)\b', src):
        state_vars[m.group(1)] = int(m.group(2))
    for m in re.finditer(r'@State\s+(?:private\s+)?var\s+(\w+)\s*(?::\s*String\s*)?=\s*"([^"]*)"', src):
        state_vars[m.group(1)] = m.group(2)
    for m in re.finditer(r'@Observable\b[\s\S]*?(?:class|final\s+class)\s+(\w+)\s*\{([\s\S]*?)\}', src):
        body_obs = m.group(2)
        for vm in re.finditer(r'var\s+(\w+)\s*(?::\s*\w+\s*)?=\s*(true|false|-?\d+|"[^"]*")', body_obs):
            raw_v = vm.group(2)
            if raw_v in ("true", "false"):
                state_vars[vm.group(1)] = (raw_v == "true")
            elif raw_v.startswith('"'):
                state_vars[vm.group(1)] = raw_v.strip('"')
            else:
                state_vars[vm.group(1)] = int(raw_v)
    state_vars.update(color_state_vars)
    if state_vars:
        root_win["state_vars"] = state_vars
    root_win["appearance"] = appearance
    if menus:
        root_win["menus"] = menus
    code_clean = re.sub(r'//.*$', '', src, flags=re.MULTILINE)
    code_clean = re.sub(r'/\*.*?\*/', '', code_clean, flags=re.DOTALL)
    tb_m = re.search(r'\.toolbar\s*\{', code_clean)
    if tb_m:
        pos = tb_m.end()
        depth = 1
        in_str = False
        esc = False
        while pos < len(code_clean) and depth > 0:
            ch = code_clean[pos]
            if esc:
                esc = False
            elif ch == "\\" and in_str:
                esc = True
            elif ch == '"':
                in_str = not in_str
            elif not in_str:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
            pos += 1
        tb_block = code_clean[tb_m.end():max(tb_m.end(), pos - 1)]
        tb_btns = re.findall(r'Button\(\s*"([^"]+)"', tb_block)
        if tb_btns:
            root_win["toolbar_items"] = tb_btns
    m_root_al = re.search(r'\.alert\(\s*"([^"]+)"', src)
    if m_root_al and "alert" not in root_win:
        root_win["alert"] = {"title": m_root_al.group(1), "message": "", "buttons": ["OK"]}
    if "Sparkle" in src or "SPUStandardUpdaterController" in src:
        root_win["has_sparkle"] = True
    m_af = re.search(r'(?:AF\.request|URLSession\.shared\.dataTask)\(\s*(?:with\s*:\s*URL\(string:\s*)?"(https?://[^"]+)"', src)
    if m_af:
        root_win["http_url"] = m_af.group(1)
    if re.search(r'^\s*import\s+(?:GRDB|SQLite|SQLite3)\b', src, re.MULTILINE):
        root_win["has_sqlite"] = True
    m_mbe = re.search(r'MenuBarExtra\(\s*"([^"]*)"', code_clean)
    if m_mbe:
        b_start = code_clean.find("{", m_mbe.end())
        mbe_block = ""
        if b_start >= 0:
            p_m = b_start + 1
            d_m = 1
            in_s = False
            es = False
            while p_m < len(code_clean) and d_m > 0:
                c_m = code_clean[p_m]
                if es:
                    es = False
                elif c_m == "\\" and in_s:
                    es = True
                elif c_m == '"':
                    in_s = not in_s
                elif not in_s:
                    if c_m == "{":
                        d_m += 1
                    elif c_m == "}":
                        d_m -= 1
                p_m += 1
            mbe_block = code_clean[b_start + 1:max(b_start + 1, p_m - 1)]
        mbe_items = re.findall(r'Button\(\s*"([^"]+)"', mbe_block)[:6]
        root_win["status_item"] = {"title": m_mbe.group(1) or "Status", "items": mbe_items or ["Show Window", "Preferences...", "Quit"]}
    stack: List[Tuple[int, Dict[str, Any]]] = [(0, root_win)]
    uid = 0

    def _next_id(prefix: str) -> str:
        nonlocal uid
        uid += 1
        return f"{prefix}_{uid}"

    def _current_parent() -> Dict[str, Any]:
        return stack[-1][1]

    brace_depth = 0

    def _count_braces_safe(text_line: str) -> Tuple[int, int]:
        """Count { and } outside quoted strings and comments."""
        cleaned = re.sub(r'"(?:\\.|[^"\\])*"', '""', text_line)
        cleaned = re.sub(r'/\*.*?\*/', '', cleaned)
        cleaned = re.sub(r'//.*$', '', cleaned)
        return cleaned.count("{"), cleaned.count("}")

    skip_depth = 0
    for line_idx, raw_line in enumerate(lines):
        line = raw_line.strip()
        if not line or line.startswith("//"):
            continue

        opens, closes = _count_braces_safe(line)
        if skip_depth > 0:
            skip_depth = max(0, skip_depth + opens - closes)
            continue

        if line.startswith(".commands") or line.startswith("CommandMenu") or line.startswith(".toolbar") or line.startswith("MenuBarExtra("):
            if opens > closes:
                skip_depth = opens - closes
            continue

        if brace_depth == 0 and closes > opens:
            break

        if line.startswith("NavigationSplitView"):
            node = _make_node(_next_id("split"), "NSSplitView", (8.0, 8.0, win_w - 16.0, win_h - 16.0), stack_orient=0)
            node["split_ratios"] = [0.27, 0.73]
            _current_parent()["children"].append(node)
            if opens > closes:
                brace_depth += opens - closes
                stack.append((brace_depth, node))
            continue

        if re.match(r"^(VStack|HStack|ZStack)\b", line):
            orient = 0 if line.startswith("HStack") else 1
            cls = "NSZStackView" if line.startswith("ZStack") else "NSStackView"
            node = _make_node(_next_id("stk"), cls, stack_orient=orient)
            if cls == "NSZStackView":
                m_za = re.search(r'alignment\s*:\s*\.(\w+)', line)
                if m_za:
                    node["z_align"] = m_za.group(1)
            _current_parent()["children"].append(node)
            if opens > closes:
                brace_depth += opens - closes
                stack.append((brace_depth, node))
            continue

        m_elseif = re.match(r'^(?:\}\s*)?else\s+if\s+(!?)(\w+)\s*\{', line)
        if m_elseif and m_elseif.group(2) in state_vars:
            if line.startswith("}") and len(stack) > 1:
                brace_depth = max(0, brace_depth - 1)
                while len(stack) > 1 and brace_depth < stack[-1][0]:
                    stack.pop()
            neg, var_name = m_elseif.group(1) == "!", m_elseif.group(2)
            node = _make_node(_next_id("cond"), "NSStackView", stack_orient=1)
            node["visible_if_not" if neg else "visible_if"] = var_name
            _current_parent()["children"].append(node)
            brace_depth += 1
            stack.append((brace_depth, node))
            continue

        if re.match(r'^(?:\}\s*)?else\s*\{', line):
            if line.startswith("}") and len(stack) > 1:
                brace_depth = max(0, brace_depth - 1)
                while len(stack) > 1 and brace_depth < stack[-1][0]:
                    stack.pop()
            siblings = _current_parent()["children"]
            prev_cond = siblings[-1] if siblings else None
            if prev_cond and ("visible_if" in prev_cond or "visible_if_not" in prev_cond):
                node = _make_node(_next_id("cond"), "NSStackView", stack_orient=1)
                if "visible_if" in prev_cond:
                    node["visible_if_not"] = prev_cond["visible_if"]
                else:
                    node["visible_if"] = prev_cond["visible_if_not"]
                siblings.append(node)
                if opens > closes:
                    brace_depth += opens - closes
                    stack.append((brace_depth, node))
                elif "{" in line:
                    brace_depth += 1
                    stack.append((brace_depth, node))
                continue

        m_if = re.match(r'^if\s+(!?)(\w+)\s*\{', line)
        if m_if and m_if.group(2) in state_vars:
            neg, var_name = m_if.group(1) == "!", m_if.group(2)
            node = _make_node(_next_id("cond"), "NSStackView", stack_orient=1)
            node["visible_if_not" if neg else "visible_if"] = var_name
            _current_parent()["children"].append(node)
            if opens > closes:
                brace_depth += opens - closes
                stack.append((brace_depth, node))
            continue

        if line.startswith("List") or line.startswith("Sidebar"):
            node = _make_node(_next_id("glass"), "NSGlassEffectView", text="Sidebar")
            list_node = _make_node(_next_id("list"), "NSOutlineView", text="SwiftUI List")
            node["children"].append(list_node)
            _current_parent()["children"].append(node)
            if opens > closes:
                brace_depth += opens - closes
                stack.append((brace_depth, list_node))
            continue

        if line.startswith("Table("):
            tbl_node = _make_node(_next_id("tbl"), "NSTableView", text="SwiftUI Table")
            _current_parent()["children"].append(tbl_node)
            if opens > closes:
                brace_depth += opens - closes
                stack.append((brace_depth, tbl_node))
            continue

        m_tcol = re.match(r'^TableColumn\(\s*"([^"]+)"', line)
        if m_tcol and _current_parent().get("class") == "NSTableView":
            cols_list = _current_parent().setdefault("columns", [])
            if m_tcol.group(1) not in cols_list:
                cols_list.append(m_tcol.group(1))
            continue

        if line.startswith("TabView"):
            node = _make_node(_next_id("tab"), "NSTabView")
            _current_parent()["children"].append(node)
            if opens > closes:
                brace_depth += opens - closes
                stack.append((brace_depth, node))
            continue

        if line.startswith("ScrollView") or line.startswith("Form"):
            node = _make_node(_next_id("scroll"), "NSScrollView")
            _current_parent()["children"].append(node)
            if opens > closes:
                brace_depth += opens - closes
                stack.append((brace_depth, node))
            continue

        if line.startswith("GroupBox") or line.startswith("Section"):
            m_lbl = re.search(r'"([^"]+)"', line)
            node = _make_node(_next_id("grp"), "NSBox", text=m_lbl.group(1) if m_lbl else "")
            _current_parent()["children"].append(node)
            if opens > closes:
                brace_depth += opens - closes
                stack.append((brace_depth, node))
            continue

        m_picker = re.match(r'^Picker\(\s*"([^"]*)"', line)
        if m_picker:
            p_lbl = m_picker.group(1)
            seg_node = _make_node(_next_id("seg"), "NSSegmentedControl", rect=(0.0, 0.0, 240.0, 28.0), text=p_lbl, align=2)
            seg_node["_picker_label"] = p_lbl
            _current_parent()["children"].append(seg_node)
            if opens > closes:
                brace_depth += opens - closes
                stack.append((brace_depth, seg_node))
            continue

        # Leaf controls inside Picker collect option labels into the segmented control
        if _current_parent().get("class") == "NSSegmentedControl":
            m_opt = re.match(r'^Text\(\s*"([^"]+)"\s*\)', line)
            if m_opt:
                cur_seg = _current_parent()
                opts = cur_seg.setdefault("_picker_opts", [])
                opts.append(m_opt.group(1))
                if "|" not in (cur_seg.get("_picker_label") or ""):
                    cur_seg["text"] = " | ".join(opts)
            if opens != closes:
                if opens > closes:
                    brace_depth += opens - closes
                else:
                    brace_depth -= closes - opens
                    while len(stack) > 1 and brace_depth < stack[-1][0]:
                        stack.pop()
            continue

        if line.startswith("Divider("):
            _current_parent()["children"].append(_make_node(_next_id("div"), "NSDivider"))
            continue

        if line.startswith("Spacer("):
            _current_parent()["children"].append(_make_node(_next_id("spc"), "NSSpacer"))
            continue

        m_tf = re.match(r'^(SecureField|TextField)\(\s*"([^"]*)"', line)
        if m_tf:
            cls_tf = "NSSecureTextField" if m_tf.group(1) == "SecureField" else "NSEditableTextField"
            _current_parent()["children"].append(
                _make_node(_next_id("inp"), cls_tf, rect=(0.0, 0.0, 220.0, 28.0), text=m_tf.group(2))
            )
            continue

        if line.startswith("TextEditor("):
            _current_parent()["children"].append(
                _make_node(_next_id("ted"), "NSTextView", rect=(0.0, 0.0, 260.0, 90.0), text="")
            )
            continue

        m_tog = re.match(r'^Toggle\(\s*"([^"]*)"', line)
        if m_tog:
            is_on = "true" in line.lower()
            m_bind = re.search(r'isOn\s*:\s*\$(\w+)', line)
            node_tog = _make_node(_next_id("tog"), "NSSwitch", text=m_tog.group(1))
            if m_bind and m_bind.group(1) in state_vars:
                node_tog["state_key"] = m_bind.group(1)
                is_on = state_vars[m_bind.group(1)]
            node_tog["checked"] = is_on
            _current_parent()["children"].append(node_tog)
            continue

        if line.startswith("Slider("):
            m_rng = re.search(r'in\s*:\s*(-?\d+(?:\.\d+)?)\s*\.\.\.\s*(-?\d+(?:\.\d+)?)', line)
            m_val = re.search(r'value\s*:\s*(?:\.constant\(\s*)?(-?\d+(?:\.\d+)?)', line)
            node_sl = _make_node(_next_id("sld"), "NSSlider", rect=(0.0, 0.0, 200.0, 22.0))
            if m_rng:
                node_sl["min_val"] = float(m_rng.group(1))
                node_sl["max_val"] = float(m_rng.group(2))
            if m_val:
                node_sl["value"] = float(m_val.group(1))
            _current_parent()["children"].append(node_sl)
            continue

        m_stp = re.match(r'^Stepper\(\s*"([^"]*)"([^\n]*)', line)
        if m_stp:
            stp_node = _make_node(_next_id("stp"), "NSStepper", text=m_stp.group(1))
            m_val = re.search(r'value\s*:\s*(?:\.constant\(\s*)?(-?\d+(?:\.\d+)?)', line)
            if m_val:
                stp_node["value"] = float(m_val.group(1))
            m_step = re.search(r'step\s*:\s*(\d+(?:\.\d+)?)', line)
            if m_step:
                stp_node["step"] = float(m_step.group(1))
            m_rng = re.search(r'in\s*:\s*(-?\d+(?:\.\d+)?)\s*\.\.\.\s*(-?\d+(?:\.\d+)?)', line)
            if m_rng:
                stp_node["min_val"] = float(m_rng.group(1))
                stp_node["max_val"] = float(m_rng.group(2))
            _current_parent()["children"].append(stp_node)
            continue

        if line.startswith("ProgressView("):
            m_pv = re.search(r'value\s*:\s*(\d+(?:\.\d+)?)', line)
            m_tot = re.search(r'total\s*:\s*(\d+(?:\.\d+)?)', line)
            m_pt = re.search(r'"([^"]+)"', line)
            node_pv = _make_node(_next_id("prg"), "NSProgressIndicator", text=m_pt.group(1) if m_pt else "")
            if m_pv:
                pv_val = float(m_pv.group(1))
                if m_tot and float(m_tot.group(1)) > 0:
                    pv_val = pv_val / float(m_tot.group(1))
                node_pv["value"] = pv_val
            _current_parent()["children"].append(node_pv)
            continue

        m_lbl_img = re.match(r'^Label\(\s*"([^"]+)"\s*,\s*systemImage\s*:\s*"([^"]+)"', line)
        if m_lbl_img:
            if _current_parent().get("class") == "NSButton":
                _current_parent()["text"] = m_lbl_img.group(1)
            else:
                _current_parent()["children"].append(
                    _make_node(_next_id("lbl"), "NSTextField", text=m_lbl_img.group(1), align=0, font_size=13.0)
                )
            continue

        m_fe = re.match(r'^ForEach\(\s*(?:(\d+)\s*\.\.<\s*(\d+)|\[([^\]]+)\])', line)
        if m_fe:
            fe_box = _make_node(_next_id("fe_grp"), "NSStackView", stack_orient=1)
            if m_fe.group(1) and m_fe.group(2):
                lo, hi = int(m_fe.group(1)), min(int(m_fe.group(2)), int(m_fe.group(1)) + 8)
                for idx in range(lo, hi):
                    fe_box["children"].append(
                        _make_node(_next_id("fe"), "NSTextField", text=f"Item {idx}", align=0)
                    )
            elif m_fe.group(3):
                for item in re.findall(r'"([^"]+)"', m_fe.group(3)):
                    fe_box["children"].append(
                        _make_node(_next_id("fe"), "NSTextField", text=item, align=0)
                    )
            _current_parent()["children"].append(fe_box)
            if opens > closes:
                brace_depth += opens - closes
                stack.append((brace_depth, fe_box))
            continue

        m_dp = re.match(r'^DatePicker\(\s*"([^"]*)"', line)
        if m_dp:
            _current_parent()["children"].append(_make_node(_next_id("dp"), "NSDatePicker", text=m_dp.group(1)))
            continue

        m_cp = re.match(r'^ColorPicker\(\s*"([^"]*)"(.*)$', line)
        if m_cp:
            cp_node = _make_node(_next_id("cp"), "NSColorWell", text=m_cp.group(1))
            rest_cp = m_cp.group(2)
            m_sel = re.search(r'selection\s*:\s*\$(\w+)', rest_cp)
            if m_sel:
                cp_node["bind_var"] = m_sel.group(1)
                if m_sel.group(1) in color_state_vars:
                    cp_node["color_hex"] = color_state_vars[m_sel.group(1)]
            if "supportsOpacity: false" in rest_cp:
                cp_node["supports_opacity"] = False
            _current_parent()["children"].append(cp_node)
            continue

        m_cp_custom = re.match(r'^ColorPicker\(\s*selection\s*:\s*\$(\w+)(.*)$', line)
        if m_cp_custom:
            cp_node = _make_node(_next_id("cp"), "NSColorWell", text="Custom Color")
            cp_node["bind_var"] = m_cp_custom.group(1)
            if m_cp_custom.group(1) in color_state_vars:
                cp_node["color_hex"] = color_state_vars[m_cp_custom.group(1)]
            if "supportsOpacity: false" in m_cp_custom.group(2):
                cp_node["supports_opacity"] = False
            _current_parent()["children"].append(cp_node)
            if opens > closes:
                brace_depth += opens - closes
                stack.append((brace_depth, cp_node))
            continue

        if re.match(r'^(\w+)$', line) and line in color_state_vars:
            cv_node = _make_node(_next_id("colv"), "ColorView", text="")
            cv_node["bind_var"] = line
            cv_node["color_hex"] = color_state_vars[line]
            _current_parent()["children"].append(cv_node)
            continue

        if line.startswith("Chart"):
            ch_node = _make_node(_next_id("cht"), "MacChartView", rect=(0.0, 0.0, 380.0, 180.0), text="SwiftCharts")
            ch_node["chart_bars"] = []
            _current_parent()["children"].append(ch_node)
            if opens > closes:
                brace_depth += opens - closes
                stack.append((brace_depth, ch_node))
            continue

        if _current_parent().get("class") == "MacChartView":
            m_bm = re.search(
                r'(?:BarMark|LineMark)\(.*?(?:\.value\([^,]+,\s*"([^"]+)"\)|:\s*"([^"]+)")[^0-9]*?(?:\.value\([^,]+,\s*(\d+(?:\.\d+)?)\)|:\s*(\d+(?:\.\d+)?))',
                line,
            )
            if m_bm:
                lbl_c = m_bm.group(1) or m_bm.group(2)
                val_c = m_bm.group(3) or m_bm.group(4)
                _current_parent().setdefault("chart_bars", []).append((lbl_c, float(val_c)))
            if opens != closes:
                if opens > closes:
                    brace_depth += opens - closes
                else:
                    brace_depth -= closes - opens
                    while len(stack) > 1 and brace_depth < stack[-1][0]:
                        stack.pop()
            continue

        m_md = re.match(r'^Markdown\(\s*"([^"]+)"\s*\)', line)
        if m_md:
            _current_parent()["children"].append(_make_node(_next_id("md"), "MarkdownView", text=m_md.group(1)))
            continue

        m_web = re.match(r'^(?:WKWebView|WebView)\(', line)
        if m_web:
            m_wu = re.search(r'"(https?://[^"]+|<[^"]+)"', line)
            _current_parent()["children"].append(
                _make_node(_next_id("web"), "WKWebView", rect=(0.0, 0.0, 480.0, 220.0), text=m_wu.group(1) if m_wu else "https://apple.com")
            )
            continue

        m_lvl = re.match(r'^LevelIndicator\(', line)
        if m_lvl:
            m_lv = re.search(r'value\s*:\s*(\d+(?:\.\d+)?)', line)
            m_lt = re.search(r'total\s*:\s*(\d+(?:\.\d+)?)', line)
            lv_node = _make_node(_next_id("lvl"), "NSLevelIndicator", text="")
            lv_node["value"] = int(float(m_lv.group(1))) if m_lv else 3
            lv_node["max_val"] = max(1, int(float(m_lt.group(1)))) if m_lt else 5
            _current_parent()["children"].append(lv_node)
            continue

        m_pth = re.match(r'^PathControl\(', line)
        if m_pth:
            m_ps = re.search(r'"([^"]+)"', line)
            _current_parent()["children"].append(
                _make_node(_next_id("pth"), "NSPathControl", text=m_ps.group(1) if m_ps else "/Users/Demo/Projects")
            )
            continue

        m_tok = re.match(r'^TokenField\(', line)
        if m_tok:
            m_tlist = re.search(r'tokens\s*:\s*\[([^\]]*)\]', line)
            toks = re.findall(r'"([^"]+)"', m_tlist.group(1) if m_tlist else line)
            t_node = _make_node(_next_id("tok"), "NSTokenField", text=", ".join(toks))
            t_node["options"] = toks
            _current_parent()["children"].append(t_node)
            continue

        m_lot = re.match(r'^(?:LottieView|LottieAnimationView)\(', line)
        if m_lot:
            m_ln = re.search(r'"([^"]+)"', line)
            _current_parent()["children"].append(
                _make_node(_next_id("lot"), "MacLottieView", rect=(0.0, 0.0, 120.0, 120.0), text=m_ln.group(1) if m_ln else "pulse")
            )
            continue

        m_kf = re.match(r'^(?:KFImage|AsyncImage)\(', line)
        if m_kf:
            m_ku = re.search(r'"(https?://[^"]+)"', line)
            _current_parent()["children"].append(
                _make_node(_next_id("kfi"), "MacAsyncImageView", rect=(0.0, 0.0, 96.0, 96.0), text=m_ku.group(1) if m_ku else "")
            )
            if opens != closes:
                if opens > closes:
                    brace_depth += opens - closes
                else:
                    brace_depth -= closes - opens
                    while len(stack) > 1 and brace_depth < stack[-1][0]:
                        stack.pop()
            continue

        if re.match(r'^(LazyVGrid|Grid)\b', line):
            node = _make_node(_next_id("grd"), "NSGridView", stack_orient=0)
            _current_parent()["children"].append(node)
            if opens > closes:
                brace_depth += opens - closes
                stack.append((brace_depth, node))
            continue

        def _apply_inline_badge_frame(target_node: dict, expr: str) -> None:
            m_bdg = re.search(r'\.badge\(\s*(?:"([^"]*)"|(\d+))\s*\)', expr)
            if m_bdg:
                val_b = m_bdg.group(1) if m_bdg.group(1) is not None else m_bdg.group(2)
                if val_b != "":
                    target_node["badge"] = val_b
            for m_fr in re.finditer(r'\.frame\(([^)]+)\)', expr):
                fargs = m_fr.group(1)
                fw = re.search(r'(?:minWidth|width)\s*:\s*(\d+(?:\.\d+)?)', fargs)
                fh = re.search(r'(?:minHeight|height)\s*:\s*(\d+(?:\.\d+)?)', fargs)
                if fw or fh:
                    old_w, old_h = target_node.get("frame_size") or (None, None)
                    new_w = float(fw.group(1)) if fw else old_w
                    new_h = float(fh.group(1)) if fh else old_h
                    target_node["frame_size"] = (new_w, new_h)

        m_txt = re.match(r'^Text\(\s*"([^"]*)"\s*\)', line)
        if m_txt:
            is_bold = ".bold" in line or ".title" in line or ".headline" in line
            fsz = 20.0 if ".title" in line else (15.0 if ".headline" in line else 13.0)
            t_node = _make_node(_next_id("lbl"), "NSTextField", text=m_txt.group(1), align=2, font_size=fsz, is_bold=is_bold)
            _apply_inline_badge_frame(t_node, line)
            _current_parent()["children"].append(t_node)

        m_img = re.match(r'^Image\(\s*(systemName\s*:\s*)?"([^"]+)"\s*\)', line)
        if m_img:
            m_sz = re.search(r'\.frame\(\s*width\s*:\s*(\d+)\s*,\s*height\s*:\s*(\d+)', line)
            rect = (0.0, 0.0, float(m_sz.group(1)), float(m_sz.group(2))) if m_sz else (0.0, 0.0, 72.0, 72.0)
            img_node = _make_node(_next_id("img"), "NSImageView", rect=rect, text=m_img.group(2))
            img_node["is_sf_symbol"] = bool(m_img.group(1))
            _apply_inline_badge_frame(img_node, line)
            _current_parent()["children"].append(img_node)

        m_btn = re.match(r'^Button\(\s*"([^"]+)"([^\n]*)', line)
        if m_btn:
            b_node = _make_node(_next_id("btn"), "NSButton", rect=(0.0, 0.0, 140.0, 30.0), text=m_btn.group(1), align=2, is_bold=True)
            if "role: .destructive" in line:
                b_node["btn_style"] = "destructive"
            if ".borderedProminent" in line:
                b_node["btn_style"] = "primary"
            elif ".borderless" in line or ".plain" in line:
                b_node["btn_style"] = "borderless"
            if ".disabled(true)" in line:
                b_node["disabled"] = True
            _apply_inline_badge_frame(b_node, line)
            _current_parent()["children"].append(b_node)
        elif re.match(r'^Button\b', line):
            m_inline_lbl = re.search(r'(?:Text|Label)\(\s*"([^"]+)"', line)
            btn_node = _make_node(
                _next_id("btn"), "NSButton", rect=(0.0, 0.0, 140.0, 30.0),
                text=m_inline_lbl.group(1) if m_inline_lbl else "Action", align=2, is_bold=True
            )
            _current_parent()["children"].append(btn_node)
            if opens > closes and not m_inline_lbl:
                brace_depth += opens - closes
                stack.append((brace_depth, btn_node))
                continue

        if _current_parent().get("class") == "NSButton" and re.match(r'^\}\s*label\s*:\s*\{', line):
            m_lbl_inline = re.search(r'(?:Text|Label)\(\s*"([^"]+)"', line)
            if m_lbl_inline:
                _current_parent()["text"] = m_lbl_inline.group(1)
            continue

        if _current_parent().get("class") == "NSButton" and m_txt:
            _current_parent()["text"] = m_txt.group(1)
            _current_parent()["children"].pop()

        # Modifiers on their own line (apply to last child of current parent)
        if line.startswith(".") and _current_parent()["children"]:
            last_node = _current_parent()["children"][-1]
            m_ti = re.search(r'\.tabItem\b.*?"([^"]+)"', line)
            if m_ti:
                last_node["tab_title"] = m_ti.group(1)
            if ".font(.title)" in line:
                last_node["font_size"] = 20.0
                last_node["is_bold"] = True
            elif ".font(.headline)" in line:
                last_node["font_size"] = 15.0
                last_node["is_bold"] = True
            elif ".bold()" in line:
                last_node["is_bold"] = True
            if ".pickerStyle(.menu)" in line and last_node.get("class") == "NSSegmentedControl":
                last_node["class"] = "NSPopUpButton"
            if ".colorPickerWellStyle(.expanded)" in line:
                last_node["well_style"] = "expanded"
            elif ".colorPickerWellStyle(.minimal)" in line:
                last_node["well_style"] = "minimal"
            elif ".colorPickerWellStyle(.compact)" in line:
                last_node["well_style"] = "compact"
            if ".buttonStyle(.borderedProminent)" in line:
                last_node["btn_style"] = "primary"
            elif ".buttonStyle(.borderless)" in line or ".buttonStyle(.plain)" in line:
                last_node["btn_style"] = "borderless"
            elif ".buttonStyle(.bordered)" in line:
                last_node["btn_style"] = "secondary"
            if ".disabled(true)" in line:
                last_node["disabled"] = True
            if ".tint(.red)" in line:
                last_node["btn_style"] = "destructive"
            m_al = re.search(r'\.alert\(\s*"([^"]+)"', line)
            if m_al:
                root_win["alert"] = {"title": m_al.group(1), "message": "", "buttons": ["OK"]}
            if ".searchable(" in line:
                m_ph = re.search(r'prompt\s*:\s*"([^"]+)"', line)
                _current_parent()["children"].insert(
                    0, _make_node(_next_id("srch"), "NSSearchField", rect=(0.0, 0.0, 260.0, 28.0), text=m_ph.group(1) if m_ph else "Search...")
                )
            if ".popover(" in line:
                m_pt = re.search(r'Text\(\s*"([^"]+)"', line)
                last_node["action_type"] = "popover"
                last_node["action_payload"] = m_pt.group(1) if m_pt else "macOS NSPopover Content"
            if ".sheet(" in line:
                m_st = re.search(r'Text\(\s*"([^"]+)"', line)
                last_node["action_type"] = "sheet"
                last_node["action_payload"] = m_st.group(1) if m_st else "macOS Modal Sheet"
            if ".fileImporter(" in line or ".fileExporter(" in line:
                last_node["action_type"] = "file_picker"
                last_node["action_payload"] = "save" if ".fileExporter(" in line else "open"
            if line.startswith(".contextMenu"):
                cm_items = re.findall(r'(?:Button|Text)\(\s*"([^"]+)"', line)
                if cm_items:
                    last_node["context_menu"] = cm_items
                elif opens > closes:
                    last_node.setdefault("context_menu", [])
                    skip_depth = opens - closes
                    d_cm = opens - closes
                    for nxt_raw in lines[line_idx + 1:]:
                        o2, c2 = _count_braces_safe(nxt_raw.strip())
                        last_node["context_menu"].extend(re.findall(r'(?:Button|Text)\(\s*"([^"]+)"', nxt_raw))
                        d_cm += o2 - c2
                        if d_cm <= 0:
                            break
                    continue
            _apply_inline_badge_frame(last_node, line)

        if opens != closes:
            if opens > closes:
                brace_depth += opens - closes
            else:
                brace_depth -= closes - opens
                while len(stack) > 1 and brace_depth < stack[-1][0]:
                    stack.pop()

    return {"path": os.path.abspath(path), "object_count": uid + 1, "roots": [root_win]}


def _parse_appkit(src: str, path: str) -> Dict[str, Any]:
    """Parse Objective-C (.m), Objective-C++ (.mm), or Swift (.swift) AppKit windows, controls, and NSLayoutConstraint."""
    is_objc = path.lower().endswith((".m", ".mm")) or "@implementation" in src
    is_objcpp = path.lower().endswith(".mm") or ("std::" in src and "@implementation" in src)
    win_w, win_h = 520.0, 340.0
    m_rect = re.search(r'(?:initWithContentRect|contentRect)\s*:\s*(?:NSMakeRect|NSRect\s*\(\s*x\s*:\s*[^,]+,\s*y\s*:\s*[^,]+,\s*width\s*:\s*|NSMakeRect\s*\(\s*[^,]+,\s*[^,]+,\s*)(\d+(?:\.\d+)?)\s*,\s*(?:height\s*:\s*)?(\d+(?:\.\d+)?)', src)
    if not m_rect:
        m_rect = re.search(r'(?:NSMakeRect|NSRect\s*\(\s*x\s*:\s*[^,]+,\s*y\s*:\s*[^,]+,\s*width\s*:\s*|NSMakeRect\s*\(\s*[^,]+,\s*[^,]+,\s*)(\d+(?:\.\d+)?)\s*,\s*(?:height\s*:\s*)?(\d+(?:\.\d+)?)', src)
    if m_rect:
        win_w, win_h = float(m_rect.group(1)), float(m_rect.group(2))

    m_title = re.search(r'\.title\s*=\s*@?"([^"]+)"', src)
    win_title = m_title.group(1) if m_title else os.path.basename(path)

    appearance = "auto"
    if re.search(r'NSAppearanceNameDarkAqua|\.darkAqua', src):
        appearance = "dark"
    elif re.search(r'NSAppearanceNameAqua|\.aqua\b', src):
        appearance = "light"

    root_win = _make_node("content", "NSWindow", (0.0, 0.0, win_w, win_h), win_title)
    root_win["appearance"] = appearance
    # Parse NSMenu / NSMenuItem declarations if present
    appkit_menus: List[Dict[str, Any]] = []
    for mm in re.finditer(r'(?:NSMenu\s*\*\s*\w+\s*=\s*\[\[NSMenu alloc\]\s*initWithTitle:\s*@"([^"]+)"|(?:let|var)\s+\w+\s*=\s*NSMenu\(\s*title:\s*"([^"]+)")', src):
        mtitle = mm.group(1) or mm.group(2)
        appkit_menus.append({"title": mtitle, "items": ["Open", "Save", "Preferences..."]})
    if appkit_menus:
        root_win["menus"] = appkit_menus
    if "NSOpenPanel" in src:
        root_win["has_open_panel"] = True
    if "NSSavePanel" in src:
        root_win["has_save_panel"] = True
    if "NSPopover" in src:
        root_win["has_popover"] = True
    src_clean_ak = re.sub(r'//.*$', '', src, flags=re.MULTILINE)
    src_clean_ak = re.sub(r'/\*.*?\*/', '', src_clean_ak, flags=re.DOTALL)
    if "NSStatusBar" in src_clean_ak or "NSStatusItem" in src_clean_ak:
        m_sb_title = re.search(r'(?:button\??\.title\s*=\s*@?"([^"]+)"|setTitle:\s*@"([^"]+)")', src_clean_ak)
        st_items = re.findall(r'(?:initWithTitle|addItemWithTitle):\s*@"([^"]+)"', src_clean_ak)
        si_title = next((g for g in m_sb_title.groups() if g), None) if m_sb_title else (st_items[0] if st_items else "Status")
        root_win["status_item"] = {"title": si_title, "items": st_items or ["Show Window", "About", "Quit"]}
    nodes_by_var: Dict[str, Dict[str, Any]] = {"content": root_win, "window": root_win}

    # Find variable declarations of AppKit controls
    _APPKIT_CLS = (
        r"(?:NS(?:View|ImageView|TextField|SecureTextField|SearchField|TextView|"
        r"Button|Switch|Slider|ProgressIndicator|Stepper|ComboBox|PopUpButton|"
        r"OutlineView|TableView|SegmentedControl|VisualEffectView|GlassEffectView|"
        r"SplitView|StackView|Box|ScrollView|TabView|DatePicker|ColorWell|GridView|Matrix|Form|LevelIndicator|PathControl|TokenField)|WKWebView)"
    )
    if is_objc:
        var_pat = re.compile(rf'({_APPKIT_CLS})\s*\*\s*(\w+)\s*=\s*([^\n;]+);')
    else:
        var_pat = re.compile(rf'(?:let|var)\s+(\w+)\s*=\s*({_APPKIT_CLS})\s*\(([^\n]*)\)')

    for m in var_pat.finditer(src):
        if is_objc:
            cls, var, rhs = m.group(1), m.group(2), m.group(3)
        else:
            var, cls, rhs = m.group(1), m.group(2), m.group(3)

        if var == "window" or ("contentView" in rhs and "alloc" not in rhs and "()" not in rhs):
            nodes_by_var[var] = root_win
            continue
        rect = None
        rm = re.search(r'NSMakeRect\(\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*\)', rhs)
        if rm:
            rect = tuple(float(rm.group(i)) for i in range(1, 5))

        text = ""
        tm = re.search(r'(?:labelWithString:|buttonWithTitle:|checkboxWithTitle:|radioButtonWithTitle:|title:|stringValue:|placeholderString:)\s*@?"([^"]+)"', rhs)
        if tm:
            text = tm.group(1)
        if cls == "NSButton":
            if "checkboxWithTitle" in rhs:
                cls = "NSCheckBox"
            elif "radioButtonWithTitle" in rhs:
                cls = "NSRadioButton"
        elif cls == "NSTextField" and ("placeholderString" in rhs or "NSTextField()" in rhs or "[[NSTextField alloc]" in rhs):
            if "labelWithString" not in rhs:
                cls = "NSEditableTextField"
        if cls == "NSSegmentedControl":
            lm = re.search(r'labels:\s*\[([^\]]+)\]', rhs)
            if lm:
                items = re.findall(r'"([^"]+)"', lm.group(1))
                if items:
                    text = " | ".join(items)

        is_bold = "bold" in rhs.lower()
        node = _make_node(var, cls, rect=rect, text=text, align=2 if cls in ("NSButton", "NSSegmentedControl") else 0, is_bold=is_bold)
        nodes_by_var[var] = node

    # Attach property assignments (frame, alignment, font, image)
    for var, node in nodes_by_var.items():
        if var in ("content", "window"):
            continue
        fm = re.search(rf'\b{re.escape(var)}\.frame\s*=\s*NSMakeRect\(\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*\)', src)
        if fm:
            node["rect"] = tuple(float(fm.group(i)) for i in range(1, 5))
        am = re.search(rf'\b{re.escape(var)}\.alignment\s*=\s*\.?(?:NSTextAlignment)?(Center|center|Right|right|Left|left)', src)
        if am:
            av = am.group(1).lower()
            node["align"] = 2 if av == "center" else (1 if av == "right" else 0)
        bm = re.search(rf'\b{re.escape(var)}\.font\s*=.*boldSystemFont(?:OfSize:|\(ofSize:\s*)(\d+(?:\.\d+)?)', src)
        if node.get("class") == "NSPathControl":
            pm_url = re.search(rf'\b{re.escape(var)}\.url\s*=\s*URL\(\s*fileURLWithPath\s*:\s*"([^"]+)"', src)
            if not pm_url:
                pm_url = re.search(rf'\[\s*{re.escape(var)}\s+setURL:\s*\[\s*NSURL\s+fileURLWithPath:\s*@"([^"]+)"', src)
            if pm_url:
                node["text"] = pm_url.group(1)
        if bm:
            node["is_bold"] = True
            node["font_size"] = float(bm.group(1))
        sm = re.search(rf'\b{re.escape(var)}\.font\s*=.*systemFont(?:OfSize:|\(ofSize:\s*)(\d+(?:\.\d+)?)', src)
        if sm:
            node["font_size"] = float(sm.group(1))
        im = re.search(rf'\b{re.escape(var)}\.image\s*=.*(?:NSImageNameApplicationIcon|applicationIconName|"([^"]+)")', src)
        if im:
            node["text"] = im.group(1) or "NSApplicationIcon"
        sv = re.search(rf'\b{re.escape(var)}\.isVertical\s*=\s*(true|false|YES|NO)', src)
        if sv:
            is_vert_divider = sv.group(1) in ("true", "YES")
            node["stack_orient"] = 0 if is_vert_divider else 1
        or_m = re.search(rf'\b{re.escape(var)}\.orientation\s*=\s*(?:\.(horizontal|vertical)|NSUserInterfaceLayoutOrientation(Horizontal|Vertical))', src)
        if or_m:
            ov = (or_m.group(1) or or_m.group(2) or "").lower()
            node["stack_orient"] = 0 if ov == "horizontal" else 1
        ph_m = re.search(rf'\b{re.escape(var)}\.placeholderString\s*=\s*@?"([^"]+)"', src)
        if ph_m:
            if node["class"] == "NSTextField":
                node["class"] = "NSEditableTextField"
            node["text"] = ph_m.group(1)
        bt_m = re.search(rf'\b{re.escape(var)}\.(?:setButtonType\(|bezelStyle\s*=|setButtonType:).*?(switch|radio|NSButtonTypeSwitch|NSButtonTypeRadio)', src, re.IGNORECASE)
        if bt_m and node["class"] == "NSButton":
            node["class"] = "NSCheckBox" if "switch" in bt_m.group(1).lower() else "NSRadioButton"
        bx_m = re.search(rf'\b{re.escape(var)}\.boxType\s*=\s*(?:\.separator|NSBoxSeparator)', src)
        if bx_m and node["class"] == "NSBox":
            node["class"] = "NSDivider"
        bt_title = re.search(rf'(?:\b{re.escape(var)}\.(?:title|stringValue)\s*=|\[{re.escape(var)}\s+(?:setTitle|setStringValue):)\s*@?"([^"]+)"', src)
        if bt_title and node["class"] in ("NSBox", "NSButton", "NSCheckBox", "NSRadioButton", "NSTextField"):
            node["text"] = bt_title.group(1)
        ph_bracket = re.search(rf'\[{re.escape(var)}\s+setPlaceholderString:\s*@?"([^"]+)"\]', src)
        if ph_bracket:
            if node["class"] == "NSTextField":
                node["class"] = "NSEditableTextField"
            node["text"] = ph_bracket.group(1)
        if node["class"] == "NSButton":
            if re.search(rf'\b{re.escape(var)}\.keyEquivalent\s*=\s*@?"\\r"', src):
                node["btn_style"] = "primary"
            if re.search(rf'\b{re.escape(var)}\.hasDestructiveAction\s*=\s*(?:true|YES)', src):
                node["btn_style"] = "destructive"
            if re.search(rf'\b{re.escape(var)}\.isBordered\s*=\s*(?:false|NO)', src):
                node["btn_style"] = "borderless"
            if re.search(rf'\b{re.escape(var)}\.isEnabled\s*=\s*(?:false|NO)', src):
                node["disabled"] = True
        cb_items = re.search(rf'(?:\[{re.escape(var)}\s+addItemsWithTitles:\s*@|\b{re.escape(var)}\.(?:addItems\(withTitles:\s*|addItemsWithTitles:\s*@))\[([^\]]+)\]', src)
        if cb_items:
            items = re.findall(r'"([^"]+)"', cb_items.group(1))
            if items:
                node["text"] = " | ".join(items)
        sl_min = re.search(rf'\b{re.escape(var)}\.minValue\s*=\s*(-?\d+(?:\.\d+)?)', src)
        sl_max = re.search(rf'\b{re.escape(var)}\.maxValue\s*=\s*(-?\d+(?:\.\d+)?)', src)
        sl_val = re.search(rf'\b{re.escape(var)}\.(?:doubleValue|floatValue|integerValue)\s*=\s*(-?\d+(?:\.\d+)?)', src)
        if sl_min:
            node["min_val"] = float(sl_min.group(1))
        if sl_max:
            node["max_val"] = float(sl_max.group(1))
        if sl_val:
            node["value"] = float(sl_val.group(1))

    # Explicit window.contentView = host / [window setContentView:host]
    parent_assigned = set()
    for cvm in re.finditer(r'(?:\[\w+\s+setContentView:\s*|\b\w+\.contentView\s*=\s*)(\w+)', src):
        cv_var = cvm.group(1)
        if cv_var in nodes_by_var and cv_var not in parent_assigned and nodes_by_var[cv_var] is not root_win:
            root_win["children"].append(nodes_by_var[cv_var])
            parent_assigned.add(cv_var)

    # Hierarchy via addSubview / addArrangedSubview
    for am in re.finditer(r'(?:\[|\b)(\w+)(?:\s+(?:addSubview|addArrangedSubview):\s*|\.(?:addSubview|addArrangedSubview)\(\s*)(\w+)', src):
        p_var, c_var = am.group(1), am.group(2)
        if p_var in nodes_by_var and c_var in nodes_by_var and c_var not in parent_assigned:
            nodes_by_var[p_var]["children"].append(nodes_by_var[c_var])
            parent_assigned.add(c_var)

    # Parse NSTableColumn -> NSTableView.columns
    col_titles: Dict[str, str] = {}
    for cm in re.finditer(r'(?:NSTableColumn\s*\*\s*(\w+)|(?:let|var)\s+(\w+)\s*=\s*NSTableColumn\([^\n]*\))', src):
        cvar = cm.group(1) or cm.group(2)
        col_titles[cvar] = cvar
    for cvar in list(col_titles):
        tm = re.search(rf'\b{re.escape(cvar)}\.title\s*=\s*@?"([^"]+)"', src)
        if tm:
            col_titles[cvar] = tm.group(1)
        else:
            im = re.search(
                rf'\b{re.escape(cvar)}\b[^\n]*(?:initWithIdentifier:\s*@?"([^"]+)"|NSTableColumn\([^\n]*identifier:\s*(?:NSUserInterfaceItemIdentifier\()?\s*"([^"]+)")',
                src,
            )
            if im:
                col_titles[cvar] = im.group(1) or im.group(2)
    for atm in re.finditer(r'(?:\[|\b)(\w+)(?:\s+addTableColumn:\s*|\.addTableColumn\(\s*)(\w+)', src):
        tv_var, col_var = atm.group(1), atm.group(2)
        if tv_var in nodes_by_var and col_var in col_titles:
            nodes_by_var[tv_var].setdefault("columns", []).append(col_titles[col_var])

    # Parse NSTabViewItem -> NSTabView children
    tab_items: Dict[str, Dict[str, str]] = {}
    for tm in re.finditer(r'(?:NSTabViewItem\s*\*\s*(\w+)|(?:let|var)\s+(\w+)\s*=\s*NSTabViewItem\([^\n]*\))', src):
        tvar = tm.group(1) or tm.group(2)
        tab_items[tvar] = {"label": tvar, "view": ""}
    for tvar, info in tab_items.items():
        lm = re.search(rf'\b{re.escape(tvar)}\.label\s*=\s*@?"([^"]+)"', src)
        if lm:
            info["label"] = lm.group(1)
        vm = re.search(rf'\b{re.escape(tvar)}\.view\s*=\s*(\w+)', src)
        if vm:
            info["view"] = vm.group(1)
    for atm in re.finditer(r'(?:\[|\b)(\w+)(?:\s+addTabViewItem:\s*|\.addTabViewItem\(\s*)(\w+)', src):
        tabv_var, item_var = atm.group(1), atm.group(2)
        if tabv_var in nodes_by_var and item_var in tab_items:
            vname = tab_items[item_var]["view"]
            if vname in nodes_by_var and vname not in parent_assigned:
                child_node = nodes_by_var[vname]
                child_node["tab_title"] = tab_items[item_var]["label"]
                nodes_by_var[tabv_var]["children"].append(child_node)
                parent_assigned.add(vname)

    # Parse NSAlert metadata scoped per alert variable
    for am in re.finditer(r'(?:NSAlert\s*\*\s*(\w+)|(?:let|var)\s+(\w+)\s*=\s*NSAlert\()', src):
        al_var = am.group(1) or am.group(2)
        m_al_msg = re.search(rf'\b{re.escape(al_var)}\.messageText\s*=\s*@?"([^"]+)"', src)
        if m_al_msg:
            m_al_inf = re.search(rf'\b{re.escape(al_var)}\.informativeText\s*=\s*@?"([^"]+)"', src)
            al_btns = re.findall(rf'(?:\[{re.escape(al_var)}\s+addButtonWithTitle:|\b{re.escape(al_var)}\.addButton\(withTitle:)\s*@?"([^"]+)"', src)
            root_win["alert"] = {
                "title": m_al_msg.group(1),
                "message": m_al_inf.group(1) if m_al_inf else "",
                "buttons": al_btns or ["OK"],
            }
            break

    # Fallback: attach orphan controls directly to content
    for var, node in nodes_by_var.items():
        if node is not root_win and var not in parent_assigned:
            root_win["children"].append(node)

    # Parse Swift NSLayoutConstraint.activate([...]) anchors
    c_pat = re.compile(
        r'(\w+)\.(leftAnchor|rightAnchor|topAnchor|bottomAnchor|leadingAnchor|trailingAnchor|widthAnchor|heightAnchor|centerXAnchor|centerYAnchor)'
        r'\.constraint\(\s*equalTo(?:Constant)?\s*:\s*'
        r'(?:(\w+)\.(leftAnchor|rightAnchor|topAnchor|bottomAnchor|leadingAnchor|trailingAnchor|widthAnchor|heightAnchor|centerXAnchor|centerYAnchor)'
        r'(?:\s*,\s*constant\s*:\s*(-?\d+(?:\.\d+)?))?|(-?\d+(?:\.\d+)?))\s*\)'
    )
    for cm in c_pat.finditer(src):
        f_var, f_an = cm.group(1), cm.group(2)
        s_var, s_an = cm.group(3), cm.group(4)
        c1, c2 = cm.group(5), cm.group(6)
        const_v = float(c1) if c1 is not None else (float(c2) if c2 is not None else 0.0)
        f_attr = _ATTR_MAP.get(f_an, 0)
        s_attr = _ATTR_MAP.get(s_an, 0) if s_an else 0
        if f_var in nodes_by_var and f_attr:
            root_win["constraints"].append({
                "first_id": f_var,
                "first_attr": f_attr,
                "second_id": s_var if (s_var in nodes_by_var) else None,
                "second_attr": s_attr,
                "mult": 1.0,
                "const": const_v,
            })

    # Parse ObjC Visual Format Language (VFL): constraintsWithVisualFormat:@"H:|-24-[a(80)]-12-[b(80)]"
    vfl_pat = re.compile(r'constraintsWithVisualFormat:\s*@"([^"]+)"')
    for vm in vfl_pat.finditer(src):
        vfl = vm.group(1).strip()
        is_horiz = not vfl.startswith("V:")
        body = re.sub(r'^[HV]:', '', vfl).strip()
        parts = list(re.finditer(r'\[(\w+)(?:\((?:==|>=|<=)?(\d+(?:\.\d+)?)(?:@\d+)?\))?\]', body))
        for idx, pm in enumerate(parts):
            t_var, t_sz = pm.group(1), pm.group(2)
            if t_var not in nodes_by_var:
                continue
            if t_sz:
                root_win["constraints"].append({
                    "first_id": t_var,
                    "first_attr": 7 if is_horiz else 8,
                    "second_id": None,
                    "second_attr": 0,
                    "mult": 1.0,
                    "const": float(t_sz),
                })
            if idx == 0:
                prefix = body[:pm.start()]
                if prefix.startswith("|"):
                    m_sp = re.search(r'-(\d+(?:\.\d+)?)-', prefix)
                    lead_c = float(m_sp.group(1)) if m_sp else (20.0 if "-" in prefix else 0.0)
                    root_win["constraints"].append({
                        "first_id": t_var,
                        "first_attr": 5 if is_horiz else 3,
                        "second_id": "content",
                        "second_attr": 5 if is_horiz else 3,
                        "mult": 1.0,
                        "const": lead_c,
                    })
            else:
                prev_m = parts[idx - 1]
                prev_var = prev_m.group(1)
                gap_txt = body[prev_m.end():pm.start()]
                m_gap = re.search(r'-(\d+(?:\.\d+)?)-', gap_txt)
                gap_c = float(m_gap.group(1)) if m_gap else (8.0 if "-" in gap_txt else 0.0)
                if prev_var in nodes_by_var:
                    root_win["constraints"].append({
                        "first_id": t_var,
                        "first_attr": 5 if is_horiz else 3,
                        "second_id": prev_var,
                        "second_attr": 6 if is_horiz else 4,
                        "mult": 1.0,
                        "const": gap_c,
                    })

    # Parse WKWebView URL / HTML and ObjC dynamic runtime calls (NSClassFromString, performSelector:, KVC)
    src_no_comments = re.sub(r'//.*$', '', src, flags=re.MULTILINE)
    src_no_comments = re.sub(r'/\*.*?\*/', '', src_no_comments, flags=re.DOTALL)
    for var, node in nodes_by_var.items():
        if node.get("class") == "WKWebView" and not node.get("text"):
            m_html = re.search(rf'\b{re.escape(var)}\b\.loadHTMLString\(\s*"([^"]+)"|\[\s*{re.escape(var)}\s+loadHTMLString:\s*@"([^"]+)"', src_no_comments)
            if m_html:
                node["text"] = next((g for g in m_html.groups() if g), "")
                continue
            m_wurl = re.search(rf'\b{re.escape(var)}\b[^;]*?(https?://[^"\'\s]+)', src_no_comments)
            if not m_wurl:
                m_wurl = re.search(r'URLWithString:\s*@"([^"]+)"|URL\(\s*string:\s*"([^"]+)"', src_no_comments)
            if m_wurl:
                node["text"] = next((g for g in m_wurl.groups() if g), "")

    if is_objc:
        dyn_events: List[str] = []
        last_direct_pos: Dict[str, int] = {}
        for var in nodes_by_var:
            for dm_set in re.finditer(rf'\[{re.escape(var)}\s+set(?:Title|StringValue|PlaceholderString):\s*@"([^"]*)"\]', src_no_comments):
                last_direct_pos[var] = max(last_direct_pos.get(var, -1), dm_set.start())

        for dm in re.finditer(r'NSClassFromString\(\s*@"([^"]+)"\s*\)', src_no_comments):
            dyn_events.append(f"NSClassFromString({dm.group(1)})")
        for pm in re.finditer(r'\[(?:self\.)?(\w+)\s+performSelector:\s*@selector\(([^)]+)\)(?:\s+withObject:\s*(?:@"([^"]*)"|([^\]]+)))?\]', src_no_comments):
            p_var, p_sel, p_obj_str, p_obj_raw = pm.group(1), pm.group(2), pm.group(3), pm.group(4)
            if p_obj_str is not None:
                dyn_events.append(f"[{p_var} performSelector:@selector({p_sel}) withObject:{p_obj_str!r}]")
                if p_var in nodes_by_var and p_sel in ("setTitle:", "setStringValue:") and pm.start() >= last_direct_pos.get(p_var, -1):
                    nodes_by_var[p_var]["text"] = p_obj_str
                    last_direct_pos[p_var] = pm.start()
            elif p_obj_raw:
                dyn_events.append(f"[{p_var} performSelector:@selector({p_sel}) withObject:{p_obj_raw.strip()}]")
            else:
                dyn_events.append(f"[{p_var} performSelector:@selector({p_sel})]")
        for km in re.finditer(r'\[(?:self\.)?(\w+)\s+setValue:\s*(?:@"([^"]*)"|(@YES|@NO|@-?\d+(?:\.\d+)?))\s+for(?:Key|KeyPath):\s*@"([^"]+)"\]', src_no_comments):
            k_var, k_str, k_lit, k_key = km.group(1), km.group(2), km.group(3), km.group(4)
            k_val = k_str if k_str is not None else k_lit
            dyn_events.append(f"[{k_var} setValue:{k_val!r} forKey:{k_key!r}]")
            if k_str is not None and k_var in nodes_by_var and k_key in ("stringValue", "title", "text", "placeholderString"):
                if km.start() >= last_direct_pos.get(k_var, -1):
                    nodes_by_var[k_var]["text"] = k_str
                    last_direct_pos[k_var] = km.start()
        if dyn_events:
            root_win["objc_dynamic"] = dyn_events

    return {"path": os.path.abspath(path), "object_count": len(nodes_by_var), "roots": [root_win]}


def parse_source_to_ui_tree(path: str) -> Dict[str, Any]:
    """Auto-detect SwiftUI vs AppKit (Swift/ObjC) and return UI tree compatible with render_ui_trees."""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        src = f.read()
    code_only = re.sub(r'//.*$', '', src, flags=re.MULTILINE)
    code_only = re.sub(r'/\*.*?\*/', '', code_only, flags=re.DOTALL)
    code_no_str = re.sub(r'"(?:\\.|[^"\\])*"', '""', code_only)
    if re.search(r'^\s*import\s+SwiftUI\b', code_no_str, re.MULTILINE) or re.search(r':\s*View\b', code_no_str) or "var body: some View" in code_no_str:
        return _parse_swiftui(src, path)
    return _parse_appkit(src, path)


if __name__ == "__main__":
    import argparse
    import json
    ap = argparse.ArgumentParser(description="Parse Swift/ObjC/SwiftUI source to JSON UI tree")
    ap.add_argument("source", help="Path to .swift or .m file")
    ap.add_argument("--json", action="store_true", help="Print JSON UI tree to stdout")
    args = ap.parse_args()
    tree = parse_source_to_ui_tree(args.source)
    print(json.dumps(tree, ensure_ascii=False))
