import Foundation
import Cocoa

@main
struct Demo02Runner {
    static func main() {
        let _ = NSApplication.shared
        let wc = AutoLayoutWindowController()
        if CommandLine.arguments.count > 1 {
            let ok = wc.window?.savePNG(to: CommandLine.arguments[1]) ?? false
            exit(ok ? 0 : 1)
        }
        wc.showWindow(nil)
        NSApp.run()
    }
}
