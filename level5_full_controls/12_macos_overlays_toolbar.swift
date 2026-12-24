// Level 5 Example (SwiftUI): Toolbar + Popover + Sheet + File Importer
import SwiftUI

struct OverlaysAndToolbarView: View {
    var body: some View {
        VStack(spacing: 14) {
            GroupBox("Overlays & Native Panels") {
                HStack(spacing: 12) {
                    Button("Show Popover") {}
                        .popover(isPresented: .constant(false)) { Text("Live NSPopover attached to button") }
                    Button("Open Sheet") {}
                        .sheet(isPresented: .constant(false)) { Text("macOS Modal Sheet Presentation") }
                    Button("Choose Binary...") {}
                        .fileImporter(isPresented: .constant(false), allowedContentTypes: []) { _ in }
                }
            }
            Text("Use the titlebar toolbar buttons on the top-right or trigger any overlay above.")
        }
        .toolbar {
            ToolbarItem {
                Button("Share") {}
                Button("Inspect") {}
            }
        }
        .navigationTitle("Level 5 — Popover, Sheet & Toolbar")
        .frame(minWidth: 560, minHeight: 320)
    }
}
