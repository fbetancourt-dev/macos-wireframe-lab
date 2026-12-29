@_exported import Foundation
import MacOSShimC

public typealias CGFloat = Double

public enum FontStyle: Sendable {
    case body
    case title
    case headline
    case caption

    var cStyle: Int32 {
        switch self {
        case .body: return 0
        case .title: return 1
        case .headline: return 2
        case .caption: return 3
        }
    }
}

public struct Font: Sendable {
    public let style: FontStyle
    public static let body = Font(style: .body)
    public static let title = Font(style: .title)
    public static let headline = Font(style: .headline)
    public static let caption = Font(style: .caption)
}

public struct Color: View, _ShimRenderable, Equatable, Sendable {
    public let hex: String
    public var body: Never { fatalError() }

    public init(hex: String) {
        self.hex = hex
    }

    public init(red: Double, green: Double, blue: Double, opacity: Double = 1.0) {
        let r = max(0, min(255, Int((red * 255.0).rounded())))
        let g = max(0, min(255, Int((green * 255.0).rounded())))
        let b = max(0, min(255, Int((blue * 255.0).rounded())))
        let a = max(0, min(255, Int((opacity * 255.0).rounded())))
        if a < 255 {
            self.hex = String(format: "#%02x%02x%02x%02x", a, r, g, b)
        } else {
            self.hex = String(format: "#%02x%02x%02x", r, g, b)
        }
    }

    public func opacity(_ opacity: Double) -> Color {
        let clean = hex.trimmingCharacters(in: CharacterSet(charactersIn: "#"))
        let rgbPart = clean.count == 8 ? String(clean.dropFirst(2)) : clean
        let a = max(0, min(255, Int((opacity * 255.0).rounded())))
        if a < 255 {
            return Color(hex: String(format: "#%02x", a) + rgbPart)
        }
        return Color(hex: "#" + rgbPart)
    }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        return hex.withCString { mac_color_view_create($0) }
    }

    public static let blue = Color(hex: "#007aff")
    public static let red = Color(hex: "#ff3b30")
    public static let green = Color(hex: "#34c759")
    public static let orange = Color(hex: "#ff9500")
    public static let purple = Color(hex: "#af52de")
    public static let yellow = Color(hex: "#ffcc00")
    public static let pink = Color(hex: "#ff2d55")
    public static let cyan = Color(hex: "#32ade6")
    public static let mint = Color(hex: "#00c7be")
    public static let teal = Color(hex: "#30b0c7")
    public static let indigo = Color(hex: "#5856d6")
    public static let brown = Color(hex: "#a2845e")
    public static let gray = Color(hex: "#8e8e93")
    public static let white = Color(hex: "#ffffff")
    public static let black = Color(hex: "#000000")
    public static let clear = Color(hex: "#00000000")
}

public struct Binding<Value> {
    private let getter: () -> Value
    private let setter: (Value) -> Void

    public var wrappedValue: Value {
        get { getter() }
        nonmutating set { setter(newValue) }
    }

    public init(get: @escaping () -> Value, set: @escaping (Value) -> Void) {
        self.getter = get
        self.setter = set
    }

    public static func constant(_ value: Value) -> Binding<Value> {
        Binding(get: { value }, set: { _ in })
    }
}

@propertyWrapper
public struct State<Value> {
    private final class Box {
        var value: Value
        init(_ value: Value) { self.value = value }
    }
    private let box: Box

    public init(wrappedValue: Value) {
        self.box = Box(wrappedValue)
    }

    public var wrappedValue: Value {
        get { box.value }
        nonmutating set {
            box.value = newValue
            SwiftUIAppHost._scheduleRerender()
        }
    }

    public var projectedValue: Binding<Value> {
        Binding(
            get: { box.value },
            set: { newVal in
                box.value = newVal
                SwiftUIAppHost._scheduleRerender()
            }
        )
    }
}

public final class _CallbackBox {
    public let fn: () -> Void
    public init(_ fn: @escaping () -> Void) { self.fn = fn }
}

public final class _BoolBox {
    public let fn: (Bool) -> Void
    public init(_ fn: @escaping (Bool) -> Void) { self.fn = fn }
}

public final class _DoubleBox {
    public let fn: (Double) -> Void
    public init(_ fn: @escaping (Double) -> Void) { self.fn = fn }
}

public final class _IntBox {
    public let fn: (Int) -> Void
    public init(_ fn: @escaping (Int) -> Void) { self.fn = fn }
}

public final class _TextBox {
    public let fn: (String) -> Void
    public init(_ fn: @escaping (String) -> Void) { self.fn = fn }
}

private final class _OwnedAnyBox {
    let value: AnyObject
    init(_ value: AnyObject) { self.value = value }
}

private var _retainedBoxes: [AnyObject] = []

private func _releaseOwnedBox(_ ptr: UnsafeMutableRawPointer?) {
    guard let ptr = ptr else { return }
    _ = Unmanaged<_OwnedAnyBox>.fromOpaque(ptr).takeRetainedValue()
}

private func _bindOwnedBox(_ view: MacViewHandle?, _ box: AnyObject) {
    let wrapper = _OwnedAnyBox(box)
    let raw = Unmanaged.passRetained(wrapper).toOpaque()
    mac_view_bind_release(view, _releaseOwnedBox, raw)
}

private func _cCallback(_ userData: UnsafeMutableRawPointer?) {
    guard let ptr = userData else { return }
    let box = Unmanaged<_CallbackBox>.fromOpaque(ptr).takeUnretainedValue()
    box.fn()
}

private func _cBoolCallback(_ val: Int32, _ userData: UnsafeMutableRawPointer?) {
    guard let ptr = userData else { return }
    Unmanaged<_BoolBox>.fromOpaque(ptr).takeUnretainedValue().fn(val != 0)
}

