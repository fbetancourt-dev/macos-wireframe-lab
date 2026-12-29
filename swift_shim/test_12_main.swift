import Foundation
import SwiftUI

@main
struct Demo12Runner {
    static func main() {
        let out = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : nil
        exit(SwiftUIAppHost.run(OverlaysAndToolbarView(), pngOut: out, dark: false))
    }
}
