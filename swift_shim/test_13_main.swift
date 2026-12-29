import Foundation
import SwiftUI

@main
struct Demo13Runner {
    static func main() {
        let out = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : nil
        exit(SwiftUIAppHost.run(ExternalLibsDashboardView(), pngOut: out, dark: false))
    }
}
