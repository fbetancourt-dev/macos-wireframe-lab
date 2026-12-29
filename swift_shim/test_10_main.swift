import Foundation
import SwiftUI

@main
struct Demo10Runner {
    static func main() {
        let out = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : nil
        exit(SwiftUIAppHost.run(ControlsBloque3View(), pngOut: out, dark: false))
    }
}
