// Level 5 Example (SwiftUI): Full Controls Showcase
import SwiftUI

struct FullControlsShowcaseView: View {
    var body: some View {
        TabView {
            ScrollView {
                VStack(spacing: 12) {
                    GroupBox("Identity & Credentials") {
                        TextField("Username", text: .constant(""))
                        SecureField("API Token", text: .constant(""))
                        Toggle("Enable Telemetry", isOn: .constant(true))
                    }
                    Divider()
                    GroupBox("Calibration & Output") {
                        Picker("Mode", selection: .constant(0)) {
                            Text("Fast")
                            Text("Balanced")
                            Text("Accurate")
                        }
                        Slider(value: .constant(65), in: 0...100)
                        Stepper("Threads", value: .constant(4))
                        ProgressView(value: 0.72)
                        DatePicker("Schedule", selection: .constant(Date()))
                        ColorPicker("Accent", selection: .constant(.blue))
                    }
                    HStack(spacing: 12) {
                        Button("Reset") {}
                        Button(action: {}) {
                            Text("Apply Settings")
                        }
                    }
                }
            }
            .tabItem { Label("Controls", systemImage: "slider.horizontal.3") }

            VStack(spacing: 10) {
                Text("Notes & Scratchpad").font(.headline)
                TextEditor(text: .constant(""))
            }
            .tabItem { Label("Editor", systemImage: "doc.text") }
        }
        .navigationTitle("Level 5 — SwiftUI Full Controls")
        .frame(minWidth: 680, minHeight: 540)
    }
}
