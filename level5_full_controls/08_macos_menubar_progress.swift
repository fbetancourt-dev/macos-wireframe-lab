// Level 5 Example (SwiftUI): Menu Bar + Dropdowns + Progress Bars + Light Calendar
import SwiftUI

struct MenuBarAndProgressView: View {
    var body: some View {
        VStack(spacing: 14) {
            GroupBox("Dropdown & Selection") {
                Picker("Target Architecture", selection: .constant(0)) {
                    Text("macOS 27 Golden Gate (ARM64)")
                    Text("macOS 15 Sequoia (Universal)")
                    Text("macOS 14 Sonoma (x86_64)")
                }
                .pickerStyle(.menu)
                DatePicker("Build Date", selection: .constant(Date()))
            }

            GroupBox("Progress, Spinner & Stepper") {
                Text("Determinate Progress (72%)").font(.headline)
                ProgressView(value: 0.72)
                ProgressView("Waiting for background task...")
                Stepper("Batch Size", value: .constant(4))
            }

            HStack(spacing: 12) {
                Button("Run Build") {}
                Button("Cancel") {}
            }
        }
        .commands {
            CommandMenu("File") {
                Button("New Project") {}
                Button("Open Binary...") {}
                Button("Export Report") {}
            }
            CommandMenu("View") {
                Button("Show Console") {}
                Button("Toggle Wireframe") {}
            }
            CommandMenu("Help") {
                Button("macOS HIG Reference") {}
            }
        }
        .navigationTitle("Level 5 — Menu Bar, Dropdown & Progress")
        .frame(minWidth: 580, minHeight: 460)
    }
}
