import Foundation
import MacOSShimC

public typealias CGFloat = Double

public struct Selector: ExpressibleByStringLiteral {
    public let name: String
    public init(_ name: String) { self.name = name }
    public init(stringLiteral value: String) { self.name = value }
}

public struct NSPoint: Equatable, Sendable {
    public var x: CGFloat
    public var y: CGFloat
    public init(x: CGFloat = 0, y: CGFloat = 0) {
        self.x = x; self.y = y
    }
}

public struct NSSize: Equatable, Sendable {
    public var width: CGFloat
    public var height: CGFloat
    public init(width: CGFloat = 0, height: CGFloat = 0) {
        self.width = width; self.height = height
    }
}

public func NSMakePoint(_ x: CGFloat, _ y: CGFloat) -> NSPoint { NSPoint(x: x, y: y) }
public func NSMakeSize(_ w: CGFloat, _ h: CGFloat) -> NSSize { NSSize(width: w, height: h) }

public struct NSRect {
    public var x: CGFloat
    public var y: CGFloat
    public var width: CGFloat
    public var height: CGFloat
    public init(x: CGFloat, y: CGFloat, width: CGFloat, height: CGFloat) {
        self.x = x; self.y = y; self.width = width; self.height = height
    }
}

public func NSMakeRect(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat) -> NSRect {
    NSRect(x: x, y: y, width: w, height: h)
}

public struct NSWindowStyleMask: OptionSet {
    public let rawValue: UInt
    public init(rawValue: UInt) { self.rawValue = rawValue }
    public static let titled = NSWindowStyleMask(rawValue: 1 << 0)
    public static let closable = NSWindowStyleMask(rawValue: 1 << 1)
    public static let miniaturizable = NSWindowStyleMask(rawValue: 1 << 2)
    public static let resizable = NSWindowStyleMask(rawValue: 1 << 3)
    public static let fullSizeContentView = NSWindowStyleMask(rawValue: 1 << 15)
}

open class NSResponder {
    open weak var nextResponder: NSResponder?
    private var _actionMap: [String: (Any?) -> Bool] = [:]
    public init() {}
    open func registerAction(_ selector: Selector, handler: @escaping (Any?) -> Bool) {
        _actionMap[selector.name] = handler
    }
    open func validateMenuItem(_ menuItem: NSMenuItem) -> Bool {
        return menuItem.isEnabled
    }
    open func tryToPerform(_ action: Selector, with object: Any?) -> Bool {
        if let h = _actionMap[action.name], h(object) { return true }
        if let nr = nextResponder { return nr.tryToPerform(action, with: object) }
        return false
    }
    open func performKeyEquivalent(with event: Any?) -> Bool {
        return nextResponder?.performKeyEquivalent(with: event) ?? false
    }
}

public enum NSBackingStoreType {
    case buffered
}

public final class NSFont {
    public let size: CGFloat
    public let isBold: Bool
    public init(size: CGFloat, isBold: Bool = false) {
        self.size = size; self.isBold = isBold
    }
    public static func systemFont(ofSize size: CGFloat) -> NSFont { NSFont(size: size, isBold: false) }
    public static func boldSystemFont(ofSize size: CGFloat) -> NSFont { NSFont(size: size, isBold: true) }
}

public final class NSImage {
    public static let applicationIconName = "NSApplicationIcon"
    public let name: String
    public init?(named name: String) { self.name = name }
    public convenience init?(systemSymbolName: String, accessibilityDescription: String?) {
        self.init(named: systemSymbolName)
    }
}

public enum NSTextAlignment: Sendable {
    case left, center, right
}

public final class NSLayoutConstraint {
    private let applyFn: (() -> Void)?
    public init(_ applyFn: (() -> Void)? = nil) { self.applyFn = applyFn }
    public static func activate(_ constraints: [NSLayoutConstraint]) {
        for c in constraints { c.applyFn?() }
    }
}

public final class NSLayoutAnchor {
    public weak var view: NSView?
    public init(view: NSView? = nil) { self.view = view }
    public func constraint(equalTo anchor: NSLayoutAnchor, constant: CGFloat = 0) -> NSLayoutConstraint {
        _ = anchor; _ = constant
        return NSLayoutConstraint()
    }
}

public final class NSLayoutDimension {
    public weak var view: NSView?
    public let isWidth: Bool
    public init(view: NSView? = nil, isWidth: Bool) { self.view = view; self.isWidth = isWidth }
    public func constraint(equalToConstant c: CGFloat) -> NSLayoutConstraint {
        let v = view
        let isW = isWidth
        return NSLayoutConstraint {
            guard let v = v else { return }
            if isW { v._reqW = Int32(c) } else { v._reqH = Int32(c) }
            if v._reqW > 0 || v._reqH > 0 {
                mac_view_set_frame_size(v.handle, v._reqW, v._reqH)
            }
        }
    }
}

