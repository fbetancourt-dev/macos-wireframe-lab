// Level 6 Example (SwiftUI + External Libraries): SwiftCharts + MarkdownUI + Sparkle
import SwiftUI
import Charts
import MarkdownUI
import Sparkle

struct ExternalLibsDashboardView: View {
    var body: some View {
        VStack(spacing: 14) {
            GroupBox("SwiftCharts — Mach-O Segment Sizes (KB)") {
                Chart {
                    BarMark(x: "__TEXT", y: 64)
                    BarMark(x: "__DATA", y: 22)
                    BarMark(x: "__LINKEDIT", y: 14)
                    BarMark(x: "__OBJC", y: 31)
                }
            }

            GroupBox("MarkdownUI — Release Notes") {
                Markdown("**External Libraries Active:** `SwiftCharts`, `MarkdownUI` and `Sparkle` updater integrated natively on Linux.")
            }

            HStack(spacing: 12) {
                Button("Check for Updates...") {}
                    .buttonStyle(.borderedProminent)
                Button("Export Metrics") {}
            }
        }
        .navigationTitle("Level 6 — External Libraries (Charts, MarkdownUI, Sparkle)")
        .frame(minWidth: 620, minHeight: 520)
    }
}
