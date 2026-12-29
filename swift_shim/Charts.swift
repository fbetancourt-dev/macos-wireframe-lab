import Foundation
import SwiftUI
import MacOSShimC

public struct BarMark: View, _ShimRenderable {
    public let label: String
    public let value: Double
    public init(x: String, y: Double) {
        self.label = x; self.value = y
    }
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        ctx.chartBars?.append((label, value))
        return nil
    }
}

public struct Chart<Content: View>: View, _ShimRenderable {
    public let content: Content
    public init(@ViewBuilder content: () -> Content) {
        self.content = content()
    }
    public var body: Never { fatalError() }
    public func _buildMacView(ctx: _BuildContext) -> MacViewHandle? {
        ctx.chartBars = []
        for ch in _extractChildren(content) {
            _ = ch._buildMacView(ctx: ctx)
        }
        let bars = ctx.chartBars ?? []
        ctx.chartBars = nil
        let labels = bars.map { $0.0 }
        let vals = bars.map { $0.1 }
        let cStrings: [UnsafeMutablePointer<CChar>?] = labels.map { strdup($0) }
        var constPtrs: [UnsafePointer<CChar>?] = cStrings.map { UnsafePointer($0) }
        let handle = constPtrs.withUnsafeMutableBufferPointer { lbuf in
            vals.withUnsafeBufferPointer { vbuf in
                mac_chart_create(lbuf.baseAddress, vbuf.baseAddress, Int32(vbuf.count), ctx.dark)
            }
        }
        for p in cStrings { free(p) }
        return handle
    }
}