open class NSView: NSResponder {
    public var handle: MacViewHandle
    public var subviews: [NSView] = []
    public var frame: NSRect = NSRect(x: 0, y: 0, width: 0, height: 0) {
        didSet {
            if translatesAutoresizingMaskIntoConstraints && (frame.width > 0 || frame.height > 0) {
                let parentH = Int32(superview?.frame.height ?? 0)
                mac_view_set_frame(handle, Int32(frame.x), Int32(frame.y), Int32(frame.width), Int32(frame.height), parentH)
            }
        }
    }
    public weak var superview: NSView? = nil
    public var translatesAutoresizingMaskIntoConstraints: Bool = true
    public var _reqW: Int32 = 0
    public var _reqH: Int32 = 0

    public lazy var centerXAnchor = NSLayoutAnchor(view: self)
    public lazy var topAnchor = NSLayoutAnchor(view: self)
    public lazy var bottomAnchor = NSLayoutAnchor(view: self)
    public lazy var leadingAnchor = NSLayoutAnchor(view: self)
    public lazy var trailingAnchor = NSLayoutAnchor(view: self)
    public lazy var widthAnchor = NSLayoutDimension(view: self, isWidth: true)
    public lazy var heightAnchor = NSLayoutDimension(view: self, isWidth: false)

    public init(handle: MacViewHandle) {
        self.handle = handle
        super.init()
    }

    public override convenience init() {
        self.init(handle: mac_view_create())
    }

    public convenience init(frame: NSRect) {
        self.init(handle: mac_view_create())
        self.frame = frame
        if frame.width > 0 || frame.height > 0 {
            mac_view_set_frame_size(handle, Int32(frame.width), Int32(frame.height))
        }
    }

    open func addSubview(_ view: NSView) {
        view.superview = self
        subviews.append(view)
        mac_view_add_subview(handle, view.handle)
        if view.translatesAutoresizingMaskIntoConstraints && (view.frame.width > 0 || view.frame.height > 0) {
            mac_view_set_frame(view.handle, Int32(view.frame.x), Int32(view.frame.y), Int32(view.frame.width), Int32(view.frame.height), Int32(self.frame.height))
        }
    }
}

public final class NSGlassEffectView: NSView {
    public convenience init() {
        self.init(handle: mac_glass_sidebar_create(0))
    }
    public override func addSubview(_ view: NSView) {
        view.superview = self
        subviews.append(view)
        let stretch: Int32 = (view is NSOutlineView || view is NSTableView || view is NSSplitView) ? 1 : 0
        mac_glass_sidebar_add_view(handle, view.handle, stretch)
    }
}

public typealias NSVisualEffectView = NSGlassEffectView

public final class NSSplitView: NSView {
    public enum DividerStyle { case thin, thick, paneSplitter }
    public var dividerStyle: DividerStyle = .thin
    public var isVertical: Bool = true {
        didSet {
            handle = mac_splitview_create(isVertical ? 0 : 1)
        }
    }

    public convenience init() {
        self.init(handle: mac_splitview_create(0))
    }

    public func addArrangedSubview(_ view: NSView) {
        let stretch: Int32 = subviews.isEmpty && isVertical ? 0 : 1
        subviews.append(view)
        mac_splitview_add_pane(handle, view.handle, stretch)
    }
}

public final class NSTextField: NSView {
    public var font: NSFont = .systemFont(ofSize: 12) {
        didSet {
            _ = mac_label_set_font(handle, Int32(font.size), font.isBold ? 1 : 0, 0)
        }
    }
    public var alignment: NSTextAlignment = .left
    public var placeholderString: String = ""

    public convenience init(labelWithString stringValue: String) {
        let h = stringValue.withCString { mac_label_create($0, 0, 0) }
        self.init(handle: h!)
    }

    public convenience init(string: String = "") {
        let h = string.withCString { mac_textfield_create($0, nil, nil) }
        self.init(handle: h!)
    }
}

public final class NSSearchField: NSView {
    public var placeholderString: String = "" {
        didSet {
            placeholderString.withCString { mac_textfield_set_placeholder(handle, $0) }
        }
    }
    public convenience init() {
        self.init(handle: "Search".withCString { mac_textfield_create($0, nil, nil) })
    }
}

public final class NSComboBox: NSView {
    private var items: [String] = []
    public convenience init() {
        self.init(handle: mac_popup_create(nil, 0, 0, nil, nil))
    }
    public func addItems(withTitles titles: [String]) {
        items.append(contentsOf: titles)
        let cStrings: [UnsafeMutablePointer<CChar>?] = items.map { strdup($0) }
        var constPtrs: [UnsafePointer<CChar>?] = cStrings.map { UnsafePointer($0) }
        constPtrs.withUnsafeMutableBufferPointer { buf in
            mac_popup_set_items(handle, buf.baseAddress, Int32(buf.count))
        }
        for p in cStrings { free(p) }
    }
}

