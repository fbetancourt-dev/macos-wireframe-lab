// Level 5 Example (SwiftUI): Bloque 3 — Dropdowns, Integer & Decimal Steppers, Slider, Progress & Spinner
import SwiftUI

struct ControlsBloque3View: View {
    var body: some View {
        VStack(spacing: 14) {
            GroupBox("Pop-Up Menu & Sliders") {
                Picker("Architecture", selection: .constant(0)) {
                    Text("Apple Silicon (ARM64)")
                    Text("Universal Binary")
                    Text("Intel (x86_64)")
                }
                .pickerStyle(.menu)
                Slider(value: .constant(60), in: 0...100)
            }

            GroupBox("Steppers (Integer & Decimal)") {
                Stepper("Worker Threads", value: .constant(4), in: 1...32)
                Stepper("Gain Multiplier", value: .constant(1.5), in: 0.0...5.0, step: 0.25)
            }

            GroupBox("Progress Bar & Activity Spinner") {
                ProgressView(value: 0.68)
                ProgressView("Scanning Mach-O sections...")
            }
        }
        .navigationTitle("Bloque 3 — Dropdowns, Steppers & Progress")
        .frame(minWidth: 540, minHeight: 440)
    }
}
