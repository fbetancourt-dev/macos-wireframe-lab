import Foundation
import SwiftUI

@main
struct Demo08Runner {
    static func main() {
        let out = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : nil
        exit(SwiftUIAppHost.run(MenuBarAndProgressView(), pngOut: out, dark: false))
    }
}
