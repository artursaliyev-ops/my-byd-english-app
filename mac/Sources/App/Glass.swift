import SwiftUI

// The car app's UI6 glass look (docs/ui6-glass-spec.md), sized for a mouse.
// The Command Line Tools have no SwiftUI macro plugin, so @State isn't available here:
// view-local state lives in small ObservableObjects instead.

enum Ui6 {
    static let blue = Color(red: 0x33 / 255, green: 0x88 / 255, blue: 1)
    static let bluePressed = Color(red: 0x2B / 255, green: 0x74 / 255, blue: 0xD9 / 255)
    static let glass = Color.white.opacity(0.10)
    static let glassHover = Color.white.opacity(0.15)
    static let glassPressed = Color.white.opacity(0.20)
    static let outline = Color.white.opacity(0.15)
    static let done = Color(red: 0x6F / 255, green: 0xD0 / 255, blue: 0x8C / 255)
    static let text = Color.white
    static let secondary = Color.white.opacity(0.70)
    static let disabled = Color.white.opacity(0.35)
    static let radius: CGFloat = 10
}

/// The desktop, blurred, behind the whole window.
struct Backdrop: NSViewRepresentable {
    func makeNSView(context: Context) -> NSVisualEffectView {
        let view = NSVisualEffectView()
        view.material = .hudWindow
        view.blendingMode = .behindWindow
        view.state = .active
        return view
    }

    func updateNSView(_ view: NSVisualEffectView, context: Context) {}
}

final class Hover: ObservableObject { @Published var on = false }

/// A glass control: lighter under the pointer and while pressed, or BYD blue when `blue`.
struct GlassStyle: ButtonStyle {
    var blue = false
    var radius = Ui6.radius

    func makeBody(configuration: Configuration) -> some View { Fill(configuration: configuration, blue: blue, radius: radius) }

    private struct Fill: View {
        let configuration: Configuration
        let blue: Bool
        let radius: CGFloat
        @StateObject private var hover = Hover()

        var body: some View {
            let pressed = configuration.isPressed
            configuration.label
                .foregroundStyle(Ui6.text)
                .background(blue ? (pressed ? Ui6.bluePressed : Ui6.blue) : pressed ? Ui6.glassPressed : hover.on ? Ui6.glassHover : Ui6.glass,
                            in: RoundedRectangle(cornerRadius: radius))
                .contentShape(RoundedRectangle(cornerRadius: radius))
                .onHover { hover.on = $0 }
                .animation(.easeOut(duration: 0.12), value: hover.on)
        }
    }
}

/// A control with no glass behind it: just the glyph, which dims while pressed.
struct BareStyle: ButtonStyle {
    var active = false

    func makeBody(configuration: Configuration) -> some View { Glyph(configuration: configuration, active: active) }

    private struct Glyph: View {
        let configuration: Configuration
        let active: Bool
        @Environment(\.isEnabled) private var enabled
        @StateObject private var hover = Hover()

        var body: some View {
            configuration.label
                .foregroundStyle(!enabled ? Ui6.disabled : active ? Ui6.blue : Ui6.text)
                .opacity(configuration.isPressed ? 0.5 : 1)
                .background(enabled && hover.on ? Ui6.glass : .clear, in: RoundedRectangle(cornerRadius: Ui6.radius))
                .contentShape(Rectangle())
                .onHover { hover.on = $0 }
        }
    }
}

/// A segmented control on a glass track; the selected segment is blue.
struct Segmented<Value: Hashable>: View {
    let options: [(value: Value, label: String)]
    let selected: Value
    var height: CGFloat = 40
    let onSelect: (Value) -> Void

    var body: some View {
        HStack(spacing: 0) {
            ForEach(options, id: \.value) { option in
                let isSelected = option.value == selected
                Button { onSelect(option.value) } label: {
                    Text(option.label)
                        .font(.system(size: 14, weight: isSelected ? .semibold : .regular))
                        .lineLimit(1)
                        .foregroundStyle(Ui6.text)
                        .padding(.horizontal, 12)
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                        .background(isSelected ? Ui6.blue : .clear, in: RoundedRectangle(cornerRadius: Ui6.radius - 2))
                        .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .accessibilityAddTraits(isSelected ? .isSelected : [])
            }
        }
        .padding(3)
        .frame(height: height)
        .background(Ui6.glass, in: RoundedRectangle(cornerRadius: Ui6.radius))
        .animation(.easeInOut(duration: 0.15), value: selected)
    }
}

struct NarratorPicker: View {
    @ObservedObject var model: PlayerModel

    var body: some View {
        Segmented(options: Narrator.allCases.map { ($0, $0.rawValue) }, selected: model.narrator, height: 36, onSelect: model.setNarrator)
            .fixedSize(horizontal: true, vertical: false)
            .help("Narrator: the language that explains the course lessons")
            .accessibilityLabel("Narrator")
    }
}