public final class NSSlider: NSView {
    public var minValue: Double = 0
    public var maxValue: Double = 100
    public var doubleValue: Double = 50 {
        didSet {
            mac_slider_set_value(handle, minValue, maxValue, doubleValue)
        }
    }
    public convenience init() {
        self.init(handle: mac_slider_create(0, 100, 50, nil, nil))
    }
}

public final class NSProgressIndicator: NSView {
    public var doubleValue: Double = 0 {
        didSet {
            mac_progress_set_value(handle, doubleValue)
        }
    }
    public convenience init() {
        self.init(handle: mac_progress_create(0, 0))
    }
}

open class NSControl: NSView {
    open weak var target: AnyObject?
    open var action: Selector?
    open var isEnabled: Bool = true {
        didSet {
            mac_view_set_enabled(handle, isEnabled ? 1 : 0)
        }
    }
    open var isContinuous: Bool = false
    open var onAction: (() -> Void)?

    @discardableResult
    open func sendAction(_ action: Selector?, to target: AnyObject?) -> Bool {
        guard isEnabled else { return false }
        if let cb = onAction {
            cb()
            return true
        }
        if let act = action {
            if let r = target as? NSResponder {
                return r.tryToPerform(act, with: self)
            }
            if target == nil {
                if let kw = NSApplication.shared.keyWindow {
                    if let fr = kw.firstResponder, fr.tryToPerform(act, with: self) { return true }
                    if kw.tryToPerform(act, with: self) { return true }
                }
                if let mw = NSApplication.shared.mainWindow, mw !== NSApplication.shared.keyWindow {
                    if mw.tryToPerform(act, with: self) { return true }
                }
                return NSApplication.shared.tryToPerform(act, with: self)
            }
        }
        return false
    }

    open func performClick(_ sender: Any? = nil) {
        _ = sendAction(action, to: target)
    }
}

public final class NSButton: NSControl {
    private var box: _CallbackBox?

    public convenience init(title: String, target: AnyObject? = nil, action: Selector? = nil) {
        let _ = NSApplication.shared
        weak var weakSelf: NSButton? = nil
        let b = _CallbackBox {
            _ = weakSelf?.performClick(nil)
        }
        _retainedAppKitBoxes.append(b)
        let ptr = Unmanaged.passUnretained(b).toOpaque()
        let h = title.withCString { mac_button_create($0, 0, _cAppKitCallback, ptr) }
        self.init(handle: h!)
        weakSelf = self
        self.box = b
        self.target = target
        self.action = action
    }

    public convenience init(checkboxWithTitle title: String, target: AnyObject? = nil, action: Selector? = nil) {
        let h = title.withCString { mac_checkbox_create($0, 0, nil, nil) }
        self.init(handle: h!)
        self.target = target
        self.action = action
    }

    public convenience init(radioButtonWithTitle title: String, target: AnyObject? = nil, action: Selector? = nil) {
        let h = title.withCString { mac_radio_create($0, 0, nil, nil) }
        self.init(handle: h!)
        self.target = target
        self.action = action
    }

    public convenience init(title: String, primary: Bool = false, onClick: @escaping () -> Void) {
        let b = _CallbackBox(onClick)
        _retainedAppKitBoxes.append(b)
        let ptr = Unmanaged.passUnretained(b).toOpaque()
        let h = title.withCString { mac_button_create($0, primary ? 1 : 0, _cAppKitCallback, ptr) }
        self.init(handle: h!)
        self.box = b
    }

    public static func checkbox(title: String, checked: Bool = false) -> NSView {
        let h = title.withCString { mac_checkbox_create($0, checked ? 1 : 0, nil, nil) }
        return NSView(handle: h!)
    }

    public static func radio(title: String, checked: Bool = false) -> NSView {
        let h = title.withCString { mac_radio_create($0, checked ? 1 : 0, nil, nil) }
        return NSView(handle: h!)
    }
}

public final class NSSegmentedControl: NSView {
    public enum TrackingMode { case selectOne, selectAny, momentary }

    public convenience init(labels: [String], trackingMode: TrackingMode = .selectOne, target: AnyObject? = nil, action: Selector? = nil) {
        _ = trackingMode; _ = target; _ = action
        let cStrings: [UnsafeMutablePointer<CChar>?] = labels.map { strdup($0) }
        var constPtrs: [UnsafePointer<CChar>?] = cStrings.map { UnsafePointer($0) }
        let h = constPtrs.withUnsafeMutableBufferPointer { buf -> MacViewHandle? in
            mac_segmented_create(buf.baseAddress, Int32(buf.count), 0, 0, nil, nil)
        }
        for p in cStrings { free(p) }
        self.init(handle: h!)
    }
}

