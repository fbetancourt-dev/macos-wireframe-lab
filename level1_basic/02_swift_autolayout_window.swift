// Level 1/2 Example (Swift / AppKit): NSWindow using NSLayoutConstraint (Auto Layout)
import Cocoa

final class AutoLayoutWindowController: NSWindowController {
    convenience init() {
        let window = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 520, height: 340),
            styleMask: [.titled, .closable, .miniaturizable, .resizable],
            backing: .buffered,
            defer: false
        )
        window.title = "Level 2 — Swift Auto Layout"
        window.titlebarAppearsTransparent = true
        self.init(window: window)

        guard let content = window.contentView else { return }

        let iconView = NSImageView()
        iconView.translatesAutoresizingMaskIntoConstraints = false
        iconView.image = NSImage(named: NSImage.applicationIconName)

        let titleLabel = NSTextField(labelWithString: "Swift AppKit + NSLayoutConstraint")
        titleLabel.translatesAutoresizingMaskIntoConstraints = false
        titleLabel.alignment = .center
        titleLabel.font = .boldSystemFont(ofSize: 17)

        let actionButton = NSButton(title: "Inspect Binary", target: nil, action: nil)
        actionButton.translatesAutoresizingMaskIntoConstraints = false

        let secondaryButton = NSButton(title: "Wireframe", target: nil, action: nil)
        secondaryButton.translatesAutoresizingMaskIntoConstraints = false

        content.addSubview(iconView)
        content.addSubview(titleLabel)
        content.addSubview(actionButton)
        content.addSubview(secondaryButton)

        NSLayoutConstraint.activate([
            iconView.centerXAnchor.constraint(equalTo: content.centerXAnchor),
            iconView.topAnchor.constraint(equalTo: content.topAnchor, constant: 36),
            iconView.widthAnchor.constraint(equalToConstant: 88),
            iconView.heightAnchor.constraint(equalToConstant: 88),

            titleLabel.leadingAnchor.constraint(equalTo: content.leadingAnchor, constant: 32),
            titleLabel.trailingAnchor.constraint(equalTo: content.trailingAnchor, constant: -32),
            titleLabel.topAnchor.constraint(equalTo: iconView.bottomAnchor, constant: 18),
            titleLabel.heightAnchor.constraint(equalToConstant: 26),

            secondaryButton.leadingAnchor.constraint(equalTo: content.leadingAnchor, constant: 140),
            secondaryButton.bottomAnchor.constraint(equalTo: content.bottomAnchor, constant: -24),
            secondaryButton.widthAnchor.constraint(equalToConstant: 110),
            secondaryButton.heightAnchor.constraint(equalToConstant: 32),

            actionButton.trailingAnchor.constraint(equalTo: content.trailingAnchor, constant: -140),
            actionButton.bottomAnchor.constraint(equalTo: content.bottomAnchor, constant: -24),
            actionButton.widthAnchor.constraint(equalToConstant: 110),
            actionButton.heightAnchor.constraint(equalToConstant: 32),
        ])
    }
}
