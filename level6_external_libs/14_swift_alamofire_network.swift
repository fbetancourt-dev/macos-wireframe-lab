// Level 6 Example (SwiftUI + Alamofire): Live HTTP Request + Response Viewer
import SwiftUI
import Alamofire

struct AlamofireDemoView: View {
    var body: some View {
        VStack(spacing: 14) {
            GroupBox("Alamofire HTTP Client") {
                Text("Endpoint: https://httpbin.org/get").font(.headline)
                TextEditor(text: .constant(""))
            }
            HStack(spacing: 12) {
                Button("Fetch JSON") {}
                    .buttonStyle(.borderedProminent)
                Button("Clear") {}
            }
        }
        .onAppear {
            AF.request("https://httpbin.org/get")
        }
        .navigationTitle("Level 6 — Alamofire Live Network")
        .frame(minWidth: 560, minHeight: 380)
    }
}