public final class NSOutlineView: NSView {
    public convenience init(items: [String] = []) {
        let cStrings: [UnsafeMutablePointer<CChar>?] = items.map { strdup($0) }
        var constPtrs: [UnsafePointer<CChar>?] = cStrings.map { UnsafePointer($0) }
        let h = constPtrs.withUnsafeMutableBufferPointer { buf -> MacViewHandle? in
            mac_outline_create(buf.baseAddress, Int32(buf.count), nil, nil)
        }
        for p in cStrings { free(p) }
        self.init(handle: h!)
    }

    public func addItem(_ text: String) {
        text.withCString { _ = mac_outline_add_item(handle, $0) }
    }
}

public struct NSUserInterfaceItemIdentifier: ExpressibleByStringLiteral, Sendable {
    public let rawValue: String
    public init(_ rawValue: String) { self.rawValue = rawValue }
    public init(stringLiteral value: String) { self.rawValue = value }
}

public final class NSTableColumn {
    public let identifier: NSUserInterfaceItemIdentifier
    public var title: String
    public init(identifier: NSUserInterfaceItemIdentifier) {
        self.identifier = identifier
        self.title = identifier.rawValue
    }
}

public final class NSTableView: NSView {
    private var colTitles: [String] = []

    public convenience init(columns: [String] = []) {
        let cStrings: [UnsafeMutablePointer<CChar>?] = columns.map { strdup($0) }
        var constPtrs: [UnsafePointer<CChar>?] = cStrings.map { UnsafePointer($0) }
        let h = constPtrs.withUnsafeMutableBufferPointer { buf -> MacViewHandle? in
            mac_table_create(buf.baseAddress, Int32(buf.count))
        }
        for p in cStrings { free(p) }
        self.init(handle: h!)
        self.colTitles = columns
    }

    public func addTableColumn(_ column: NSTableColumn) {
        colTitles.append(column.title)
        column.title.withCString { mac_table_add_column(handle, $0) }
    }

    public func addRow(_ cells: [String]) {
        let cStrings: [UnsafeMutablePointer<CChar>?] = cells.map { strdup($0) }
        var constPtrs: [UnsafePointer<CChar>?] = cStrings.map { UnsafePointer($0) }
        constPtrs.withUnsafeMutableBufferPointer { buf in
            mac_table_add_row(handle, buf.baseAddress, Int32(buf.count))
        }
        for p in cStrings { free(p) }
    }
}

public final class NSImageView: NSView {
    public var image: NSImage? {
        didSet {
            if let name = image?.name {
                handle = name.withCString { mac_image_sf_create($0, 64, 64, 0) }
            }
        }
    }
    public convenience init() {
        self.init(handle: "".withCString { mac_image_sf_create($0, 64, 64, 0) })
    }
}

public final class NSBox: NSView {
    public convenience init(title: String) {
        let h = title.withCString { mac_box_create($0, 0) }
        self.init(handle: h!)
    }
    public override func addSubview(_ view: NSView) {
        subviews.append(view)
        mac_box_add_view(handle, view.handle)
    }
}

public final class NSTabView: NSView {
    public convenience init() {
        self.init(handle: mac_tabview_create())
    }
    public func addTab(_ title: String, view: NSView) {
        title.withCString { mac_tabview_add_tab(handle, $0, view.handle) }
    }
}

open class NSWindow: NSResponder {
    public let handle: MacWindowHandle
    public var contentView: NSView? {
        didSet {
            if let v = contentView {
                mac_window_set_content(handle, v.handle)
            }
        }
    }
    public var title: String = "Window" {
        didSet {
            title.withCString { mac_window_set_title(handle, $0) }
        }
    }
    public enum ToolbarStyle: Int32, Sendable {
        case automatic = 0
        case expanded = 1
        case preference = 2
        case unified = 3
        case unifiedCompact = 4
    }

    public var titlebarAppearsTransparent: Bool = false
    public var toolbarStyle: ToolbarStyle = .automatic {
        didSet {
            toolbar?._attach(to: handle, expanded: toolbarStyle == .expanded)
        }
    }
    public var toolbar: NSToolbar? {
        didSet {
            if let tb = toolbar {
                tb._attach(to: handle, expanded: toolbarStyle == .expanded)
            } else {
                mac_window_set_toolbar(handle, nil)
            }
        }
    }

    public init(contentRect: NSRect, styleMask: NSWindowStyleMask, backing: NSBackingStoreType, defer flag: Bool) {
        _ = styleMask; _ = backing; _ = flag
        let _ = NSApplication.shared
        self.handle = "Window".withCString { mac_window_create($0, Int32(contentRect.width), Int32(contentRect.height), 0) }
        super.init()
        let root = NSView()
        self.contentView = root
        mac_window_set_content(handle, root.handle)
    }

    public weak var firstResponder: NSResponder? = nil

    public func makeKeyAndOrderFront(_ sender: AnyObject?) {
        _ = sender
        NSApplication.shared.keyWindow = self
        if let panel = self as? NSPanel, panel.becomesKeyOnlyIfNeeded {
            // Utility/floating panel takes key without stealing mainWindow
        } else {
            NSApplication.shared.mainWindow = self
        }
        mac_window_show(handle)
    }

