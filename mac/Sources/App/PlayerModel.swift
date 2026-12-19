import AVFoundation
import Combine
import MediaPlayer

/// The position, apart from `PlayerModel` so its ten updates a second redraw only the progress bar.
final class Clock: ObservableObject {
    @Published var positionMs = 0
    @Published var durationMs = 0
}

/// Owns the audio and everything the screens show: the queue, the resume point, the A-B loop,
/// completed marks, and the Mac's media keys. Audio goes on with the window closed.
final class PlayerModel: ObservableObject {
    enum Screen { case lessons, player }

    static let skipMs = 5_000
    static let maxVolume = 10
    private static let saveEveryMs = 5_000

    let library: Library
    let clock = Clock()
    private let store: Store
    private let player = AVPlayer()

    @Published var screen = Screen.lessons
    @Published private(set) var current: LessonVersion?
    @Published private(set) var segments: [Segment] = []
    @Published private(set) var activeLine: Int?
    @Published private(set) var playing = false
    @Published private(set) var failed = false
    @Published private(set) var ab = AbLoop()
    @Published private(set) var speed: Float
    @Published private(set) var volume: Int
    @Published private(set) var narrator: Narrator
    @Published private(set) var completed: Set<Int>
    @Published private(set) var completedWords: Set<Int>

    /// Set until the loaded file is ready: AVFoundation can't seek before that.
    private var startAtMs: Int?
    private var seeksInFlight = 0
    private var savedAtMs = 0
    private var itemStatus: AnyCancellable?
    private var itemEnd: AnyCancellable?

    init(library: Library, store: Store) {
        self.library = library
        self.store = store
        speed = store.speed
        volume = store.volume
        narrator = store.narrator
        completed = store.completed
        completedWords = store.completedWords
        player.volume = Float(volume) / Float(Self.maxVolume)
        player.addPeriodicTimeObserver(forInterval: CMTime(value: 1, timescale: 10), queue: .main) { [weak self] time in
            self?.tick(time)
        }
        connectMediaKeys()
        resume()
    }

    // MARK: What plays

    var title: String {
        guard let v = current else { return "No lesson" }
        return v.words ? library.words.first { $0.number == v.number }?.title ?? "Words \(v.number)" : "Lesson \(v.number)"
    }

    var subtitle: String {
        guard let v = current else { return "" }
        if v.words { return "Word lessons · \(library.words.first { $0.number == v.number }?.words ?? 0) words" }
        return "Pimsleur English \(Level(lesson: v.number)?.roman ?? "")" + (narrator == .uzbek && !v.uzbek ? " · RU" : "")
    }

    func open(_ lesson: LessonVersion) {
        load(lesson, at: 0, play: true)
        screen = .player
    }

    private func resume() {
        guard let saved = store.resume, library.contains(saved.lesson) else { return }
        load(saved.lesson, at: saved.positionMs, play: false)
        screen = .player
    }

    private func load(_ lesson: LessonVersion, at positionMs: Int, play: Bool) {
        guard let url = library.audio(lesson) else { return }
        current = lesson
        segments = library.transcript(lesson)
        ab = AbLoop()
        failed = false
        playing = play
        startAtMs = positionMs
        show(positionMs)
        clock.durationMs = segments.last?.endMs ?? 0

        // Precise timing: an mp3 has no index, and an estimated seek would miss the transcript line.
        let item = AVPlayerItem(asset: AVURLAsset(url: url, options: [AVURLAssetPreferPreciseDurationAndTimingKey: true]))
        item.audioTimePitchAlgorithm = .timeDomain
        itemStatus = item.publisher(for: \.status).receive(on: DispatchQueue.main).sink { [weak self] in self?.itemChanged($0) }
        itemEnd = NotificationCenter.default.publisher(for: AVPlayerItem.didPlayToEndTimeNotification, object: item)
            .receive(on: DispatchQueue.main).sink { [weak self] _ in self?.finished() }
        player.pause()
        player.replaceCurrentItem(with: item)
        save()
        publishNowPlaying()
    }

    private func itemChanged(_ status: AVPlayerItem.Status) {
        switch status {
        case .readyToPlay:
            if let seconds = player.currentItem?.duration.seconds, seconds.isFinite { clock.durationMs = Int(seconds * 1000) }
            let start = startAtMs ?? 0
            startAtMs = nil
            if start > 0 { seek(to: start) }
            if playing { startAudio() }
            publishNowPlaying()
        case .failed:
            failed = true
            playing = false
            publishNowPlaying()
        default: break
        }
    }

    /// The lesson played to its end: mark it and go on to the next one.
    private func finished() {
        guard let lesson = current else { return }
        setDone(lesson, true)
        if let next = neighbour(1) {
            load(next, at: 0, play: true)
        } else {
            playing = false
            ab = AbLoop()
            seek(to: 0)
        }
    }

    private func neighbour(_ step: Int) -> LessonVersion? {
        current.flatMap { library.neighbour(of: $0, by: step, narrator: narrator) }
    }

    var hasPrevious: Bool { neighbour(-1) != nil }
    var hasNext: Bool { neighbour(1) != nil }

    func step(_ by: Int) {
        guard let lesson = neighbour(by) else { return }
        load(lesson, at: 0, play: playing)
    }

