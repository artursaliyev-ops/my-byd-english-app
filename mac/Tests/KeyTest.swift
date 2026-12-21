// Keyboard check, built into a copy of the app by `mac/Tests/keys.sh`. It opens a Word lesson
// silently, puts key presses into the app's own event queue (from there they take the real path,
// through the menu's shortcuts) and checks that each press acts exactly once: → moves 5 s, ↑ one
// volume step, and every Space flips play/pause. A press that acts twice looks like no press.
import AppKit

enum KeyTest {
    static func run(_ model: PlayerModel) {
        for _ in 0...PlayerModel.maxVolume { model.changeVolume(up: false) }
        model.open(.word(1))
        var problems: [String] = []
        func after(_ seconds: Double, _ then: @escaping () -> Void) { DispatchQueue.main.asyncAfter(deadline: .now() + seconds, execute: then) }

        after(2) {
            model.setPlaying(false)
            let at = model.clock.positionMs
            key(124, NSRightArrowFunctionKey)
            after(0.8) {
                let moved = model.clock.positionMs - at
                if !(4500...5500).contains(moved) { problems.append("→ moved \(moved) ms, not 5000") }
                let volume = model.volume
                key(126, NSUpArrowFunctionKey)
                after(0.5) {
                    if model.volume != volume + 1 { problems.append("↑ took volume \(volume) to \(model.volume)") }
                    space(1)
                }
            }
        }

        func space(_ n: Int) {
            guard n <= 4 else {
                print(problems.isEmpty ? "Keys: all checks passed" : problems.map { "FAIL \($0)" }.joined(separator: "\n"))
                exit(problems.isEmpty ? 0 : 1)
            }
            let before = model.playing
            key(49, 0x20)
            after(0.8) {
                if model.playing == before { problems.append("Space \(n) left playing = \(before)") }
                space(n + 1)
            }
        }
    }

    private static func key(_ code: UInt16, _ char: Int) {
        let chars = String(UnicodeScalar(char)!)
        let flags: NSEvent.ModifierFlags = code >= 123 ? [.function, .numericPad] : []
        for type in [NSEvent.EventType.keyDown, .keyUp] {
            NSApp.postEvent(NSEvent.keyEvent(with: type, location: .zero, modifierFlags: flags, timestamp: ProcessInfo.processInfo.systemUptime,
                                             windowNumber: NSApp.keyWindow?.windowNumber ?? 0, context: nil, characters: chars,
                                             charactersIgnoringModifiers: chars, isARepeat: false, keyCode: code)!, atStart: false)
        }
    }
}
