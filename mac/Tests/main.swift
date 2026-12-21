// Plain checks, no XCTest: the Command Line Tools alone can run them. `mac/build.sh` does, and
// passes the packed lessons folder so the content is checked too.
import Foundation

var failures = 0
func check<T: Equatable>(_ got: T, _ want: T, _ what: String) {
    if got != want { failures += 1; print("FAIL \(what): got \(got), want \(want)") }
}

// Lesson ids and file names
for id in ["1", "1.uz", "90", "w12"] { check(LessonVersion(id: id)?.id, id, "id round trip") }
for id in ["", "w", "x1", "1.ru"] { check(LessonVersion(id: id), nil, "bad id \(id)") }
check(LessonVersion(number: 1, uzbek: false).fileName, "Pimsleur_I_01", "file 1")
check(LessonVersion(number: 31, uzbek: true).fileName, "Pimsleur_II_01.uz", "file 31 uz")
check(LessonVersion(number: 90, uzbek: false).fileName, "Pimsleur_III_30", "file 90")
check(LessonVersion(number: 91, uzbek: false).fileName, nil, "file 91")
check(LessonVersion.word(12).fileName, "Words_12", "word file")

// Transcript
func seg(_ s: Int, _ e: Int, en: Bool = false) -> Segment { Segment(startMs: s, endMs: e, text: "", english: en) }
let ru = [seg(100, 1000), seg(2000, 3000, en: true), seg(6000, 7000)]
let uz = [seg(50, 500), seg(1000, 2000, en: true), seg(4000, 4500)]
check(activeSegmentIndex(ru, at: 0), nil, "before first")
check(activeSegmentIndex(ru, at: 100), 0, "at start")
check(activeSegmentIndex(ru, at: 5999), 1, "pause keeps line lit")
check(activeSegmentIndex(ru, at: 99999), 2, "after last")
check(activeSegmentIndex([], at: 5), nil, "empty")
check(mapPosition(from: ru, to: uz, positionMs: 700), 50, "narrator line → its start")
check(mapPosition(from: ru, to: uz, positionMs: 2500), 1500, "English keeps the offset")
check(mapPosition(from: ru, to: uz, positionMs: 5900), 3999, "held before the next line")
check(mapPosition(from: ru, to: uz, positionMs: 50), 25, "before the first line")
check(mapPosition(from: ru, to: [seg(0, 3500)], positionMs: 3500), 1750, "share when lines differ")
check(mapPosition(from: [], to: uz, positionMs: 10), 0, "no transcript")

// A-B
var ab = AbLoop()
ab.mark(5000); check(ab.jump(at: 9000), nil, "only A")
ab.mark(5500); check(ab.a, 5500, "too close moves A")
ab.mark(8000); check(ab.jump(at: 7999), nil, "inside loop"); check(ab.jump(at: 8000), 5500, "loops at B")
ab.mark(6000); check(ab, AbLoop(), "third clears")

// Speed and formats
check(stepSpeed(1, up: true), 1.1, "speed up"); check(stepSpeed(1.5, up: true), 1.5, "top"); check(stepSpeed(0.75, up: false), 0.75, "bottom")
check(formatTime(754_000), "12:34", "time"); check(formatTime(3_723_000), "1:02:03", "hours"); check(formatTime(-5), "0:00", "negative")
check([1, 0.75, 1.1].map(formatSpeed), ["1x", "0.75x", "1.1x"], "speeds")

// Store
let suite = "app.bydplayer.mac.tests"
UserDefaults().removePersistentDomain(forName: suite)
let store = Store(UserDefaults(suiteName: suite)!)
check(store.narrator, .uzbek, "default narrator"); check(store.speed, 1, "default speed"); check(store.resume == nil, true, "no resume")
store.resume = (.word(3), 42); store.completed = [2, 1]; store.completedWords = [7]; store.speed = 1.25; store.volume = 0
let again = Store(UserDefaults(suiteName: suite)!)
check(again.resume?.lesson, .word(3), "resume lesson"); check(again.resume?.positionMs, 42, "resume place")
check(again.completed, [1, 2], "completed"); check(again.completedWords, [7], "completed words")
check(again.speed, 1.25, "speed kept"); check(again.volume, 0, "volume kept")
UserDefaults().removePersistentDomain(forName: suite)

// Packed lessons
if CommandLine.arguments.count > 1 {
    let lib = Library(folder: URL(fileURLWithPath: CommandLine.arguments[1]))
    check(lib.russian.count, 90, "Russian lessons"); check(lib.uzbek.count, 90, "Uzbek lessons")
    check(lib.words.isEmpty, false, "has Word lessons")
    let all = (1...90).flatMap { [LessonVersion(number: $0, uzbek: false), LessonVersion(number: $0, uzbek: true)] } + lib.words.map(\.version)
    for v in all { check(lib.transcript(v).isEmpty, false, "transcript \(v.id)") }
    for n in 1...90 {
        check(lib.transcript(all[2 * n - 2]).count, lib.transcript(all[2 * n - 1]).count, "lines line up in \(n)")
    }
    check(lib.words.map(\.number), lib.words.map(\.number).sorted(), "Word lessons listed from the first")
    check(lib.neighbour(of: .word(lib.words.first!.number), by: -1, narrator: .uzbek), nil, "no Word lesson before the first")
    check(lib.neighbour(of: LessonVersion(number: 30, uzbek: true), by: 1, narrator: .russian)?.id, "31", "next crosses levels")
    check(lib.neighbour(of: LessonVersion(number: 90, uzbek: true), by: 1, narrator: .uzbek), nil, "90 is last")
    print("\(all.count) lessons checked")
}

print(failures == 0 ? "All checks passed" : "\(failures) failed")
exit(failures == 0 ? 0 : 1)
