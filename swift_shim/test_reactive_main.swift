import SwiftUI

struct ReactiveTestView: View {
    @State var status: String = "Initial"
    @State var enabled: Bool = true
    @State var sliderVal: Double = 65

    var body: some View {
        VStack(spacing: 12) {
            Text(status).font(.title)
            Toggle("Telemetry Active", isOn: $enabled)
            Slider(value: $sliderVal, in: 0...100)
            Button("Increment") {
                status = "Clicked"
            }
        }
        .onAppear {
            Task.detached {
                try? await Task.sleep(nanoseconds: 120_000_000)
                await MainActor.run {
                    status = "MainActor Updated!"
                }
            }
        }
        .navigationTitle("Reactive @State + @MainActor Test")
        .frame(minWidth: 460, minHeight: 280)
    }
}

@main
struct ReactiveTestRunner {
    static func main() {
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.35) {
            let ok = SwiftUIAppHost._saveActivePNG("/tmp/swift_reactive_test.png")
            exit(ok ? 0 : 1)
        }
        exit(SwiftUIAppHost.run(ReactiveTestView(), pngOut: nil, dark: false))
    }
}