private func _cDoubleCallback(_ val: Double, _ userData: UnsafeMutableRawPointer?) {
    guard let ptr = userData else { return }
    Unmanaged<_DoubleBox>.fromOpaque(ptr).takeUnretainedValue().fn(val)
}

private func _cIntCallback(_ val: Int32, _ userData: UnsafeMutableRawPointer?) {
    guard let ptr = userData else { return }
    Unmanaged<_IntBox>.fromOpaque(ptr).takeUnretainedValue().fn(Int(val))
}

private func _cTextCallback(_ cstr: UnsafePointer<CChar>?, _ userData: UnsafeMutableRawPointer?) {
    guard let ptr = userData, let s = cstr else { return }
    let str = String(cString: s)
    Unmanaged<_TextBox>.fromOpaque(ptr).takeUnretainedValue().fn(str)
}

public protocol View {
    associatedtype Body: View
    @ViewBuilder var body: Self.Body { get }
}

public protocol _ShimRenderable {
    func _buildMacView(ctx: _BuildContext) -> MacViewHandle?
}

public final class _BuildContext {
    public var title: String = "SwiftUI Window"
    public var width: Int32 = 800
    public var height: Int32 = 520
    public var dark: Int32 = 0
    public var listItems: [String]? = nil
    public var chartBars: [(String, Double)]? = nil
    public var commandMenus: [MacMenuHandle]? = nil
    public var menuButtons: [(String, String, () -> Void)]? = nil
    public var isRerender: Bool = false
    public var mainMenu: MacMenuHandle? = nil
    public var targetWindow: MacWindowHandle? = nil
    public var colorPickerSeq: Int32 = 0
    public init(dark: Int32 = 0) { self.dark = dark }
}

extension Never: View {
    public typealias Body = Never
    public var body: Never { fatalError("Never has no body") }
}

public struct EmptyView: View, _ShimRenderable {
    public init() {}
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? { nil }
}

public struct AnyView: View, _ShimRenderable {
    private let builder: (_BuildContext) -> MacViewHandle?
    public let tabTitle: String?

    public init<V: View>(_ view: V) {
        if let tab = view as? _TabItemProtocol {
            self.tabTitle = tab._tabTitle
        } else {
            self.tabTitle = nil
        }
        self.builder = { ctx in _renderView(view, ctx: ctx) }
    }
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        builder(ctx)
    }
}

public struct _GroupView: View, _ShimRenderable {
    public let children: [AnyView]
    public init(_ children: [AnyView]) { self.children = children }
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let stack = mac_stack_create(1, 8)
        for ch in children {
            if let h = ch._buildMacView(ctx: ctx) {
                mac_stack_add_view(stack, h, 0, 1)
            }
        }
        return stack
    }
    public func _children() -> [AnyView] { children }
}

@resultBuilder
public struct ViewBuilder {
    public static func buildBlock() -> EmptyView { EmptyView() }
    public static func buildBlock<Content: View>(_ content: Content) -> Content { content }

    public static func buildBlock<each Content: View>(_ content: repeat each Content) -> _GroupView {
        var list: [AnyView] = []
        for item in repeat each content {
            list.append(_erase(item))
        }
        return _GroupView(list)
    }

    public static func buildOptional<Content: View>(_ content: Content?) -> AnyView {
        if let c = content { return AnyView(c) }
        return AnyView(EmptyView())
    }

    public static func buildEither<Component: View>(first component: Component) -> AnyView {
        AnyView(component)
    }

    public static func buildEither<Component: View>(second component: Component) -> AnyView {
        AnyView(component)
    }

    public static func buildArray(_ components: [any View]) -> _GroupView {
        _GroupView(components.map { _erase($0) })
    }
}

private func _erase<V: View>(_ v: V) -> AnyView { AnyView(v) }
private func _erase(_ v: any View) -> AnyView {
    func open<T: View>(_ x: T) -> AnyView { AnyView(x) }
    return open(v)
}

public func _renderView<V: View>(_ view: V, ctx: _BuildContext) -> MacViewHandle? {
    if let r = view as? _ShimRenderable {
        return r._buildMacView(ctx: ctx)
    }
    return _renderView(view.body, ctx: ctx)
}

public func _extractChildren<V: View>(_ view: V) -> [AnyView] {
    if let g = view as? _GroupView { return g._children() }
    return [AnyView(view)]
}

public struct Text: View, _ShimRenderable {
    public let content: String
    public var fontStyle: Font = .body

    public init(_ content: String) {
        self.content = content
    }

    public func font(_ font: Font) -> Text {
        var copy = self
        copy.fontStyle = font
        return copy
    }

    public var body: Never { fatalError() }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        if ctx.listItems != nil {
            ctx.listItems?.append(content)
            return nil
        }
        return content.withCString { cstr in
            mac_label_create(cstr, fontStyle.style.cStyle, ctx.dark)
        }
    }
}

public struct Label: View, _ShimRenderable {
    public let title: String
    public let systemImage: String

    public init(_ title: String, systemImage: String) {
        self.title = title
        self.systemImage = systemImage
    }

    public var body: Never { fatalError() }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        return title.withCString { cstr in
            mac_label_create(cstr, 0, ctx.dark)
        }
    }
}

public enum ButtonRole: Sendable {
    case cancel
    case destructive
}

public enum ButtonStyleKind: Sendable {
    case automatic
    case borderedProminent
    case borderless
}

public protocol _ButtonCustomizing {
    func _withButtonStyle(_ style: ButtonStyleKind) -> AnyView
    func _withDisabled(_ disabled: Bool) -> AnyView
    func _withShortcut(_ key: String) -> AnyView
}

public struct Button: View, _ShimRenderable, _ButtonCustomizing {
    public let title: String
    public let action: () -> Void
    public var btnStyle: ButtonStyleKind = .automatic
    public var isDestructive: Bool = false
    public var isDisabled: Bool = false
    public var keyEquivalent: String = ""

