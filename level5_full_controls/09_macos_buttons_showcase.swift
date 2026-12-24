// Level 5 Example (SwiftUI): macOS Button Styles Showcase
import SwiftUI

struct ButtonsShowcaseView: View {
    var body: some View {
        VStack(spacing: 14) {
            GroupBox("Standard & Prominent") {
                HStack(spacing: 12) {
                    Button("Secondary") {}
                    Button("Primary Action") {}
                        .buttonStyle(.borderedProminent)
                }
            }
            GroupBox("Destructive, Borderless & Disabled") {
                HStack(spacing: 12) {
                    Button("Delete", role: .destructive) {}
                    Button("Learn More") {}
                        .buttonStyle(.borderless)
                    Button("Unavailable") {}
                        .disabled(true)
                }
            }
        }
        .navigationTitle("Level 5 — macOS Buttons Showcase")
        .frame(minWidth: 520, minHeight: 340)
    }
}
