import Foundation
import Cocoa

@main
struct Demo11Runner {
    static func main() {
        let _ = NSApplication.shared
        let wc = TableFilterSortController()
        if CommandLine.arguments.count > 1 {
            let ok = wc.window?.savePNG(to: CommandLine.arguments[1]) ?? false
            exit(ok ? 0 : 1)
        }
        wc.showWindow(nil)
        NSApp.run()
    }
}