    @discardableResult
    public func savePNG(to path: String) -> Bool {
        path.withCString { mac_window_save_png(handle, $0) == 1 }
    }
}

open class NSWindowController {
    public var window: NSWindow?
    public init(window: NSWindow?) {
        self.window = window
    }
    open func showWindow(_ sender: AnyObject?) {
        window?.makeKeyAndOrderFront(sender)
    }
}

public final class NSMenuItem {
    public let title: String
    public let keyEquivalent: String
    public var submenu: NSMenu?
    public var isEnabled: Bool = true
    public let action: (() -> Void)?

    public init(title: String, keyEquivalent: String = "", action: (() -> Void)? = nil) {
        self.title = title
        self.keyEquivalent = keyEquivalent
        self.action = action
    }

    public static func separator() -> NSMenuItem {
        NSMenuItem(title: "-", keyEquivalent: "", action: nil)
    }
}

public final class NSMenu {
    public let title: String
    public private(set) var items: [NSMenuItem] = []

    public init(title: String = "Menu") {
        self.title = title
    }

    public func addItem(_ item: NSMenuItem) {
        items.append(item)
    }
}

public final class NSApplication: NSResponder {
    public struct ModalResponse: RawRepresentable, Equatable, Hashable {
        public let rawValue: Int
        public init(rawValue: Int) { self.rawValue = rawValue }
        public static let ok = ModalResponse(rawValue: 1)
        public static let cancel = ModalResponse(rawValue: 0)
        public static let alertFirstButtonReturn = ModalResponse(rawValue: 1000)
        public static let alertSecondButtonReturn = ModalResponse(rawValue: 1001)
        public static let alertThirdButtonReturn = ModalResponse(rawValue: 1002)
    }
    public static let shared = NSApplication()
    public weak var keyWindow: NSWindow? = nil
    public weak var mainWindow: NSWindow? = nil
    private var appHandle: MacAppHandle?
    public var mainMenu: NSMenu? {
        didSet {
            if let app = appHandle, let menu = mainMenu {
                mac_app_set_main_menu(app, _buildMenuHandle(menu))
            }
        }
    }

    private override init() {
        super.init()
        var argv0 = strdup("AppKitSwiftApp")
        self.appHandle = mac_app_init(1, &argv0)
        free(argv0)
        if let app = self.appHandle {
            mac_app_set_idle_tick(app, _pumpAppKitRunLoop, nil)
        }
    }

    public func run() {
        if let app = appHandle {
            _ = mac_app_run(app)
        }
    }

    public func terminate() {
        if let app = appHandle {
            mac_app_quit(app)
        }
    }
}

public let NSApp = NSApplication.shared

private final class _CallbackBox {
    let fn: () -> Void
    init(_ fn: @escaping () -> Void) { self.fn = fn }
}

private var _retainedAppKitBoxes: [_CallbackBox] = []

private func _pumpAppKitRunLoop(_ ud: UnsafeMutableRawPointer?) {
    _ = ud
    _ = RunLoop.main.run(mode: .default, before: Date())
}

private func _cAppKitCallback(_ ud: UnsafeMutableRawPointer?) {
    guard let ptr = ud else { return }
    Unmanaged<_CallbackBox>.fromOpaque(ptr).takeUnretainedValue().fn()
}

private func _buildMenuHandle(_ menu: NSMenu) -> MacMenuHandle? {
    let h = menu.title.withCString { mac_menu_create($0) }
    for item in menu.items {
        if item.title == "-" {
            mac_menu_add_separator(h)
        } else if let sub = item.submenu {
            mac_menu_add_submenu(h, _buildMenuHandle(sub))
        } else if let fn = item.action {
            let box = _CallbackBox(fn)
            _retainedAppKitBoxes.append(box)
            let ptr = Unmanaged.passUnretained(box).toOpaque()
            item.title.withCString { tc in
                item.keyEquivalent.withCString { kc in
                    mac_menu_add_item(h, tc, kc, _cAppKitCallback, ptr)
                }
            }
        } else {
            item.title.withCString { tc in
                item.keyEquivalent.withCString { kc in
                    mac_menu_add_item(h, tc, kc, nil, nil)
                }
            }
        }
    }
    return h
}

open class NSSavePanel {
    open var title: String = "Save"
    open var nameFieldStringValue: String = ""
    open var directoryURL: URL?
    open var url: URL?

    public init() {}

    open func runModal() -> NSApplication.ModalResponse {
        var buf = [CChar](repeating: 0, count: 4096)
        let defPath = directoryURL?.appendingPathComponent(nameFieldStringValue).path ?? nameFieldStringValue
        let ok = title.withCString { tp in
            defPath.withCString { dp in
                mac_save_panel_run(nil, tp, dp, &buf, Int32(buf.count))
            }
        }
        if ok == 1 {
            url = URL(fileURLWithPath: String(cString: buf))
            return .ok
        }
        return .cancel
    }
}

