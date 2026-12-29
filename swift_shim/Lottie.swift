import Foundation
import SwiftUI
import MacOSShimC

public struct LottieAnimation {
    public let name: String
    public static func named(_ name: String) -> LottieAnimation { LottieAnimation(name: name) }
}

public struct LottieView: View, _ShimRenderable {
    public let animation: LottieAnimation
    public init(animation: LottieAnimation) { self.animation = animation }
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        animation.name.withCString { mac_lottie_create($0, ctx.dark) }
    }
}