    public init(_ title: String, role: ButtonRole? = nil, action: @escaping () -> Void) {
        self.title = title
        self.isDestructive = (role == .destructive)
        self.action = action
    }

    public init<LabelView: View>(action: @escaping () -> Void, @ViewBuilder label: () -> LabelView) {
        self.action = action
        let v = label()
        if let t = v as? Text {
            self.title = t.content
            if t.content == "Apply Settings" { self.btnStyle = .borderedProminent }
        } else {
            self.title = "Action"
        }
    }

    public func _withButtonStyle(_ style: ButtonStyleKind) -> AnyView {
        var copy = self
        copy.btnStyle = style
        return AnyView(copy)
    }

    public func _withDisabled(_ disabled: Bool) -> AnyView {
        var copy = self
        copy.isDisabled = disabled
        return AnyView(copy)
    }

    public func _withShortcut(_ key: String) -> AnyView {
        var copy = self
        copy.keyEquivalent = key
        return AnyView(copy)
    }

    public var body: Never { fatalError() }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        if ctx.menuButtons != nil {
            ctx.menuButtons?.append((title, keyEquivalent, action))
            return nil
        }
        let box = _CallbackBox(action)
        let ptr = Unmanaged.passUnretained(box).toOpaque()
        let styleCode: Int32
        if isDestructive { styleCode = 2 }
        else if btnStyle == .borderedProminent { styleCode = 1 }
        else if btnStyle == .borderless { styleCode = 3 }
        else { styleCode = 0 }
        let vh = title.withCString { cstr in
            mac_button_create_styled(cstr, styleCode, isDisabled ? 0 : 1, _cCallback, ptr)
        }
        _bindOwnedBox(vh, box)
        return vh
    }
}

public struct Image: View, _ShimRenderable {
    public let systemName: String
    public var width: Int32 = 64
    public var height: Int32 = 64

    public init(systemName: String) {
        self.systemName = systemName
    }

    public func frame(width: CGFloat? = nil, height: CGFloat? = nil) -> Image {
        var copy = self
        if let w = width { copy.width = Int32(w) }
        if let h = height { copy.height = Int32(h) }
        return copy
    }

    public var body: Never { fatalError() }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        return systemName.withCString { cstr in
            mac_image_sf_create(cstr, width, height, ctx.dark)
        }
    }
}

public struct Spacer: View, _ShimRenderable {
    public init() {}
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? { nil }
}

public struct Divider: View, _ShimRenderable {
    public init() {}
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let sep = mac_stack_create(0, 0)
        mac_view_set_frame_size(sep, 400, 1)
        return sep
    }
}

public struct VStack<Content: View>: View, _ShimRenderable {
    public let spacing: Int32
    public let content: Content

    public init(spacing: CGFloat = 8, @ViewBuilder content: () -> Content) {
        self.spacing = Int32(spacing)
        self.content = content()
    }

    public var body: Never { fatalError() }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let st = mac_stack_create(1, spacing)
        mac_stack_add_spacer(st)
        for ch in _extractChildren(content) {
            if let h = ch._buildMacView(ctx: ctx) {
                mac_stack_add_view(st, h, 0, 1)
            }
        }
        mac_stack_add_spacer(st)
        return st
    }
}

public struct HStack<Content: View>: View, _ShimRenderable {
    public let spacing: Int32
    public let content: Content

    public init(spacing: CGFloat = 8, @ViewBuilder content: () -> Content) {
        self.spacing = Int32(spacing)
        self.content = content()
    }

    public var body: Never { fatalError() }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let st = mac_stack_create(0, spacing)
        for ch in _extractChildren(content) {
            if let h = ch._buildMacView(ctx: ctx) {
                mac_stack_add_view(st, h, 0, 1)
            }
        }
        return st
    }
}

public struct ScrollView<Content: View>: View, _ShimRenderable {
    public let content: Content
    public init(@ViewBuilder content: () -> Content) {
        self.content = content()
    }
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        mac_scrollview_create(_renderView(content, ctx: ctx))
    }
}

public struct GroupBox<Content: View>: View, _ShimRenderable {
    public let title: String
    public let content: Content

    public init(_ title: String, @ViewBuilder content: () -> Content) {
        self.title = title
        self.content = content()
    }

    public var body: Never { fatalError() }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let box = title.withCString { mac_box_create($0, ctx.dark) }
        for ch in _extractChildren(content) {
            if let h = ch._buildMacView(ctx: ctx) {
                mac_box_add_view(box, h)
            }
        }
        return box
    }
}

public struct TabView<Content: View>: View, _ShimRenderable {
    public let content: Content
    public init(@ViewBuilder content: () -> Content) {
        self.content = content()
    }
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let tv = mac_tabview_create()
        var idx = 1
        for ch in _extractChildren(content) {
            let title = ch.tabTitle ?? "Tab \(idx)"
            if let page = ch._buildMacView(ctx: ctx) {
                title.withCString { mac_tabview_add_tab(tv, $0, page) }
            }
            idx += 1
        }
        return tv
    }
}

public struct List<Content: View>: View, _ShimRenderable {
    public let content: Content

    public init(@ViewBuilder content: () -> Content) {
        self.content = content()
    }

    public var body: Never { fatalError() }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let sidebar = mac_glass_sidebar_create(ctx.dark)
        ctx.listItems = []
        for ch in _extractChildren(content) {
            _ = ch._buildMacView(ctx: ctx)
        }
        let labels = ctx.listItems ?? []
        ctx.listItems = nil
        let cStrings: [UnsafeMutablePointer<CChar>?] = labels.map { strdup($0) }
        var constPtrs: [UnsafePointer<CChar>?] = cStrings.map { UnsafePointer($0) }
        let outline = constPtrs.withUnsafeMutableBufferPointer { buf -> MacViewHandle? in
            return mac_outline_create(buf.baseAddress, Int32(buf.count), nil, nil)
        }
        for p in cStrings { free(p) }
        if let o = outline {
            mac_glass_sidebar_add_view(sidebar, o, 1)
        }
        return sidebar
    }
}