public final class NSOpenPanel: NSSavePanel {
    public var canChooseFiles: Bool = true
    public var canChooseDirectories: Bool = false
    public var allowsMultipleSelection: Bool = false
    public var urls: [URL] = []

    public override init() {
        super.init()
        self.title = "Open"
    }

    public override func runModal() -> NSApplication.ModalResponse {
        var buf = [CChar](repeating: 0, count: 16384)
        let ok = title.withCString { tp in
            mac_open_panel_run(nil, tp, canChooseFiles ? 1 : 0, canChooseDirectories ? 1 : 0, allowsMultipleSelection ? 1 : 0, &buf, Int32(buf.count))
        }
        if ok == 1 {
            let raw = String(cString: buf)
            let paths = raw.split(separator: "\n").map { URL(fileURLWithPath: String($0)) }
            self.urls = paths
            self.url = paths.first
            return .ok
        }
        self.urls = []
        self.url = nil
        return .cancel
    }
}

public final class NSAlert {
    public enum Style: Int32 {
        case warning = 0
        case informational = 1
        case critical = 2
    }
    public var messageText: String = ""
    public var informativeText: String = ""
    public var alertStyle: Style = .warning
    private var buttonTitles: [String] = []
    public private(set) var buttons: [NSButton] = []

    public init() {}

    @discardableResult
    public func addButton(withTitle title: String) -> NSButton {
        buttonTitles.append(title)
        let btn = NSButton(title: title)
        buttons.append(btn)
        return btn
    }

    @discardableResult
    public func runModal() -> NSApplication.ModalResponse {
        let b1 = buttonTitles.count > 0 ? buttonTitles[0] : "OK"
        let b2 = buttonTitles.count > 1 ? buttonTitles[1] : ""
        let b3 = buttonTitles.count > 2 ? buttonTitles[2] : ""
        let rc = messageText.withCString { mp in
            informativeText.withCString { ip in
                b1.withCString { p1 in
                    b2.withCString { p2 in
                        b3.withCString { p3 in
                            mac_alert_run(nil, mp, ip, alertStyle.rawValue, p1, p2, p3)
                        }
                    }
                }
            }
        }
        return NSApplication.ModalResponse(rawValue: Int(rc))
    }
}

// MARK: - NSToolbar

public struct NSToolbarItemIdentifier: Hashable, RawRepresentable, ExpressibleByStringLiteral, Sendable {
    public let rawValue: String
    public init(rawValue: String) { self.rawValue = rawValue }
    public init(_ rawValue: String) { self.rawValue = rawValue }
    public init(stringLiteral value: String) { self.rawValue = value }

    public static let space = NSToolbarItemIdentifier("NSToolbarSpaceItem")
    public static let flexibleSpace = NSToolbarItemIdentifier("NSToolbarFlexibleSpaceItem")
    public static let separator = NSToolbarItemIdentifier("NSToolbarSeparatorItem")
}

private final class _ToolbarCallbackBox {
    let fn: () -> Void
    init(_ fn: @escaping () -> Void) { self.fn = fn }
}

private func _toolbarCallbackTrampoline(_ ud: UnsafeMutableRawPointer?) {
    guard let ud = ud else { return }
    Unmanaged<_ToolbarCallbackBox>.fromOpaque(ud).takeUnretainedValue().fn()
}

public final class NSToolbarItem {
    public let itemIdentifier: NSToolbarItemIdentifier
    public var label: String = ""
    public var paletteLabel: String = ""
    public var toolTip: String? = nil
    public var symbolName: String? = nil
    public var isEnabled: Bool = true
    public var view: NSView? = nil
    public var onAction: (() -> Void)? = nil

    public init(itemIdentifier: NSToolbarItemIdentifier) {
        self.itemIdentifier = itemIdentifier
    }
}

public protocol NSToolbarDelegate: AnyObject {
    func toolbarAllowedItemIdentifiers(_ toolbar: NSToolbar) -> [NSToolbarItemIdentifier]
    func toolbarDefaultItemIdentifiers(_ toolbar: NSToolbar) -> [NSToolbarItemIdentifier]
    func toolbar(_ toolbar: NSToolbar, itemForItemIdentifier itemIdentifier: NSToolbarItemIdentifier, willBeInsertedIntoToolbar flag: Bool) -> NSToolbarItem?
}

public final class NSToolbar {
    public enum DisplayMode: Int, Sendable {
        case `default` = 0
        case iconAndLabel = 1
        case iconOnly = 2
        case labelOnly = 3
    }

    public let identifier: String
    public weak var delegate: NSToolbarDelegate?
    public var displayMode: DisplayMode = .iconAndLabel
    public var allowsUserCustomization: Bool = false
    public private(set) var items: [NSToolbarItem] = []
    private var retainedBoxes: [_ToolbarCallbackBox] = []
    private weak var attachedWindowHandle: AnyObject?

