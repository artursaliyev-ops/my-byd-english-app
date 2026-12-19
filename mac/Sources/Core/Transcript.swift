import Foundation

/// One line of a lesson transcript. Times are in milliseconds.
struct Segment: Equatable {
    let startMs: Int
    let endMs: Int
    let text: String
    let english: Bool
}

struct TranscriptFile: Decodable {
    struct Line: Decodable {
        let start: Double
        let end: Double
        let text: String
        let lang: String?
    }

    let title: String?
    let words: Int?
    let duration: Double?
    let segments: [Line]

    var lines: [Segment] {
        segments.map {
            Segment(startMs: Int($0.start * 1000), endMs: Int($0.end * 1000),
                    text: $0.text.trimmingCharacters(in: .whitespacesAndNewlines), english: $0.lang == "en")
        }.sorted { $0.startMs < $1.startMs }
    }
}

/// Index of the line to highlight: the last one that has started, so a line stays lit through the
/// pause after it. nil before the first line.
func activeSegmentIndex(_ segments: [Segment], at positionMs: Int) -> Int? {
    var lo = 0, hi = segments.count
    while lo < hi {
        let mid = (lo + hi) / 2
        if segments[mid].startMs <= positionMs { lo = mid + 1 } else { hi = mid }
    }
    return lo > 0 ? lo - 1 : nil
}

/// Where to carry on in the other narrator's version of a lesson: at the same line. Both
/// transcripts list the same lines; only the narrator's differ in length. Inside an English line or
/// the pause after it the offset is kept; inside a narrator's line, its start. Transcripts that
/// don't line up fall back to the same share of the lesson.
func mapPosition(from: [Segment], to: [Segment], positionMs: Int) -> Int {
    guard let fromEnd = from.last?.endMs, let toEnd = to.last?.endMs else { return 0 }
    guard from.count == to.count else {
        return max(0, Int(Double(positionMs) / Double(max(fromEnd, 1)) * Double(toEnd)))
    }
    guard let i = activeSegmentIndex(from, at: positionMs) else {
        return min(max(0, to[0].startMs * positionMs / max(from[0].startMs, 1)), to[0].startMs)
    }
    guard from[i].english else { return to[i].startMs }
    let carried = to[i].startMs + positionMs - from[i].startMs
    return i + 1 < to.count ? min(carried, to[i + 1].startMs - 1) : carried
}
