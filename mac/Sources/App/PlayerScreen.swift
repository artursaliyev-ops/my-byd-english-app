import SwiftUI

/// Controls on the left, the synced transcript on the right, as on the car.
struct PlayerScreen: View {
    @ObservedObject var model: PlayerModel

    var body: some View {
        GeometryReader { box in
            HStack(spacing: 28) {
                VStack(spacing: 0) {
                    header
                    Spacer(minLength: 16)
                    ProgressBar(clock: model.clock, seek: model.seek)
                    Spacer(minLength: 16)
                    transport
                    Spacer(minLength: 16)
                    steppers
                }
                .frame(width: max(0, box.size.width - 84) * 0.45)
                TranscriptView(model: model)
            }
            .padding(.horizontal, 28)
            .padding(.top, 40)
            .padding(.bottom, 28)
        }
    }

    private var header: some View {
        VStack(alignment: .leading, spacing: 18) {
            HStack {
                Button { model.screen = .lessons } label: {
                    Label("Lessons", systemImage: "chevron.left").font(.system(size: 14, weight: .medium))
                        .padding(.horizontal, 14).frame(height: 36)
                }
                .buttonStyle(GlassStyle())
                Spacer()
                if model.current?.words == false { NarratorPicker(model: model) }
            }
            VStack(alignment: .leading, spacing: 4) {
                Text(model.title).font(.system(size: 26, weight: .semibold)).lineLimit(2)
                Text(model.failed ? "⚠  This lesson's audio can't be played" : model.subtitle)
                    .font(.system(size: 15)).foregroundStyle(model.failed ? Ui6.text : Ui6.secondary)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    private var transport: some View {
        HStack {
            bare("Previous lesson", enabled: model.hasPrevious) { model.step(-1) } label: { Image(systemName: "backward.end.fill").font(.system(size: 22)) }
            Spacer()
            bare("Back 5 seconds (←)") { model.skip(-PlayerModel.skipMs) } label: { Text("−5 s").font(.system(size: 17, weight: .semibold)) }
            Spacer()
            Button(action: model.togglePlay) {
                Image(systemName: model.playing ? "pause.fill" : "play.fill").font(.system(size: 30)).frame(width: 76, height: 76)
            }
            .buttonStyle(GlassStyle(blue: true, radius: 38))
            .help(model.playing ? "Pause (Space)" : "Play (Space)")
            .accessibilityLabel(model.playing ? "Pause" : "Play")
            Spacer()
            bare("Forward 5 seconds (→)") { model.skip(PlayerModel.skipMs) } label: { Text("+5 s").font(.system(size: 17, weight: .semibold)) }
            Spacer()
            bare("Next lesson", enabled: model.hasNext) { model.step(1) } label: { Image(systemName: "forward.end.fill").font(.system(size: 22)) }
        }
    }

    private func bare(_ name: String, enabled: Bool = true, action: @escaping () -> Void, @ViewBuilder label: () -> some View) -> some View {
        Button(action: action) { label().frame(width: 56, height: 56) }
            .buttonStyle(BareStyle()).disabled(!enabled).help(name).accessibilityLabel(name)
    }

    private var steppers: some View {
        HStack(alignment: .top, spacing: 8) {
            let index = speedIndex(model.speed)
            stepper("Speed", formatSpeed(speeds[index]), canDown: index > 0, canUp: index < speeds.count - 1, change: model.changeSpeed)
            stepper("Volume", "\(model.volume)/\(PlayerModel.maxVolume)", canDown: model.volume > 0,
                    canUp: model.volume < PlayerModel.maxVolume, change: model.changeVolume)
            captioned(abHint) {
                Button(action: model.markAb) { Text(abLabel).font(.system(size: 17, weight: .semibold)).frame(maxWidth: .infinity).frame(height: 36) }
                    .buttonStyle(BareStyle(active: model.ab.a != nil)).help("Repeat a part: set A, set B, then stop (R)")
            }
        }
    }

    private var abLabel: String { model.ab.a == nil ? "A-B" : model.ab.b == nil ? "Set B" : "Stop A-B" }

    private var abHint: String {
        guard let a = model.ab.a else { return "Repeat a part" }
        guard let b = model.ab.b else { return "A at \(formatTime(a))" }
        return "\(formatTime(a))–\(formatTime(b))"
    }

    private func captioned(_ caption: String, @ViewBuilder content: () -> some View) -> some View {
        VStack(spacing: 4) {
            Text(caption).font(.system(size: 13)).foregroundStyle(Ui6.secondary).lineLimit(1)
            content()
        }
        .frame(maxWidth: .infinity)
    }

    private func stepper(_ name: String, _ value: String, canDown: Bool, canUp: Bool, change: @escaping (Bool) -> Void) -> some View {
        captioned(name) {
            HStack(spacing: 0) {
                Button { change(false) } label: { Image(systemName: "minus").frame(width: 34, height: 36) }
                    .buttonStyle(BareStyle()).disabled(!canDown).accessibilityLabel("\(name) down")
                Text(value).font(.system(size: 17, weight: .semibold)).monospacedDigit().lineLimit(1).fixedSize().frame(width: 56)
                Button { change(true) } label: { Image(systemName: "plus").frame(width: 34, height: 36) }
                    .buttonStyle(BareStyle()).disabled(!canUp).accessibilityLabel("\(name) up")
            }
        }
    }
}

final class Drag: ObservableObject { @Published var share: Double? }

private struct ProgressBar: View {
    @ObservedObject var clock: Clock
    let seek: (Int) -> Void
    /// While the thumb is dragged the bar shows the drag; it seeks once, on release.
    @StateObject private var drag = Drag()

    var body: some View {
        let duration = Double(max(clock.durationMs, 1))
        let share = drag.share ?? min(1, Double(clock.positionMs) / duration)
        VStack(spacing: 6) {
            GeometryReader { box in
                let width = box.size.width
                ZStack(alignment: .leading) {
                    Capsule().fill(Ui6.glassPressed).frame(height: 5)
                    Capsule().fill(Ui6.blue).frame(width: width * share, height: 5)
                    Circle().fill(Ui6.blue).frame(width: 15, height: 15).offset(x: (width - 15) * share)
                }
                .frame(maxHeight: .infinity)
                .contentShape(Rectangle())
                .gesture(DragGesture(minimumDistance: 0)
                    .onChanged { drag.share = min(max($0.location.x / max(width, 1), 0), 1) }
                    .onEnded { _ in
                        if let share = drag.share { seek(Int(share * duration)) }
                        drag.share = nil
                    })
            }
            .frame(height: 24)
            .accessibilityElement()
            .accessibilityLabel("Position")
            .accessibilityValue(formatTime(clock.positionMs))
            .accessibilityAdjustableAction { seek(clock.positionMs + ($0 == .increment ? 1 : -1) * PlayerModel.skipMs) }
            HStack {
                Text(formatTime(Int(share * duration)))
                Spacer()
                Text(formatTime(clock.durationMs)).foregroundStyle(Ui6.secondary)
            }
            .font(.system(size: 15)).monospacedDigit()
        }
    }
}

/// When the reader last scrolled by hand: following the audio pauses for a while after that.
enum ManualScroll {
    static let pause: TimeInterval = 6
    static var last = Date.distantPast
    static var recent: Bool { Date().timeIntervalSince(last) < pause }
}

private struct TranscriptView: View {
    @ObservedObject var model: PlayerModel

    var body: some View {
        GeometryReader { box in
            ScrollViewReader { scroll in
                ScrollView {
                    // Not lazy: scrolling to a line far away needs the real height of every line.
                    VStack(spacing: 2) {
                        ForEach(model.segments.indices, id: \.self) { i in
                            LineView(segment: model.segments[i], active: i == model.activeLine) {
                                ManualScroll.last = .distantPast
                                model.play(from: model.segments[i])
                            }
                            .equatable()
                            .id(i)
                        }
                        Color.clear.frame(height: box.size.height * 0.6)
                    }
                    .padding(12)
                }
                .onAppear { DispatchQueue.main.async { follow(scroll) } }
                .onChange(of: model.current) { _, _ in
                    ManualScroll.last = .distantPast
                    DispatchQueue.main.async { follow(scroll) }
                }
                .onChange(of: model.activeLine) { _, _ in
                    guard !ManualScroll.recent else { return }
                    withAnimation(.easeInOut(duration: 0.3)) { follow(scroll) }
                }
            }
        }
        .background(Ui6.glass, in: RoundedRectangle(cornerRadius: Ui6.radius))
        .clipShape(RoundedRectangle(cornerRadius: Ui6.radius))
    }

    /// Keeps one earlier line above the active one, so the reader sees what came before.
    private func follow(_ scroll: ScrollViewProxy) { scroll.scrollTo(max((model.activeLine ?? 0) - 1, 0), anchor: .top) }
}

private struct LineView: View, Equatable {
    let segment: Segment
    let active: Bool
    let onClick: () -> Void

    static func == (a: LineView, b: LineView) -> Bool { a.segment == b.segment && a.active == b.active }

    var body: some View {
        // English lines are what the listener repeats, so they read brighter than the narration.
        let color = active || segment.english ? Ui6.text : Ui6.secondary
        Button(action: onClick) {
            HStack(alignment: .firstTextBaseline, spacing: 12) {
                Text(formatTime(segment.startMs)).font(.system(size: 13)).monospacedDigit().opacity(0.7).frame(width: 44, alignment: .leading)
                Text(segment.text)
                    .font(.system(size: 18, weight: active ? .semibold : segment.english ? .medium : .regular))
                    .lineSpacing(3)
                    .multilineTextAlignment(.leading)
                    .frame(maxWidth: .infinity, alignment: .leading)
            }
            .foregroundStyle(color)
            .padding(.horizontal, 14).padding(.vertical, 9)
            .background(active ? Ui6.blue : .clear, in: RoundedRectangle(cornerRadius: Ui6.radius))
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .animation(.easeInOut(duration: 0.2), value: active)
    }
}