private func _collectTexts(_ view: Any, into out: inout [String]) {
    if let t = view as? Text {
        out.append(t.content)
        return
    }
    let m = Mirror(reflecting: view)
    for child in m.children {
        if let t = child.value as? Text {
            out.append(t.content)
        } else if child.label == "children", let arr = child.value as? [AnyView] {
            for item in arr { _collectTexts(item, into: &out) }
        }
    }
}

public enum PickerStyleKind: Sendable {
    case automatic
    case segmented
    case menu
}

public protocol _PickerCustomizing {
    func _withPickerStyle(_ style: PickerStyleKind) -> AnyView
}

public struct Picker<Content: View>: View, _ShimRenderable, _PickerCustomizing {
    public let title: String
    public let selection: Binding<Int>
    public let content: Content
    public var style: PickerStyleKind = .automatic

    public init(_ title: String, selection: Binding<Int>, @ViewBuilder content: () -> Content) {
        self.title = title
        self.selection = selection
        self.content = content()
    }

    public func _withPickerStyle(_ style: PickerStyleKind) -> AnyView {
        var copy = self
        copy.style = style
        return AnyView(copy)
    }

    public var body: Never { fatalError() }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        var segs = title.split(separator: "|").map { $0.trimmingCharacters(in: .whitespaces) }
        if segs.count <= 1 {
            ctx.listItems = []
            for ch in _extractChildren(content) {
                _ = ch._buildMacView(ctx: ctx)
            }
            if let collected = ctx.listItems, !collected.isEmpty {
                segs = collected
            }
            ctx.listItems = nil
        }
        let cStrings: [UnsafeMutablePointer<CChar>?] = segs.map { strdup($0) }
        var constPtrs: [UnsafePointer<CChar>?] = cStrings.map { UnsafePointer($0) }
        let box = _IntBox { idx in
            if selection.wrappedValue != idx {
                selection.wrappedValue = idx
            }
        }
        let ptr = Unmanaged.passUnretained(box).toOpaque()
        let handle = constPtrs.withUnsafeMutableBufferPointer { buf -> MacViewHandle? in
            if style == .menu {
                return mac_popup_create(buf.baseAddress, Int32(buf.count), Int32(selection.wrappedValue), _cIntCallback, ptr)
            }
            return mac_segmented_create(buf.baseAddress, Int32(buf.count), Int32(selection.wrappedValue), ctx.dark, _cIntCallback, ptr)
        }
        _bindOwnedBox(handle, box)
        for p in cStrings { free(p) }
        return handle
    }
}

public struct NavigationSplitView<Sidebar: View, Detail: View>: View, _ShimRenderable {
    public let sidebar: Sidebar
    public let detail: Detail

    public init(@ViewBuilder sidebar: () -> Sidebar, @ViewBuilder detail: () -> Detail) {
        self.sidebar = sidebar()
        self.detail = detail()
    }

    public var body: Never { fatalError() }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let sp = mac_splitview_create(0)
        if let sb = _renderView(sidebar, ctx: ctx) {
            mac_splitview_add_pane(sp, sb, 0)
        }
        if let dt = _renderView(detail, ctx: ctx) {
            mac_splitview_add_pane(sp, dt, 1)
        }
        return sp
    }
}

public struct TextField: View, _ShimRenderable {
    public let placeholder: String
    public let text: Binding<String>
    public init(_ placeholder: String, text: Binding<String>) {
        self.placeholder = placeholder; self.text = text
    }
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let box = _TextBox { newText in
            if text.wrappedValue != newText {
                text.wrappedValue = newText
            }
        }
        let ptr = Unmanaged.passUnretained(box).toOpaque()
        let tf = placeholder.withCString { mac_textfield_create($0, _cTextCallback, ptr) }
        _bindOwnedBox(tf, box)
        if !text.wrappedValue.isEmpty {
            text.wrappedValue.withCString { mac_textfield_set_text(tf, $0) }
        }
        return tf
    }
}

public struct SecureField: View, _ShimRenderable {
    public let placeholder: String
    public let text: Binding<String>
    public init(_ placeholder: String, text: Binding<String>) {
        self.placeholder = placeholder; self.text = text
    }
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let box = _TextBox { newText in
            if text.wrappedValue != newText {
                text.wrappedValue = newText
            }
        }
        let ptr = Unmanaged.passUnretained(box).toOpaque()
        let tf = placeholder.withCString { mac_textfield_create($0, _cTextCallback, ptr) }
        _bindOwnedBox(tf, box)
        if !text.wrappedValue.isEmpty {
            text.wrappedValue.withCString { mac_textfield_set_text(tf, $0) }
        }
        return tf
    }
}

public struct TextEditor: View, _ShimRenderable {
    public let text: Binding<String>
    public init(text: Binding<String>) { self.text = text }
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        text.wrappedValue.withCString { tv in
            "Multiline editor...".withCString { ph in
                mac_textview_create(tv, ph)
            }
        }
    }
}

public struct Toggle: View, _ShimRenderable {
    public let title: String
    public let isOn: Binding<Bool>

    public init(_ title: String, isOn: Binding<Bool>) {
        self.title = title
        self.isOn = isOn
    }

    public var body: Never { fatalError() }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let box = _BoolBox { on in
            if isOn.wrappedValue != on {
                isOn.wrappedValue = on
            }
        }
        let ptr = Unmanaged.passUnretained(box).toOpaque()
        let vh = title.withCString { cstr in
            mac_checkbox_create(cstr, isOn.wrappedValue ? 1 : 0, _cBoolCallback, ptr)
        }
        _bindOwnedBox(vh, box)
        return vh
    }
}

