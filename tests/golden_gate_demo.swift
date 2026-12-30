import Foundation
import AppKit
import SwiftUI

struct SheetCounterView: View {
    @State private var sheetCount: Int = 1
    let onClose: () -> Void

    var body: some View {
        VStack(spacing: 12) {
            Text("Golden Gate Modal Sheet")
                .font(.headline)
            Text("Local @State count: \(sheetCount)")
            HStack(spacing: 10) {
                Button("Increment Sheet @State") {
                    sheetCount += 1
                }
                .buttonStyle(.borderedProminent)
                Button("Close") {
                    onClose()
                }
            }
        }
    }
}

struct GoldenGateDemoView: View {
    @State private var selectedTab: Int = 1
    @State private var isEnabled: Bool = true
    @State private var sliderVal: Double = 0.65
    @State private var accentColor: Color = Color(hex: "#007aff")
    @State private var username: String = "francisco"
    @State private var password: String = "golden-gate"
    @State private var notes: String = "Scroll here to test Golden Gate overlay scrollbars.\n\nLine 2\nLine 3\nLine 4\nLine 5\nLine 6\nLine 7\nLine 8\nLine 9\nLine 10\nLine 11\nLine 12"
    @State private var selectedDate: Date = Date()
    @State private var showSheet: Bool = false
    @State private var showAltBranch: Bool = false

    var body: some View {
        VStack(spacing: 12) {
            HStack(spacing: 12) {
                Image(systemName: "apple.logo")
                Text("macOS 27 Golden Gate — Live Showcase")
                    .font(.title)
                Spacer()
                ColorPicker("Swatch", selection: $accentColor)
            }

            Picker("Mode", selection: $selectedTab) {
                Text("Controls")
                Text("Golden Gate")
                Text("Editor")
            }
            .pickerStyle(.segmented)

            ScrollView {
                VStack(spacing: 12) {
                    Toggle("Active Accent Controls (unfocus window to test inactive gray)", isOn: $isEnabled)

                    HStack(spacing: 12) {
                        Slider(value: $sliderVal, in: 0...1)
                        ProgressView(value: sliderVal)
                    }

                    HStack(spacing: 10) {
                        TextField("Username", text: $username)
                        SecureField("Password", text: $password)
                    }

                    DatePicker("Schedule", selection: $selectedDate)

                    TextEditor(text: $notes)
                        .frame(minHeight: 110)

                    HStack(spacing: 10) {
                        Button("Open Sheet (@State)") {
                            showSheet = true
                        }
                        .buttonStyle(.borderedProminent)

                        Button("Flip if/else Branch") {
                            showAltBranch.toggle()
                        }

                        if showAltBranch {
                            Button("Alt Button Branch") {}
                        } else {
                            Text("Default Text Branch")
                        }
                    }

                    ForEach(1..<16, id: \.self) { idx in
                        HStack {
                            Text("Golden Gate Row #\(idx)")
                            Spacer()
                            Text("Overlay Scrollbar Item")
                        }
                    }
                }
            }
        }
        .frame(minWidth: 720, minHeight: 540)
        .sheet(isPresented: $showSheet) {
            SheetCounterView {
                showSheet = false
            }
        }
    }
}

@main
struct GoldenGateDemoApp {
    static func main() {
        _ = SwiftUIAppHost.run(GoldenGateDemoView())
    }
}
