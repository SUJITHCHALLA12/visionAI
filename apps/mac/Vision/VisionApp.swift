import SwiftUI
struct BrainClient { let base = "http://127.0.0.1:8000"
    var healthURL: URL { URL(string: base + "/health")! } }
@main struct VisionApp: App { var body: some Scene {
    WindowGroup { Text("Vision") } } }