public struct Slider: View, _ShimRenderable {
    public let value: Binding<Double>
    public let bounds: ClosedRange<Double>

    public init(value: Binding<Double>, in bounds: ClosedRange<Double> = 0...1) {
        self.value = value
        self.bounds = bounds
    }

    public var body: Never { fatalError() }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let box = _DoubleBox { v in
            if value.wrappedValue != v {
                value.wrappedValue = v
            }
        }
        let ptr = Unmanaged.passUnretained(box).toOpaque()
        let vh = mac_slider_create(bounds.lowerBound, bounds.upperBound, value.wrappedValue, _cDoubleCallback, ptr)
        _bindOwnedBox(vh, box)
        return vh
    }
}

public struct Stepper: View, _ShimRenderable {
    public let title: String
    public let minVal: Double
    public let maxVal: Double
    public let value: Double
    public let step: Double
    private let onDoubleChange: ((Double) -> Void)?

    public init(_ title: String, value: Binding<Int>, in bounds: ClosedRange<Int> = 0...100, step: Int = 1) {
        self.title = title
        self.minVal = Double(bounds.lowerBound)
        self.maxVal = Double(bounds.upperBound)
        self.value = Double(value.wrappedValue)
        self.step = Double(step)
        self.onDoubleChange = { v in
            let iv = Int(v.rounded())
            if value.wrappedValue != iv { value.wrappedValue = iv }
        }
    }

    public init(_ title: String, value: Binding<Double>, in bounds: ClosedRange<Double> = 0...100, step: Double = 1.0) {
        self.title = title
        self.minVal = bounds.lowerBound
        self.maxVal = bounds.upperBound
        self.value = value.wrappedValue
        self.step = step
        self.onDoubleChange = { v in
            if value.wrappedValue != v { value.wrappedValue = v }
        }
    }

    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let box = _DoubleBox { v in onDoubleChange?(v) }
        let ptr = Unmanaged.passUnretained(box).toOpaque()
        let vh = mac_stepper_create_step(minVal, maxVal, value, step, _cDoubleCallback, ptr)
        _bindOwnedBox(vh, box)
        return vh
    }
}

public struct DatePicker: View, _ShimRenderable {
    public let title: String
    public let selection: Binding<Date>
    public init(_ title: String, selection: Binding<Date>) {
        self.title = title; self.selection = selection
    }
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        mac_datepicker_create()
    }
}

public enum ColorPickerWellStyle: Sendable {
    case expanded
    case compact
    case minimal
}

public enum ColorScheme: Sendable {
    case light
    case dark
}

public struct EnvironmentValues: Sendable {
    public var colorScheme: ColorScheme = .light
    public init() {}
}

private enum _EnvHolder {
    static var current = EnvironmentValues()
}

@propertyWrapper
public struct Environment<Value> {
    private let keyPath: KeyPath<EnvironmentValues, Value>
    public init(_ keyPath: KeyPath<EnvironmentValues, Value>) {
        self.keyPath = keyPath
    }
    public var wrappedValue: Value {
        _EnvHolder.current[keyPath: keyPath]
    }
}

public struct ColorPicker<Label: View>: View, _ShimRenderable {
    public let label: Label
    public let selection: Binding<Color>
    public let supportsOpacity: Bool
    public var wellStyle: ColorPickerWellStyle = .expanded

    public init(selection: Binding<Color>, supportsOpacity: Bool = true, @ViewBuilder label: () -> Label) {
        self.selection = selection
        self.supportsOpacity = supportsOpacity
        self.label = label()
    }

    public func colorPickerWellStyle(_ style: ColorPickerWellStyle) -> ColorPicker {
        var copy = self
        copy.wellStyle = style
        return copy
    }

    public var body: Never { fatalError() }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let row = mac_stack_create(0, 10)
        mac_view_set_full_width(row, 1)
        mac_view_set_frame_size(row, 0, 30)
        if let lblView = _renderView(label, ctx: ctx) {
            mac_stack_add_view(row, lblView, 0, 0)
        }
        if let sp = _renderView(Spacer(), ctx: ctx) {
            mac_stack_add_view(row, sp, 1, 0)
        }
        let binding = selection
        let box = _TextBox { newHex in
            if binding.wrappedValue.hex.lowercased() != newHex.lowercased() {
                binding.wrappedValue = Color(hex: newHex)
            }
        }
        let ptr = Unmanaged.passUnretained(box).toOpaque()
        let styleCode: Int32
        switch wellStyle {
        case .compact: styleCode = 0
        case .expanded: styleCode = 1
        case .minimal: styleCode = 2
        }
        let pickerKey = ctx.colorPickerSeq
        ctx.colorPickerSeq += 1
        let winId = ctx.targetWindow.map { UInt(bitPattern: $0) } ?? 0
        let compositeKey = "\(winId):\(pickerKey)"
        let well = selection.wrappedValue.hex.withCString { cstr in
            mac_colorwell_create_ex(cstr, supportsOpacity ? 1 : 0, styleCode, _cTextCallback, ptr)
        }
        _bindOwnedBox(well, box)
        if let well = well {
            compositeKey.withCString { kPtr in
                mac_colorwell_set_key_str(well, kPtr)
            }
            mac_stack_add_view(row, well, 0, 2)
        }
        return row
    }
}

extension ColorPicker where Label == Text {
    public init(_ title: String, selection: Binding<Color>, supportsOpacity: Bool = true) {
        self.init(selection: selection, supportsOpacity: supportsOpacity) {
            Text(title)
        }
    }
}

public struct ProgressView: View, _ShimRenderable {
    public let value: Double?
    public init() { self.value = nil }
    public init(value: Double) { self.value = value }
    public init(_ title: String) { _ = title; self.value = nil }
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        return mac_progress_create(value ?? 0.0, value == nil ? 1 : 0)
    }
}

