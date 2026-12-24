// Level 5 Example (Swift / AppKit): Full Native Controls
import Cocoa

final class FullAppKitControlsController: NSWindowController {
    convenience init() {
        let window = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 560, height: 460),
            styleMask: [.titled, .closable, .miniaturizable, .resizable],
            backing: .buffered,
            defer: false
        )
        window.title = "Level 5 — AppKit Full Controls"
        self.init(window: window)

        guard let content = window.contentView else { return }

        let title = NSTextField(labelWithString: "AppKit Native Controls")
        title.font = .boldSystemFont(ofSize: 16)

        let search = NSSearchField()
        search.placeholderString = "Filter symbols..."

        let chk = NSButton(checkboxWithTitle: "Auto-refresh symbols", target: nil, action: nil)
        let radio1 = NSButton(radioButtonWithTitle: "ARM64 Mach-O", target: nil, action: nil)
        let radio2 = NSButton(radioButtonWithTitle: "Universal Binary", target: nil, action: nil)

        let combo = NSComboBox()
        combo.addItems(withTitles: ["macOS 27 Golden Gate", "macOS 15 Sequoia", "macOS 14 Sonoma"])

        let slider = NSSlider()
        slider.minValue = 0
        slider.maxValue = 100
        slider.doubleValue = 40

        let prog = NSProgressIndicator()
        prog.doubleValue = 65

        let okBtn = NSButton(title: "Continue", target: nil, action: nil)

        content.addSubview(title)
        content.addSubview(search)
        content.addSubview(chk)
        content.addSubview(radio1)
        content.addSubview(radio2)
        content.addSubview(combo)
        content.addSubview(slider)
        content.addSubview(prog)
        content.addSubview(okBtn)
    }
}