    public init(identifier: String) {
        self.identifier = identifier
    }

    public func insertItem(withItemIdentifier itemIdentifier: NSToolbarItemIdentifier, at index: Int) {
        let item: NSToolbarItem
        if let d = delegate, let built = d.toolbar(self, itemForItemIdentifier: itemIdentifier, willBeInsertedIntoToolbar: true) {
            item = built
        } else {
            item = NSToolbarItem(itemIdentifier: itemIdentifier)
            item.label = itemIdentifier.rawValue
        }
        let clamped = max(0, min(index, items.count))
        items.insert(item, at: clamped)
    }

    public func removeItem(at index: Int) {
        guard index >= 0 && index < items.count else { return }
        items.remove(at: index)
    }

    fileprivate func _attach(to windowHandle: MacWindowHandle, expanded: Bool = false) {
        if items.isEmpty, let d = delegate {
            for ident in d.toolbarDefaultItemIdentifiers(self) {
                if let built = d.toolbar(self, itemForItemIdentifier: ident, willBeInsertedIntoToolbar: true) {
                    items.append(built)
                } else if ident == .flexibleSpace || ident == .separator || ident == .space {
                    items.append(NSToolbarItem(itemIdentifier: ident))
                }
            }
        }
        // Keep previously attached callback boxes alive until NSToolbar deallocates (avoids dangling ptr during QToolBar deleteLater)
        guard let tb = identifier.withCString({ mac_toolbar_create($0) }) else { return }
        mac_toolbar_set_display_mode(tb, Int32(displayMode.rawValue))
        for item in items {
            if item.itemIdentifier == .flexibleSpace || item.itemIdentifier == .space {
                mac_toolbar_add_flexible_space(tb)
            } else if item.itemIdentifier == .separator {
                mac_toolbar_add_separator(tb)
            } else if let customView = item.view {
                item.itemIdentifier.rawValue.withCString { idPtr in
                    mac_toolbar_add_view_item(tb, idPtr, customView.handle)
                    mac_toolbar_set_item_enabled(tb, idPtr, item.isEnabled ? 1 : 0)
                    if let tip = item.toolTip {
                        tip.withCString { mac_toolbar_set_item_tooltip(tb, idPtr, $0) }
                    }
                }
            } else {
                var ptr: UnsafeMutableRawPointer? = nil
                if let action = item.onAction {
                    let box = _ToolbarCallbackBox(action)
                    retainedBoxes.append(box)
                    ptr = Unmanaged.passUnretained(box).toOpaque()
                }
                let sym = item.symbolName ?? ""
                item.itemIdentifier.rawValue.withCString { idPtr in
                    item.label.withCString { lblPtr in
                        sym.withCString { symPtr in
                            if ptr != nil {
                                mac_toolbar_add_item(tb, idPtr, lblPtr, symPtr, _toolbarCallbackTrampoline, ptr)
                            } else {
                                mac_toolbar_add_item(tb, idPtr, lblPtr, symPtr, nil, nil)
                            }
                        }
                    }
                    mac_toolbar_set_item_enabled(tb, idPtr, item.isEnabled ? 1 : 0)
                    if let tip = item.toolTip {
                        tip.withCString { mac_toolbar_set_item_tooltip(tb, idPtr, $0) }
                    }
                }
            }
        }
        mac_window_set_toolbar_style(windowHandle, tb, expanded ? 1 : 0)
    }
}

// MARK: - NSBezierPath

public final class NSBezierPath {
    public enum WindingRule: Int32, Sendable {
        case nonZero = 0
        case evenOdd = 1
    }

    public let handle: MacBezierPathHandle
    public var lineWidth: CGFloat = 1.0
    public var windingRule: WindingRule = .nonZero {
        didSet {
            mac_bezier_set_winding_rule(handle, windingRule.rawValue)
        }
    }

    public init() {
        self.handle = mac_bezier_create()
    }

    public convenience init(rect: NSRect) {
        self.init()
        appendRect(rect)
    }

    public convenience init(ovalIn rect: NSRect) {
        self.init()
        appendOval(in: rect)
    }

    public convenience init(roundedRect rect: NSRect, xRadius: CGFloat, yRadius: CGFloat) {
        self.init()
        appendRoundedRect(rect, xRadius: xRadius, yRadius: yRadius)
    }

    deinit {
        mac_bezier_destroy(handle)
    }

    public func move(to point: NSPoint) {
        mac_bezier_move_to(handle, point.x, point.y)
    }

    public func line(to point: NSPoint) {
        mac_bezier_line_to(handle, point.x, point.y)
    }

    public func curve(to endPoint: NSPoint, controlPoint1: NSPoint, controlPoint2: NSPoint) {
        mac_bezier_curve_to(handle, controlPoint1.x, controlPoint1.y, controlPoint2.x, controlPoint2.y, endPoint.x, endPoint.y)
    }

