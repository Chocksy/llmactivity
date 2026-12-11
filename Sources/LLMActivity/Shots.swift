import AppKit
import SwiftUI

/// `--shots DIR`: fetch live data once, then render every README view as a 2x PNG.
/// scripts/frame-shots.py puts them on a wallpaper. Uses the real views, offscreen,
/// so AppKit controls (checkboxes, segmented pickers) draw as they do on screen.
@MainActor
func runShots(_ dir: String) async -> Int32 {
    NSApp.appearance = NSAppearance(named: .darkAqua)
    let settings = Settings.shared
    let poller = Poller(providers: Provider.allCases.filter(\.isInstalled), settings: settings)
    await poller.refresh(force: true)
    for u in poller.usages where u.error != nil { print("\(u.provider.name): \(u.error!)") }

    let bg = Color(white: 0.13)
    func save(_ name: String, _ view: some View) {
        let host = NSHostingView(rootView: view.environment(\.colorScheme, .dark))
        host.frame = NSRect(origin: .zero, size: host.fittingSize)
        let window = NSWindow(contentRect: host.frame, styleMask: [.borderless], backing: .buffered, defer: false)
        window.backgroundColor = .clear
        window.isOpaque = false
        window.contentView = host
        host.layoutSubtreeIfNeeded()
        guard let rep = host.bitmapImageRepForCachingDisplay(in: host.bounds) else { return }
        host.cacheDisplay(in: host.bounds, to: rep)
        try? rep.representation(using: .png, properties: [:])?.write(to: URL(fileURLWithPath: "\(dir)/\(name).png"))
    }

    save("popover", PopoverView(poller: poller, settings: settings).background(bg))
    save("settings", PopoverView(poller: poller, settings: settings, showingSettings: true).background(bg))
    save("strip", EdgeStripView(poller: poller, settings: settings, hovered: .claude))
    save("card", EdgeCardView(poller: poller, settings: settings, provider: .claude,
                              pointerY: EdgeStripView.padding + EdgeStripView.itemHeight / 2))
    save("widget", WidgetView(poller: poller, settings: settings))

    // Menu bar: the exact status item images, plus white system glyphs for the fake bar.
    for (i, u) in poller.usages.enumerated() {
        let r = settings.rings(u)
        for mono in [false, true] {
            save("menu-\(i)\(mono ? "-mono" : "")",
                 Image(nsImage: RingStack.image(colors: r.colors, percents: r.percents, size: 18, monochrome: mono,
                                                symbol: u.provider.symbol)).frame(width: 18, height: 18))
        }
    }
    for s in ["magnifyingglass", "wifi", "battery.75percent"] {
        save("sys-\(s)", Image(systemName: s).font(.system(size: 15)).foregroundStyle(.white).padding(1))
    }
    print("wrote PNGs to \(dir)")
    return 0
}
