import AppKit
import Foundation

if CommandLine.arguments.contains("--parsecheck") { exit(runParseCheck()) }
if CommandLine.arguments.contains("--dump") { exit(runDump()) }

// Same shape as deye-widget's entry point: the whole GUI setup runs on the main
// actor (top-level code is nonisolated, so the @MainActor types need this).
MainActor.assumeIsolated {
    let app = NSApplication.shared
    app.setActivationPolicy(.accessory)   // menu bar only, no Dock icon

    // --shots DIR: render the README screenshots and quit (see Shots.swift).
    if let i = CommandLine.arguments.firstIndex(of: "--shots"), i + 1 < CommandLine.arguments.count {
        let dir = CommandLine.arguments[i + 1]
        Task { @MainActor in exit(await runShots(dir)) }
        app.run()
    }

    // Keep polling while the Mac is idle (App Nap would otherwise stall the timer).
    let activity = ProcessInfo.processInfo.beginActivity(
        options: [.userInitiatedAllowingIdleSystemSleep], reason: "Polling AI usage limits")

    let settings = Settings.shared
    let poller = Poller(providers: Provider.allCases.filter(\.isInstalled), settings: settings)
    let statusBar = StatusBarController(poller: poller, settings: settings)
    let widget = WidgetWindow(poller: poller, settings: settings)
    let edgeStrip = EdgeStripWindow(poller: poller, settings: settings)
    poller.start(interval: settings.pollInterval)
    Updater.shared.start()

    // --show-popover: open the popover by itself so a screenshot can check it.
    if CommandLine.arguments.contains("--show-popover") {
        DispatchQueue.main.asyncAfter(deadline: .now() + 3) { statusBar.showPopover() }
    }

    withExtendedLifetime((activity, statusBar, widget, edgeStrip)) {
        app.run()
    }
}
