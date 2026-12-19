import Foundation

/// A-B repeat points within one lesson. One button drives it: the first mark sets A, the second
/// sets B and starts looping, the third clears.
struct AbLoop: Equatable {
    static let minLoopMs = 1_000

    private(set) var a: Int?
    private(set) var b: Int?

    mutating func mark(_ position: Int) {
        guard let start = a else { a = position; return }
        // B must come after A. Marking at or before A (or right after it) moves A instead.
        if b != nil { self = AbLoop() } else if position >= start + AbLoop.minLoopMs { b = position } else { a = position }
    }

    /// Where to jump when playback is at `position`: A once B is reached, otherwise nil.
    func jump(at position: Int) -> Int? {
        guard let a, let b, position >= b else { return nil }
        return a
    }
}

let speeds: [Float] = [0.75, 0.9, 1, 1.1, 1.25, 1.5]

func speedIndex(_ speed: Float) -> Int {
    speeds.indices.min { abs(speeds[$0] - speed) < abs(speeds[$1] - speed) }!
}

/// The next speed up or down, held at the ends of `speeds`.
func stepSpeed(_ speed: Float, up: Bool) -> Float {
    speeds[min(max(speedIndex(speed) + (up ? 1 : -1), 0), speeds.count - 1)]
}

/// 754_000 → "12:34"; an hour or more → "1:02:03".
func formatTime(_ ms: Int) -> String {
    let total = max(0, ms / 1000)
    let (h, m, s) = (total / 3600, total % 3600 / 60, total % 60)
    return h > 0 ? String(format: "%d:%02d:%02d", h, m, s) : String(format: "%d:%02d", m, s)
}

/// 1 → "1x", 0.75 → "0.75x", 1.1 → "1.1x".
func formatSpeed(_ speed: Float) -> String {
    var s = String(format: "%.2f", speed)
    while s.hasSuffix("0") { s.removeLast() }
    if s.hasSuffix(".") { s.removeLast() }
    return s + "x"
}

/// What is remembered between launches: the place to resume, completed lessons and settings.
final class Store {
    private let defaults: UserDefaults

    init(_ defaults: UserDefaults = .standard) { self.defaults = defaults }

    var resume: (lesson: LessonVersion, positionMs: Int)? {
        get {
            guard let id = defaults.string(forKey: "lesson"), let lesson = LessonVersion(id: id) else { return nil }
            return (lesson, defaults.integer(forKey: "position_ms"))
        }
        set {
            defaults.set(newValue?.lesson.id, forKey: "lesson")
            defaults.set(max(0, newValue?.positionMs ?? 0), forKey: "position_ms")
        }
    }

    var completed: Set<Int> { get { numbers("completed") } set { defaults.set(newValue.sorted(), forKey: "completed") } }

    /// By Word lesson numbers, apart from the 1-90 course numbers.
    var completedWords: Set<Int> { get { numbers("completed_words") } set { defaults.set(newValue.sorted(), forKey: "completed_words") } }

    var narrator: Narrator {
        get { defaults.string(forKey: "narrator").flatMap(Narrator.init) ?? .uzbek }
        set { defaults.set(newValue.rawValue, forKey: "narrator") }
    }

    var speed: Float { get { (defaults.object(forKey: "speed") as? Float) ?? 1 } set { defaults.set(newValue, forKey: "speed") } }

    /// 0-10.
    var volume: Int { get { (defaults.object(forKey: "volume") as? Int) ?? 10 } set { defaults.set(newValue, forKey: "volume") } }

    private func numbers(_ key: String) -> Set<Int> { Set(defaults.array(forKey: key) as? [Int] ?? []) }
}
