import Foundation
import SwiftUI

@main
struct Demo15Runner {
    static func main() {
        let out = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : nil
        exit(SwiftUIAppHost.run(ExternalMediaAndDataView(), pngOut: out, dark: false))
    }
}
