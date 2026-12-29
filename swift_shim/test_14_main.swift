import Foundation
import SwiftUI

@main
struct Demo14Runner {
    static func main() {
        let out = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : nil
        exit(SwiftUIAppHost.run(AlamofireDemoView(), pngOut: out, dark: false))
    }
}
