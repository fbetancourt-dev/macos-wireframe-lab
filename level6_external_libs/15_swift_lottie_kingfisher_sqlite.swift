// Level 6 Example (SwiftUI + Lottie + Kingfisher + GRDB/SQLite):
import SwiftUI
import Lottie
import Kingfisher
import GRDB

struct ExternalMediaAndDataView: View {
    var body: some View {
        VStack(spacing: 14) {
            GroupBox("Lottie Animation & Kingfisher Remote Image") {
                HStack(spacing: 24) {
                    LottieView(animation: .named("pulse_radar"))
                    KFImage(URL(string: "https://httpbin.org/image/png"))
                }
            }

            GroupBox("GRDB / SQLite Package Registry") {
                Table("Packages") {}
            }
        }
        .navigationTitle("Level 6 — Lottie, Kingfisher & GRDB")
        .frame(minWidth: 580, minHeight: 440)
    }
}
