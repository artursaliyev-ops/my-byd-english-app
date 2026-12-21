import Foundation

/// Pimsleur level I, II or III. Each holds 30 lessons; lesson numbers run 1-90 across them.
enum Level: Int, CaseIterable {
    case I, II, III

    static let lessonsPerLevel = 30

    var roman: String { ["I", "II", "III"][rawValue] }
    var first: Int { rawValue * Level.lessonsPerLevel + 1 }
    var last: Int { first + Level.lessonsPerLevel - 1 }

    init?(roman: String) {
        guard let found = Level.allCases.first(where: { $0.roman == roman.uppercased() }) else { return nil }
        self = found
    }

    init?(lesson: Int) {
        guard let found = Level.allCases.first(where: { ($0.first...$0.last).contains(lesson) }) else { return nil }
        self = found
    }
}

/// Who explains the course lessons: the course-wide Narrator setting.
enum Narrator: String, CaseIterable { case uzbek = "Uzbek", russian = "Russian" }

/// The lesson that plays: a course lesson by its 1-90 number and narrator language, or a Word
/// lesson by its own running number (always Uzbek). `id` is what is saved: "1", "1.uz" or "w12".
struct LessonVersion: Hashable {
    let number: Int
    let uzbek: Bool
    var words = false

    static func word(_ number: Int) -> LessonVersion { LessonVersion(number: number, uzbek: true, words: true) }

    var id: String { words ? "w\(number)" : uzbek ? "\(number).uz" : "\(number)" }

    init(number: Int, uzbek: Bool, words: Bool = false) {
        self.number = number
        self.uzbek = uzbek
        self.words = words
    }

    init?(id: String) {
        if id.hasPrefix("w") {
            guard let n = Int(id.dropFirst()) else { return nil }
            self = .word(n)
        } else {
            let uz = id.hasSuffix(".uz")
            guard let n = Int(uz ? String(id.dropLast(3)) : id) else { return nil }
            self.init(number: n, uzbek: uz)
        }
    }

    /// The name shared by the audio and the transcript in the app: "Pimsleur_I_01.uz" or "Words_12".
    var fileName: String? {
        if words { return String(format: "Words_%02d", number) }
        guard let level = Level(lesson: number) else { return nil }
        return String(format: "Pimsleur_%@_%02d", level.roman, number - level.first + 1) + (uzbek ? ".uz" : "")
    }
}

struct WordLesson: Equatable {
    let number: Int
    let title: String
    let words: Int
    let durationMs: Int

    var version: LessonVersion { .word(number) }
}

/// The lessons packed in the app: `<fileName>.mp3` with `<fileName>.json` beside it.
struct Library {
    let folder: URL
    /// Course lesson numbers present in each narrator language.
    private(set) var russian: Set<Int> = []
    private(set) var uzbek: Set<Int> = []
    /// From the first: Word lesson 1 at the top, as the course lessons run 1-90.
    private(set) var words: [WordLesson] = []

    var courseLessons: [Int] { russian.union(uzbek).sorted() }

    init(folder: URL) {
        self.folder = folder
        let names = Set((try? FileManager.default.contentsOfDirectory(atPath: folder.path)) ?? [])
        func has(_ v: LessonVersion) -> Bool { v.fileName.map { names.contains($0 + ".mp3") } ?? false }
        for n in 1...Level.III.last {
            if has(LessonVersion(number: n, uzbek: false)) { russian.insert(n) }
            if has(LessonVersion(number: n, uzbek: true)) { uzbek.insert(n) }
        }
        words = names.compactMap { name -> WordLesson? in
            guard name.hasPrefix("Words_"), name.hasSuffix(".mp3"), let n = Int(name.dropFirst(6).dropLast(4)),
                  let file = transcriptFile(.word(n)) else { return nil }
            return WordLesson(number: n, title: file.title ?? String(format: "%02d · Words", n),
                              words: file.words ?? 0, durationMs: Int((file.duration ?? 0) * 1000))
        }.sorted { $0.number < $1.number }
    }

    /// Uzbek when the Narrator setting asks for it and the file is there, or when it is the only file.
    func version(_ lesson: Int, narrator: Narrator) -> LessonVersion {
        let uz = uzbek.contains(lesson) && (narrator == .uzbek || !russian.contains(lesson))
        return LessonVersion(number: lesson, uzbek: uz)
    }

    func contains(_ v: LessonVersion) -> Bool {
        v.words ? words.contains { $0.number == v.number } : (v.uzbek ? uzbek : russian).contains(v.number)
    }

    /// What ⏮ ⏭ and auto-advance move through: Word lessons stay among Word lessons.
    func neighbour(of v: LessonVersion, by step: Int, narrator: Narrator) -> LessonVersion? {
        let queue = v.words ? words.map(\.number) : courseLessons
        guard let i = queue.firstIndex(of: v.number), queue.indices.contains(i + step) else { return nil }
        return v.words ? .word(queue[i + step]) : version(queue[i + step], narrator: narrator)
    }

    func audio(_ v: LessonVersion) -> URL? { v.fileName.map { folder.appendingPathComponent($0 + ".mp3") } }

    func transcript(_ v: LessonVersion) -> [Segment] { transcriptFile(v)?.lines ?? [] }

    private func transcriptFile(_ v: LessonVersion) -> TranscriptFile? {
        guard let name = v.fileName, let data = try? Data(contentsOf: folder.appendingPathComponent(name + ".json")) else { return nil }
        return try? JSONDecoder().decode(TranscriptFile.self, from: data)
    }
}
