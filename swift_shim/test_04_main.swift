import Foundation
import SwiftUI

@main
struct Demo04Runner {
    static func main() {
        let outPng = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : nil
        let code = SwiftUIAppHost.run(GoldenGateWorkspaceView(), pngOut: outPng, dark: false)
        exit(code)
    }
}
