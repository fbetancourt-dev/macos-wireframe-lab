// Level 3 Example (Swift / AppKit macOS 27 Golden Gate):
// Unified Toolbar + NSGlassEffectView Sidebar + Nested NSSplitView (3-pane topology)
import Cocoa

final class GoldenGateSplitWindowController: NSWindowController {
    convenience init() {
        let window = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 820, height: 520),
            styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView],
            backing: .buffered,
            defer: false
        )
        window.title = "Level 3 — macOS 27 Golden Gate SplitView"
        window.titlebarAppearsTransparent = true
        self.init(window: window)

        guard let content = window.contentView else { return }

        // Main horizontal NSSplitView (Sidebar | Right Workspace)
        let mainSplit = NSSplitView()
        mainSplit.isVertical = true
        mainSplit.dividerStyle = .thin

        // Left: Liquid Glass Sidebar (NSGlassEffectView)
        let sidebarGlass = NSGlassEffectView()
        let sidebarHeader = NSTextField(labelWithString: "WORKSPACE")
        sidebarHeader.font = .boldSystemFont(ofSize: 11)
        let sidebarList = NSOutlineView()
        let sidebarBtn = NSButton(title: "New Comparison", target: nil, action: nil)
        sidebarGlass.addSubview(sidebarHeader)
        sidebarGlass.addSubview(sidebarList)
        sidebarGlass.addSubview(sidebarBtn)

        // Right: Nested vertical NSSplitView (Top Editor/Preview | Bottom Inspector)
        let rightSplit = NSSplitView()
        rightSplit.isVertical = false
        rightSplit.dividerStyle = .thin

        let topPane = NSView()
        let seg = NSSegmentedControl(labels: ["Wireframe", "Preview", "Disasm"], trackingMode: .selectOne, target: nil, action: nil)
        let topBanner = NSTextField(labelWithString: "Concentric Liquid Glass & NSSplitView Layout")
        topBanner.font = .boldSystemFont(ofSize: 15)
        let heroImage = NSImageView()
        heroImage.image = NSImage(named: NSImage.applicationIconName)
        topPane.addSubview(seg)
        topPane.addSubview(topBanner)
        topPane.addSubview(heroImage)

        let bottomPane = NSView()
        let bottomTitle = NSTextField(labelWithString: "Inspector / Constraints Console")
        bottomTitle.font = .boldSystemFont(ofSize: 12)
        let bottomTable = NSTableView()
        bottomPane.addSubview(bottomTitle)
        bottomPane.addSubview(bottomTable)

        rightSplit.addArrangedSubview(topPane)
        rightSplit.addArrangedSubview(bottomPane)

        mainSplit.addArrangedSubview(sidebarGlass)
        mainSplit.addArrangedSubview(rightSplit)
        content.addSubview(mainSplit)
    }
}