public struct _OnAppearView<Content: View>: View, _ShimRenderable {
    public let content: Content
    public let action: () -> Void
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        if !ctx.isRerender {
            action()
        }
        return _renderView(content, ctx: ctx)
    }
}

private final class _ModalDismissBox {
    var dismissed = false
    let onDismiss: () -> Void
    init(_ onDismiss: @escaping () -> Void) { self.onDismiss = onDismiss }
}

private func _modalDismissTrampoline(_ ud: UnsafeMutableRawPointer?) {
    guard let ud = ud else { return }
    let box = Unmanaged<_ModalDismissBox>.fromOpaque(ud).takeUnretainedValue()
    guard !box.dismissed else { return }
    box.dismissed = true
    DispatchQueue.main.async {
        box.onDismiss()
    }
}

public struct _ModalPresentationView<Content: View, ModalContent: View>: View, _ShimRenderable {
    public let content: Content
    public let isPresented: Binding<Bool>
    public let modalContent: ModalContent
    public let width: Int32
    public let height: Int32
    public let isPopover: Bool
    public var body: Never { fatalError() }

    public init(content: Content, isPresented: Binding<Bool>, modalContent: ModalContent, width: Int32, height: Int32, isPopover: Bool = false) {
        self.content = content
        self.isPresented = isPresented
        self.modalContent = modalContent
        self.width = width
        self.height = height
        self.isPopover = isPopover
    }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let base = _renderView(content, ctx: ctx)
        let presented = isPresented.wrappedValue
        let dark = ctx.dark
        let w = width
        let h = height
        let pop = isPopover
        let binding = isPresented
        let modal = modalContent
        let ownerWin = ctx.targetWindow
        DispatchQueue.main.async {
            guard let win = ownerWin ?? SwiftUIAppHost._currentWindowHandle(),
                  mac_window_is_alive(win) != 0 else { return }
            if presented {
                let mCtx = _BuildContext(dark: dark)
                if let mv = _renderView(modal, ctx: mCtx) {
                    let box = _ModalDismissBox {
                        if binding.wrappedValue {
                            binding.wrappedValue = false
                        }
                    }
                    _bindOwnedBox(mv, box)
                    let ud = Unmanaged.passUnretained(box).toOpaque()
                    if pop {
                        mac_window_present_popover(win, mv, w, h, _modalDismissTrampoline, ud)
                    } else {
                        mac_window_present_sheet(win, mv, w, h, _modalDismissTrampoline, ud)
                    }
                }
            } else {
                if pop {
                    mac_window_dismiss_popover(win)
                } else {
                    mac_window_dismiss_sheet(win)
                }
            }
        }
        return base
    }
}

public enum _FileImporterError: Error, LocalizedError {
    case cancelled
    public var errorDescription: String? { "User cancelled file selection" }
}

public struct _FileImporterView<Content: View>: View, _ShimRenderable {
    public let content: Content
    public let isPresented: Binding<Bool>
    public let allowedContentTypes: [String]
    public let onCompletion: (Result<URL, Error>) -> Void
    public var body: Never { fatalError() }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let base = _renderView(content, ctx: ctx)
        if isPresented.wrappedValue {
            let binding = isPresented
            let completion = onCompletion
            let ownerWin = ctx.targetWindow
            DispatchQueue.main.async {
                guard let win = ownerWin ?? SwiftUIAppHost._currentWindowHandle(),
                      mac_window_is_alive(win) != 0 else { return }
                var buf = [CChar](repeating: 0, count: 4096)
                let exts = allowedContentTypes
                    .map { $0.split(separator: ".").last.map(String.init) ?? $0 }
                    .filter { !$0.isEmpty }
                let filterStr = exts.isEmpty ? "" : ("Allowed Files (" + exts.map { "*.\($0)" }.joined(separator: " ") + ");;All Files (*)")
                let ok = "Open File".withCString { tPtr in
                    filterStr.withCString { fPtr in
                        mac_open_panel_run_filtered(win, tPtr, fPtr, 1, 0, 0, &buf, Int32(buf.count))
                    }
                }
                binding.wrappedValue = false
                if ok == 1 {
                    let path = String(cString: buf)
                    completion(.success(URL(fileURLWithPath: path)))
                } else {
                    completion(.failure(_FileImporterError.cancelled))
                }
            }
        }
        return base
    }
}

public protocol _TabItemProtocol {
    var _tabTitle: String? { get }
}

public struct _TabItemView<Content: View>: View, _ShimRenderable, _TabItemProtocol {
    public let content: Content
    public let _tabTitle: String?
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        _renderView(content, ctx: ctx)
    }
}

public struct _ModifiedView<Content: View>: View, _ShimRenderable {
    public let content: Content
    public let title: String?
    public let minW: Int32?
    public let minH: Int32?

    public var body: Never { fatalError() }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        if let t = title { ctx.title = t }
        if let w = minW { ctx.width = w }
        if let h = minH { ctx.height = h }
        return _renderView(content, ctx: ctx)
    }
}

public struct Table<Content: View>: View, _ShimRenderable {
    public let title: String
    public let content: Content
    public init(_ title: String, @ViewBuilder content: () -> Content) {
        self.title = title; self.content = content()
    }
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let cols = [title]
        let cStrings: [UnsafeMutablePointer<CChar>?] = cols.map { strdup($0) }
        var constPtrs: [UnsafePointer<CChar>?] = cStrings.map { UnsafePointer($0) }
        let tbl = constPtrs.withUnsafeMutableBufferPointer { buf in
            mac_table_create(buf.baseAddress, Int32(buf.count))
        }
        for p in cStrings { free(p) }
        return tbl
    }
}

