package app.bydplayer

/** Who explains the lessons: the course-wide "Narrator" setting. Lessons without an Uzbek file play in Russian. */
enum class Narrator { Uzbek, Russian }

/**
 * The lesson that plays: a course lesson by its 1-90 number and whether the narrator speaks
 * Uzbek, or a Word lesson by its own running number ([words]; always Uzbek). The player's media
 * id carries it ("1", "1.uz" or "w12").
 */
data class LessonVersion(val number: Int, val uzbek: Boolean, val words: Boolean = false) {
    val mediaId get() = when {
        words -> "$WORDS$number"
        uzbek -> "$number$UZ"
        else -> "$number"
    }

    /** The transcript and the Attempts folder: "I_01", "I_01.uz" or "Words_12". */
    val transcriptId: String? get() = when {
        words -> wordLessonId(number)
        else -> transcriptId(number)?.let { if (uzbek) "$it$UZ" else it }
    }

    companion object {
        fun word(number: Int) = LessonVersion(number, uzbek = true, words = true)

        fun of(mediaId: String?): LessonVersion? {
            val id = mediaId ?: return null
            if (id.startsWith(WORDS)) return id.removePrefix(WORDS).toIntOrNull()?.let(::word)
            val uzbek = id.endsWith(UZ)
            val number = id.removeSuffix(UZ).toIntOrNull() ?: return null
            return LessonVersion(number, uzbek)
        }
    }
}

private const val UZ = ".uz"
private const val WORDS = "w"

/**
 * Where to carry on in the other version of a lesson ([to]) from [positionMs] in [from]: at the
 * same line. The two transcripts list the same lines in the same order, only the narrator's
 * lines differ in length. Inside an English line or the pause after it, the offset is kept (the
 * English audio is the same); inside a narrator's line, its start. Transcripts that don't line up
 * fall back to the same share of the lesson.
 */
fun mapPosition(from: List<Segment>, to: List<Segment>, positionMs: Long): Long {
    if (from.isEmpty() || to.isEmpty()) return 0L
    if (from.size != to.size) {
        val share = positionMs.toDouble() / from.last().endMs.coerceAtLeast(1)
        return (share * to.last().endMs).toLong().coerceAtLeast(0L)
    }
    val i = activeSegmentIndex(from, positionMs)
    if (i < 0) return (to[0].startMs * positionMs / from[0].startMs.coerceAtLeast(1)).coerceIn(0L, to[0].startMs)
    if (!from[i].english) return to[i].startMs
    val next = to.getOrNull(i + 1)?.startMs ?: (to[i].endMs + (positionMs - from[i].startMs))
    return (to[i].startMs + positionMs - from[i].startMs).coerceAtMost(next - 1)
}