    // MARK: Controls

    func togglePlay() { setPlaying(!playing) }

    func setPlaying(_ on: Bool) {
        guard current != nil, !failed, on != playing else { return }
        playing = on
        if !on { player.pause() } else if startAtMs == nil { startAudio() }
        save()
        publishNowPlaying()
    }

    private func startAudio() {
        player.defaultRate = speed
        player.play()
    }

    func skip(_ ms: Int) { seek(to: clock.positionMs + ms) }

    func play(from segment: Segment) {
        seek(to: segment.startMs)
        setPlaying(true)
    }

    func seek(to ms: Int) {
        guard current != nil else { return }
        let target = min(max(ms, 0), max(clock.durationMs - 100, 0))
        show(target)
        if startAtMs != nil {
            startAtMs = target
        } else {
            seeksInFlight += 1
            player.seek(to: CMTime(value: CMTimeValue(target), timescale: 1000), toleranceBefore: .zero, toleranceAfter: .zero) { [weak self] _ in
                DispatchQueue.main.async { self?.seeksInFlight -= 1 }
            }
        }
        save()
        publishNowPlaying()
    }

    func changeSpeed(up: Bool) {
        speed = stepSpeed(speed, up: up)
        store.speed = speed
        player.defaultRate = speed
        if playing, startAtMs == nil { player.rate = speed }
        publishNowPlaying()
    }

    func changeVolume(up: Bool) {
        volume = min(max(volume + (up ? 1 : -1), 0), Self.maxVolume)
        store.volume = volume
        player.volume = Float(volume) / Float(Self.maxVolume)
    }

    func markAb() {
        guard current != nil else { return }
        ab.mark(clock.positionMs)
    }

    /// Switches the course's narrator; a course lesson that is open carries on at the same line.
    func setNarrator(_ new: Narrator) {
        guard new != narrator else { return }
        narrator = new
        store.narrator = new
        guard let old = current, !old.words else { return }
        let wanted = library.version(old.number, narrator: new)
        guard wanted != old else { return }
        let position = mapPosition(from: segments, to: library.transcript(wanted), positionMs: clock.positionMs)
        load(wanted, at: position, play: playing)
    }

    // MARK: Completed

    func isDone(_ lesson: LessonVersion) -> Bool { (lesson.words ? completedWords : completed).contains(lesson.number) }

    func setDone(_ lesson: LessonVersion, _ done: Bool) {
        func change(_ set: inout Set<Int>) { if done { set.insert(lesson.number) } else { set.remove(lesson.number) } }
        if lesson.words {
            change(&completedWords)
            store.completedWords = completedWords
        } else {
            change(&completed)
            store.completed = completed
        }
    }

    // MARK: Position

    private func tick(_ time: CMTime) {
        // Until a seek lands the player still reports the old place.
        guard startAtMs == nil, seeksInFlight == 0, current != nil, time.isNumeric else { return }
        let ms = Int(time.seconds * 1000)
        if let a = ab.jump(at: ms) { return seek(to: a) }
        show(ms)
        if abs(ms - savedAtMs) >= Self.saveEveryMs { save() }
    }

    private func show(_ ms: Int) {
        if clock.positionMs != ms { clock.positionMs = ms }
        let line = activeSegmentIndex(segments, at: ms)
        if line != activeLine { activeLine = line }
    }

    func save() {
        guard let lesson = current else { return }
        savedAtMs = clock.positionMs
        store.resume = (lesson, clock.positionMs)
    }

    // MARK: The Mac's media keys, AirPods and the Now Playing widget

    private func connectMediaKeys() {
        let center = MPRemoteCommandCenter.shared()
        func on(_ command: MPRemoteCommand, _ action: @escaping (PlayerModel) -> Void) {
            command.addTarget { [weak self] _ in
                guard let self, self.current != nil else { return .noActionableNowPlayingItem }
                DispatchQueue.main.async { action(self) }
                return .success
            }
        }
        on(center.playCommand) { $0.setPlaying(true) }
        on(center.pauseCommand) { $0.setPlaying(false) }
        on(center.togglePlayPauseCommand) { $0.togglePlay() }
        on(center.previousTrackCommand) { $0.step(-1) }
        on(center.nextTrackCommand) { $0.step(1) }
        center.changePlaybackPositionCommand.addTarget { [weak self] event in
            guard let self, let event = event as? MPChangePlaybackPositionCommandEvent else { return .commandFailed }
            DispatchQueue.main.async { self.seek(to: Int(event.positionTime * 1000)) }
            return .success
        }
    }

    private func publishNowPlaying() {
        let info = MPNowPlayingInfoCenter.default()
        info.nowPlayingInfo = [
            MPMediaItemPropertyTitle: title,
            MPMediaItemPropertyAlbumTitle: subtitle,
            MPMediaItemPropertyPlaybackDuration: Double(clock.durationMs) / 1000,
            MPNowPlayingInfoPropertyElapsedPlaybackTime: Double(clock.positionMs) / 1000,
            MPNowPlayingInfoPropertyPlaybackRate: playing ? Double(speed) : 0,
            MPNowPlayingInfoPropertyDefaultPlaybackRate: Double(speed),
        ]
        info.playbackState = playing ? .playing : .paused
    }
}
