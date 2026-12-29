import Foundation
import SwiftUI
import MacOSShimC

public struct KFImage: View, _ShimRenderable {
    public let url: URL?
    public init(_ url: URL?) { self.url = url }
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        "photo".withCString { mac_image_sf_create($0, 96, 96, ctx.dark) }
    }
}
