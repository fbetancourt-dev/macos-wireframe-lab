import Foundation
import SwiftUI
import MacOSShimC

public struct Markdown: View, _ShimRenderable {
    public let text: String
    public init(_ text: String) { self.text = text }
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        text.withCString { mac_markdown_create($0, ctx.dark) }
    }
}