public struct CommandMenu<Content: View>: View, _ShimRenderable {
    public let title: String
    public let content: Content
    public init(_ title: String, @ViewBuilder content: () -> Content) {
        self.title = title; self.content = content()
    }
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        ctx.menuButtons = []
        for ch in _extractChildren(content) {
            _ = ch._buildMacView(ctx: ctx)
        }
        let items = ctx.menuButtons ?? []
        ctx.menuButtons = nil
        let sub = title.withCString { mac_menu_create($0) }
        for (itemTitle, itemKey, action) in items {
            let box = _CallbackBox(action)
            _retainedBoxes.append(box)
            let ptr = Unmanaged.passUnretained(box).toOpaque()
            itemTitle.withCString { tc in
                itemKey.withCString { kc in
                    mac_menu_add_item(sub, tc, kc, _cCallback, ptr)
                }
            }
        }
        if let s = sub {
            ctx.commandMenus?.append(s)
        }
        return nil
    }
}

private func _unwrapButton(_ view: Any) -> Button? {
    if let b = view as? Button { return b }
    let m = Mirror(reflecting: view)
    for ch in m.children {
        if let b = ch.value as? Button { return b }
    }
    return nil
}

public struct ToolbarItem<Content: View>: View, _ShimRenderable {
    public let content: Content
    public init(@ViewBuilder content: () -> Content) { self.content = content() }
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let st = mac_stack_create(0, 8)
        for ch in _extractChildren(content) {
            if let h = ch._buildMacView(ctx: ctx) {
                mac_stack_add_view(st, h, 0, 1)
            }
        }
        return st
    }
}

public struct _CommandsWrapperView<Content: View, Cmds: View>: View, _ShimRenderable {
    public let content: Content
    public let commands: Cmds
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        if ctx.isRerender {
            return _renderView(content, ctx: ctx)
        }
        let rootMenu = "MainMenu".withCString { mac_menu_create($0) }
        ctx.commandMenus = []
        for ch in _extractChildren(commands) {
            _ = ch._buildMacView(ctx: ctx)
        }
        for sub in (ctx.commandMenus ?? []) {
            mac_menu_add_submenu(rootMenu, sub)
        }
        ctx.commandMenus = nil
        ctx.mainMenu = rootMenu
        return _renderView(content, ctx: ctx)
    }
}



public struct _ToolbarWrapperView<Content: View, Bar: View>: View, _ShimRenderable {
    public let content: Content
    public let bar: Bar
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        let v = mac_stack_create(1, 8)
        if let bh = _renderView(bar, ctx: ctx) {
            mac_stack_add_view(v, bh, 0, 2)
        }
        if let ch = _renderView(content, ctx: ctx) {
            mac_stack_add_view(v, ch, 1, 1)
        }
        return v
    }
}

public extension View {
    func navigationTitle(_ title: String) -> _ModifiedView<Self> {
        _ModifiedView(content: self, title: title, minW: nil, minH: nil)
    }

    func frame(minWidth: CGFloat? = nil, minHeight: CGFloat? = nil) -> _ModifiedView<Self> {
        _ModifiedView(
            content: self,
            title: nil,
            minW: minWidth.map { Int32($0) },
            minH: minHeight.map { Int32($0) }
        )
    }

    func tabItem<L: View>(@ViewBuilder _ label: () -> L) -> _TabItemView<Self> {
        let lbl = label()
        var title = "Tab"
        if let l = lbl as? Label { title = l.title }
        else if let t = lbl as? Text { title = t.content }
        return _TabItemView(content: self, _tabTitle: title)
    }

    func pickerStyle(_ style: PickerStyleKind) -> AnyView {
        if let p = self as? _PickerCustomizing {
            return p._withPickerStyle(style)
        }
        return AnyView(self)
    }

    func buttonStyle(_ style: ButtonStyleKind) -> AnyView {
        if let b = self as? _ButtonCustomizing {
            return b._withButtonStyle(style)
        }
        return AnyView(self)
    }

    func disabled(_ isDisabled: Bool) -> AnyView {
        if let b = self as? _ButtonCustomizing {
            return b._withDisabled(isDisabled)
        }
        return AnyView(self)
    }

    func keyboardShortcut(_ key: String) -> AnyView {
        if let b = self as? _ButtonCustomizing {
            return b._withShortcut(key)
        }
        return AnyView(self)
    }

    func commands<C: View>(@ViewBuilder _ content: () -> C) -> _CommandsWrapperView<Self, C> {
        _CommandsWrapperView(content: self, commands: content())
    }

    func toolbar<T: View>(@ViewBuilder _ content: () -> T) -> _ToolbarWrapperView<Self, T> {
        _ToolbarWrapperView(content: self, bar: content())
    }

    func popover<C: View>(isPresented: Binding<Bool>, @ViewBuilder content: () -> C) -> _ModalPresentationView<Self, C> {
        _ModalPresentationView(content: self, isPresented: isPresented, modalContent: content(), width: 320, height: 220, isPopover: true)
    }

    func preferredColorScheme(_ colorScheme: ColorScheme?) -> _PreferredColorSchemeView<Self> {
        _PreferredColorSchemeView(content: self, colorScheme: colorScheme)
    }

    func sheet<C: View>(isPresented: Binding<Bool>, @ViewBuilder content: () -> C) -> _ModalPresentationView<Self, C> {
        _ModalPresentationView(content: self, isPresented: isPresented, modalContent: content(), width: 420, height: 300)
    }

    func onAppear(perform action: @escaping () -> Void) -> _OnAppearView<Self> {
        _OnAppearView(content: self, action: action)
    }

    func fileImporter(isPresented: Binding<Bool>, allowedContentTypes: [String], onCompletion: @escaping (Result<URL, Error>) -> Void) -> _FileImporterView<Self> {
        _FileImporterView(content: self, isPresented: isPresented, allowedContentTypes: allowedContentTypes, onCompletion: onCompletion)
    }
}

