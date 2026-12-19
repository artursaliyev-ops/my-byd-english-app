import SwiftUI

struct RootView: View {
    @ObservedObject var model: PlayerModel

    var body: some View {
        ZStack {
            Backdrop()
            Color.black.opacity(0.30)
            switch model.screen {
            case .lessons: LessonsScreen(model: model).transition(.opacity)
            case .player: PlayerScreen(model: model).transition(.opacity)
            }
        }
        .ignoresSafeArea()
        .foregroundStyle(Ui6.text)
        .environment(\.colorScheme, .dark)
        .animation(.easeInOut(duration: 0.25), value: model.screen)
    }
}

final class AppDelegate: NSObject, NSApplicationDelegate {
    private var model: PlayerModel!
    private var window: NSWindow!

    func applicationDidFinishLaunching(_ notification: Notification) {
        let lessons = Bundle.main.resourceURL!.appendingPathComponent("Lessons")
        model = PlayerModel(library: Library(folder: lessons), store: Store())

        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1180, height: 720),
                          styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView], backing: .buffered, defer: false)
        window.title = "Pimsleur Player"
        window.titleVisibility = .hidden
        window.titlebarAppearsTransparent = true
        window.appearance = NSAppearance(named: .darkAqua)
        window.isOpaque = false
        window.backgroundColor = .clear
        window.isReleasedWhenClosed = false
        let host = NSHostingView(rootView: RootView(model: model))
        host.sizingOptions = []
        window.contentView = host
        window.contentMinSize = NSSize(width: 940, height: 540)
        window.center()
        window.setFrameAutosaveName("main")

        buildMenu()
        NSEvent.addLocalMonitorForEvents(matching: [.keyDown, .scrollWheel]) { [weak self] in self?.handle($0) ?? $0 }
        window.makeKeyAndOrderFront(nil)
        NSApp.activate()
    }

    /// Closing the window leaves the lesson playing; the Dock icon brings the window back.
    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows: Bool) -> Bool {
        window.makeKeyAndOrderFront(nil)
        return false
    }

    func applicationWillTerminate(_ notification: Notification) { model.save() }

    /// Returns nil for an event it used up.
    private func handle(_ event: NSEvent) -> NSEvent? {
        if event.type == .scrollWheel {
            ManualScroll.last = Date()
            return event
        }
        guard event.modifierFlags.isDisjoint(with: [.command, .control, .option]) else { return event }
        switch event.keyCode {
        case 49: if !event.isARepeat { model.togglePlay() } // Space
        case 123: model.skip(-PlayerModel.skipMs) // ←
        case 124: model.skip(PlayerModel.skipMs) // →
        case 126: model.changeVolume(up: true) // ↑
        case 125: model.changeVolume(up: false) // ↓
        case 15: if !event.isARepeat { model.markAb() } // R
        case 53 where model.screen == .player && !window.styleMask.contains(.fullScreen): model.screen = .lessons // Esc
        default: return event
        }
        return nil
    }

    // MARK: Menu

    private func buildMenu() {
        let bar = NSMenu()
        func menu(_ title: String, _ items: [NSMenuItem]) {
            let m = NSMenu(title: title)
            items.forEach(m.addItem)
            let item = NSMenuItem()
            item.submenu = m
            bar.addItem(item)
        }
        func system(_ title: String, _ action: Selector, _ key: String, _ flags: NSEvent.ModifierFlags = .command) -> NSMenuItem {
            let item = NSMenuItem(title: title, action: action, keyEquivalent: key)
            item.keyEquivalentModifierMask = flags
            return item
        }
        func own(_ title: String, _ action: Selector, _ key: Int?, _ flags: NSEvent.ModifierFlags = []) -> NSMenuItem {
            let item = system(title, action, key.map { String(UnicodeScalar($0)!) } ?? "", flags)
            item.target = self
            return item
        }
        menu("Pimsleur Player", [
            system("About Pimsleur Player", #selector(NSApplication.orderFrontStandardAboutPanel(_:)), ""),
            .separator(),
            system("Hide Pimsleur Player", #selector(NSApplication.hide(_:)), "h"),
            system("Hide Others", #selector(NSApplication.hideOtherApplications(_:)), "h", [.command, .option]),
            .separator(),
            system("Quit Pimsleur Player", #selector(NSApplication.terminate(_:)), "q"),
        ])
        menu("Playback", [
            own("Play / Pause", #selector(playPause), 0x20),
            own("Back 5 Seconds", #selector(back), NSLeftArrowFunctionKey),
            own("Forward 5 Seconds", #selector(forward), NSRightArrowFunctionKey),
            own("Repeat a Part (A-B)", #selector(repeatPart), 0x72),
            .separator(),
            own("Previous Lesson", #selector(previous), NSLeftArrowFunctionKey, .command),
            own("Next Lesson", #selector(next), NSRightArrowFunctionKey, .command),
        ])
        menu("Window", [
            system("Close", #selector(NSWindow.performClose(_:)), "w"),
            system("Minimize", #selector(NSWindow.performMiniaturize(_:)), "m"),
            system("Enter Full Screen", #selector(NSWindow.toggleFullScreen(_:)), "f", [.command, .control]),
        ])
        NSApp.mainMenu = bar
    }

    @objc private func playPause() { model.togglePlay() }
    @objc private func back() { model.skip(-PlayerModel.skipMs) }
    @objc private func forward() { model.skip(PlayerModel.skipMs) }
    @objc private func repeatPart() { model.markAb() }
    @objc private func previous() { model.step(-1) }
    @objc private func next() { model.step(1) }
}

let app = NSApplication.shared
let delegate = AppDelegate()
app.delegate = delegate
app.setActivationPolicy(.regular)
app.run()
