// Level 4 Example (SwiftUI — macOS 27 Golden Gate):
// Declarative NavigationSplitView + VStack/HStack + Controls
import SwiftUI

struct GoldenGateWorkspaceView: View {
    var body: some View {
        NavigationSplitView {
            List {
                Text("Recents")
                Text("Repositories")
                Text("Wireframes")
            }
        } detail: {
            VStack(spacing: 16) {
                Picker("Wireframe | Preview | Diff", selection: .constant(0)) {
                    Text("Wireframe")
                }
                Image(systemName: "prism.fill").frame(width: 88, height: 88)
                Text("Welcome to Golden Gate SwiftUI").font(.title)
                Text("Edited on Linux, previewed live in PySide6.").font(.body)
                HStack(spacing: 12) {
                    Button("Export Wireframe") {}
                    Button("Run Checks") {}
                }
            }
        }
        .navigationTitle("Level 4 — SwiftUI Golden Gate")
        .frame(minWidth: 780, minHeight: 500)
    }
}