    public func quadCurve(to endPoint: NSPoint, controlPoint: NSPoint) {
        mac_bezier_quad_to(handle, controlPoint.x, controlPoint.y, endPoint.x, endPoint.y)
    }

    public func close() {
        mac_bezier_close(handle)
    }

    public func appendRect(_ rect: NSRect) {
        mac_bezier_append_rect(handle, rect.x, rect.y, rect.width, rect.height)
    }

    public func appendOval(in rect: NSRect) {
        mac_bezier_append_oval(handle, rect.x, rect.y, rect.width, rect.height)
    }

    public func appendRoundedRect(_ rect: NSRect, xRadius: CGFloat, yRadius: CGFloat) {
        mac_bezier_append_rounded_rect(handle, rect.x, rect.y, rect.width, rect.height, xRadius, yRadius)
    }

    public func append(_ path: NSBezierPath) {
        mac_bezier_append_path(handle, path.handle)
    }

    public func appendArc(withCenter center: NSPoint, radius: CGFloat, startAngle: CGFloat, endAngle: CGFloat, clockwise: Bool = false) {
        mac_bezier_append_arc(handle, center.x, center.y, radius, startAngle, endAngle, clockwise ? 1 : 0)
    }

    public func removeAllPoints() {
        mac_bezier_remove_all_points(handle)
    }

    public var isEmpty: Bool {
        mac_bezier_is_empty(handle) == 1
    }

    public var currentPoint: NSPoint {
        var x = 0.0, y = 0.0
        mac_bezier_current_point(handle, &x, &y)
        return NSPoint(x: x, y: y)
    }

    public func contains(_ point: NSPoint) -> Bool {
        mac_bezier_contains(handle, point.x, point.y) == 1
    }

    public var bounds: NSRect {
        var x = 0.0, y = 0.0, w = 0.0, h = 0.0
        mac_bezier_bounds(handle, &x, &y, &w, &h)
        return NSRect(x: x, y: y, width: w, height: h)
    }

    public var elementCount: Int {
        Int(mac_bezier_element_count(handle))
    }
}

// MARK: - Legacy Cocoa Controls (NSPanel, NSCell, NSMatrix, NSForm)

open class NSPanel: NSWindow {
    public var isFloatingPanel: Bool = true
    public var becomesKeyOnlyIfNeeded: Bool = false
    public var worksWhenModal: Bool = true
}

open class NSCell: NSObject {
    public var title: String = ""
    public var stringValue: String = ""
    public var state: Int = 0

    public init(textCell string: String = "") {
        self.title = string
        self.stringValue = string
        super.init()
    }
}

open class NSMatrix: NSView {
    public let numberOfRows: Int
    public let numberOfColumns: Int
    public private(set) var cells: [NSCell] = []
    public private(set) var selectedRow: Int = 0
    public private(set) var selectedColumn: Int = 0

    public init(frame: NSRect, mode: Int = 0, numberOfRows rows: Int, numberOfColumns cols: Int) {
        _ = mode
        self.numberOfRows = max(1, rows)
        self.numberOfColumns = max(1, cols)
        let vstack = mac_stack_create(1, 6)!
        super.init(handle: vstack)
        self.frame = frame
        for r in 0..<self.numberOfRows {
            let hstack = mac_stack_create(0, 8)!
            for c in 0..<self.numberOfColumns {
                let cell = NSCell(textCell: "Cell \(r),\(c)")
                cells.append(cell)
                let btn = NSButton(title: cell.title, target: nil, action: nil)
                mac_stack_add_view(hstack, btn.handle, 0, 1)
            }
            mac_stack_add_view(vstack, hstack, 0, 1)
        }
    }

    public func cell(atRow row: Int, column col: Int) -> NSCell? {
        let idx = row * numberOfColumns + col
        guard row >= 0 && row < numberOfRows && col >= 0 && col < numberOfColumns && idx < cells.count else { return nil }
        return cells[idx]
    }
}

open class NSForm: NSView {
    public private(set) var entries: [(label: String, cell: NSCell, field: NSTextField)] = []
    private let vstack: MacViewHandle

    public init(frame: NSRect) {
        self.vstack = mac_stack_create(1, 6)!
        super.init(handle: self.vstack)
        self.frame = frame
    }

    @discardableResult
    public func addEntry(_ title: String) -> NSCell {
        let rowStack = mac_stack_create(0, 8)!
        let lbl = NSTextField(labelWithString: title)
        let fld = NSTextField(string: "")
        let cell = NSCell(textCell: title)
        mac_stack_add_view(rowStack, lbl.handle, 0, 1)
        mac_stack_add_view(rowStack, fld.handle, 1, 1)
        mac_stack_add_view(vstack, rowStack, 0, 1)
        entries.append((label: title, cell: cell, field: fld))
        return cell
    }

    public func setEntryWidth(_ width: CGFloat) {
        mac_view_set_frame_size(vstack, Int32(width), Int32(max(40, entries.count * 32)))
    }
}