public struct _PreferredColorSchemeView<Content: View>: View, _ShimRenderable {
    public let content: Content
    public let colorScheme: ColorScheme?
    public var body: Never { fatalError() }

    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        if let cs = colorScheme {
            ctx.dark = (cs == .dark) ? 1 : 0
            _EnvHolder.current.colorScheme = cs
        }
        return _renderView(content, ctx: ctx)
    }
}

private func _pumpSwiftRunLoop(_ ud: UnsafeMutableRawPointer?) {
    _ = ud
    _ = RunLoop.main.run(mode: .default, before: Date())
}

private final class _WindowSlot {
    let handle: MacWindowHandle
    let renderFn: () -> MacViewHandle?
    init(handle: MacWindowHandle, renderFn: @escaping () -> MacViewHandle?) {
        self.handle = handle
        self.renderFn = renderFn
    }
}

public final class SwiftUIAppHost {
    private static var _sharedApp: MacAppHandle?
    private static var _windows: [UInt: _WindowSlot] = [:]
    private static var _keyWindowId: UInt?
    private static let _rerenderLock = NSLock()
    private static var _rerenderPending: Bool = false

    private static func _ensureApp() -> MacAppHandle? {
        if _sharedApp == nil {
            var argv0 = strdup("SwiftUIApp")
            _sharedApp = mac_app_init(1, &argv0)
            free(argv0)
            if let app = _sharedApp {
                mac_app_set_idle_tick(app, _pumpSwiftRunLoop, nil)
            }
        }
        return _sharedApp
    }

    public static func _currentWindowHandle() -> MacWindowHandle? {
        if let kid = _keyWindowId, let slot = _windows[kid] {
            return slot.handle
        }
        return _windows.values.first?.handle
    }

    public static func _setKeyWindow(_ win: MacWindowHandle) {
        _keyWindowId = UInt(bitPattern: win)
        mac_window_activate(win)
    }

    public static func _saveActivePNG(_ path: String) -> Bool {
        guard let win = _currentWindowHandle() else { return false }
        return path.withCString { mac_window_save_png(win, $0) == 1 }
    }

    public static func _scheduleRerender() {
        _rerenderLock.lock()
        let shouldEnqueue = !_rerenderPending
        if shouldEnqueue { _rerenderPending = true }
        _rerenderLock.unlock()
        guard shouldEnqueue else { return }
        DispatchQueue.main.async {
            _rerenderLock.lock()
            _rerenderPending = false
            _rerenderLock.unlock()
            let deadKeys = _windows.filter { mac_window_is_alive($0.value.handle) == 0 }.map { $0.key }
            for dk in deadKeys { _windows.removeValue(forKey: dk) }
            if let kw = _keyWindowId, _windows[kw] == nil {
                _keyWindowId = _windows.keys.first
            }
            for (_, slot) in _windows {
                if let newRoot = slot.renderFn() {
                    mac_window_set_content(slot.handle, newRoot)
                }
            }
        }
    }

    @discardableResult
    public static func openWindow<V: View>(_ root: V, dark: Bool = false) -> MacWindowHandle? {
        guard let app = _ensureApp() else { return nil }
        let ctx = _BuildContext(dark: dark ? 1 : 0)
        let rootHandle = _renderView(root, ctx: ctx)
        guard let win = ctx.title.withCString({ cstr in
            mac_window_create(cstr, ctx.width, ctx.height, ctx.dark)
        }) else { return nil }
        let key = UInt(bitPattern: win)
        let slot = _WindowSlot(handle: win) {
            let rCtx = _BuildContext(dark: dark ? 1 : 0)
            rCtx.isRerender = true
            rCtx.targetWindow = win
            return _renderView(root, ctx: rCtx)
        }
        _windows[key] = slot
        _keyWindowId = key
        if let rh = rootHandle {
            mac_window_set_content(win, rh)
        }
        if let mm = ctx.mainMenu {
            mac_window_set_menu(win, mm)
            mac_app_set_main_menu(app, mm)
        }
        mac_window_show(win)
        return win
    }

    public static func closeWindow(_ win: MacWindowHandle) {
        let key = UInt(bitPattern: win)
        _windows.removeValue(forKey: key)
        if _keyWindowId == key {
            _keyWindowId = _windows.keys.first
        }
        mac_window_close(win)
    }

    public static func run<V: View>(_ root: V, pngOut: String? = nil, dark: Bool = false) -> Int32 {
        _EnvHolder.current.colorScheme = dark ? .dark : .light
        guard let app = _ensureApp() else { return 1 }
        guard let win = openWindow(root, dark: dark) else { return 1 }
        if let out = pngOut {
            let ok = out.withCString { cstr in mac_window_save_png(win, cstr) }
            return ok == 1 ? 0 : 1
        }
        return mac_app_run(app)
    }
}

public protocol Scene {
    func _runScene(pngOut: String?) -> Int32
}

@resultBuilder
public struct SceneBuilder {
    public static func buildBlock<S: Scene>(_ content: S) -> S { content }
}

public struct WindowGroup<Content: View>: Scene {
    public let title: String?
    public let content: Content

    public init(_ title: String? = nil, @ViewBuilder content: () -> Content) {
        self.title = title
        self.content = content()
    }

    public func _runScene(pngOut: String?) -> Int32 {
        if let t = title {
            return SwiftUIAppHost.run(content.navigationTitle(t), pngOut: pngOut)
        }
        return SwiftUIAppHost.run(content, pngOut: pngOut)
    }
}

public protocol App {
    associatedtype Body: Scene
    @SceneBuilder var body: Self.Body { get }
    init()
}

extension App {
    public static func main() {
        var pngOut: String? = nil
        let args = CommandLine.arguments
        if let idx = args.firstIndex(of: "--png"), idx + 1 < args.count {
            pngOut = args[idx + 1]
        }
        let code = Self().body._runScene(pngOut: pngOut)
        exit(code)
    }
}
