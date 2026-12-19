import SwiftUI

/// Which list is open: a level, or the Word lessons (nil).
final class LessonsTab: ObservableObject {
    @Published var level: Level?

    init(_ model: PlayerModel) {
        if model.current?.words == true { return }
        let open = model.current?.number ?? model.library.courseLessons.first { !model.completed.contains($0) } ?? 1
        level = Level(lesson: open)
    }
}

/// The I/II/III grids and the Word lessons. Click plays; right-click marks a lesson done.
struct LessonsScreen: View {
    @ObservedObject var model: PlayerModel
    @StateObject private var tab: LessonsTab

    init(model: PlayerModel) {
        self.model = model
        _tab = StateObject(wrappedValue: LessonsTab(model))
    }

    var body: some View {
        VStack(spacing: 14) {
            HStack(spacing: 12) {
                VStack(alignment: .leading, spacing: 3) {
                    Text("Pimsleur English").font(.system(size: 24, weight: .semibold))
                    Text("\(model.completed.count) of \(model.library.courseLessons.count) lessons completed · Right-click a lesson to mark it done")
                        .font(.system(size: 13)).foregroundStyle(Ui6.secondary)
                }
                Spacer()
                NarratorPicker(model: model)
                if let v = model.current {
                    Button { model.screen = .player } label: {
                        Label(v.words ? "Words \(v.number)" : "Lesson \(v.number)", systemImage: "play.fill")
                            .font(.system(size: 14, weight: .medium)).padding(.horizontal, 14).frame(height: 36)
                    }
                    .buttonStyle(GlassStyle(blue: true))
                }
            }
            Segmented(options: Level.allCases.map { ($0, levelLabel($0)) } + [(nil, wordsLabel)], selected: tab.level) { tab.level = $0 }
            ScrollView {
                if let level = tab.level { grid(level) } else { wordList }
            }
            .scrollIndicators(.automatic)
        }
        .padding(.horizontal, 28)
        .padding(.top, 40)
    }

    private func levelLabel(_ level: Level) -> String {
        let lessons = model.library.courseLessons.filter { (level.first...level.last).contains($0) }
        return "\(level.roman)  (\(level.first)–\(level.last))   \(lessons.filter(model.completed.contains).count)/\(lessons.count)"
    }

    private var wordsLabel: String {
        "Words   \(model.library.words.filter { model.completedWords.contains($0.number) }.count)/\(model.library.words.count)"
    }

    private func grid(_ level: Level) -> some View {
        LazyVGrid(columns: [GridItem(.adaptive(minimum: 104), spacing: 10)], spacing: 10) {
            ForEach(level.first...level.last, id: \.self) { number in
                tile(model.library.version(number, narrator: model.narrator))
            }
        }
        .padding(.bottom, 28)
    }

    private func tile(_ v: LessonVersion) -> some View {
        let playing = model.current?.words == false && model.current?.number == v.number
        let done = model.isDone(v)
        return Button { model.open(v) } label: {
            Text("\(v.number)").font(.system(size: 28, weight: .semibold))
                .frame(maxWidth: .infinity).frame(height: 82)
                .overlay(alignment: .bottom) {
                    Text(playing ? "▶ playing" : done ? "done" : "").font(.system(size: 11))
                        .foregroundStyle(playing ? Ui6.text : Ui6.secondary).padding(.bottom, 7)
                }
                .overlay(alignment: .topTrailing) { if done { check.padding(8) } }
        }
        .buttonStyle(GlassStyle())
        .overlay { if playing { border } }
        .contextMenu { doneMenu(v) }
        .accessibilityLabel("Lesson \(v.number)\(done ? ", done" : "")\(playing ? ", playing" : "")")
    }

    private var wordList: some View {
        LazyVStack(spacing: 10) {
            ForEach(model.library.words, id: \.number) { lesson in
                let playing = model.current == lesson.version
                let done = model.isDone(lesson.version)
                Button { model.open(lesson.version) } label: {
                    HStack(spacing: 14) {
                        Text(lesson.title).font(.system(size: 18, weight: .semibold)).lineLimit(1)
                        Spacer()
                        Text("\(playing ? "▶ playing · " : done ? "done · " : "")\(lesson.words) words · \(formatTime(lesson.durationMs))")
                            .font(.system(size: 14)).foregroundStyle(playing ? Ui6.text : Ui6.secondary)
                        check.opacity(done ? 1 : 0)
                    }
                    .padding(.horizontal, 18).frame(height: 54)
                }
                .buttonStyle(GlassStyle())
                .overlay { if playing { border } }
                .contextMenu { doneMenu(lesson.version) }
            }
        }
        .padding(.bottom, 28)
    }

    private var check: some View { Image(systemName: "checkmark").font(.system(size: 14, weight: .bold)).foregroundStyle(Ui6.done) }

    private var border: some View { RoundedRectangle(cornerRadius: Ui6.radius).strokeBorder(Ui6.blue, lineWidth: 2).allowsHitTesting(false) }

    private func doneMenu(_ v: LessonVersion) -> some View {
        Button(model.isDone(v) ? "Mark as Not Done" : "Mark as Done") { model.setDone(v, !model.isDone(v)) }
    }
}
