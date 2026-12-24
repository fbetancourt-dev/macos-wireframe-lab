// Level 5 Example (Swift / AppKit): Interactive Table with Search Filter, Column Sort & Reorder
import Cocoa

final class TableFilterSortController: NSWindowController {
    convenience init() {
        let window = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 660, height: 420),
            styleMask: [.titled, .closable, .miniaturizable, .resizable],
            backing: .buffered,
            defer: false
        )
        window.title = "Level 5 — NSTableView Filter, Sort & Reorder"
        self.init(window: window)

        guard let content = window.contentView else { return }

        let search = NSSearchField()
        search.placeholderString = "Filter symbols, arch, or status (e.g. arm64, Active)..."

        let table = NSTableView()
        let col1 = NSTableColumn(identifier: NSUserInterfaceItemIdentifier("Symbol"))
        col1.title = "Symbol"
        let col2 = NSTableColumn(identifier: NSUserInterfaceItemIdentifier("Arch"))
        col2.title = "Arch"
        let col3 = NSTableColumn(identifier: NSUserInterfaceItemIdentifier("Size"))
        col3.title = "Size"
        let col4 = NSTableColumn(identifier: NSUserInterfaceItemIdentifier("Status"))
        col4.title = "Status"
        table.addTableColumn(col1)
        table.addTableColumn(col2)
        table.addTableColumn(col3)
        table.addTableColumn(col4)

        content.addSubview(search)
        content.addSubview(table)
    }
}
