package app.bydplayer

/** Who explains the lessons: the course-wide "Narrator" setting. Lessons without an Uzbek file play in Russian. */
enum class Narrator { Uzbek, Russian }

/**
 * The version of a lesson that plays: its 1-90 course number and whether the narrator speaks
 * Uzbek. The player's media id carries it ("1" or "1.uz").
 */
data class LessonVersion(val number: Int, val uzbek: Boolean) {
    val mediaId get() = if (uzbek) "$number$UZ" else "$number"

    /** The transcript asset and the Attempts folder: "I_01" or "I_01.uz". */
    val transcriptId: String? get() = transcriptId(number)?.let { if (uzbek) "$it$UZ" else it }

    companion object {
        fun of(mediaId: String?): LessonVersion? {
            val id = mediaId ?: return null
            val uzbek = id.endsWith(UZ)
            val number = id.removeSuffix(UZ).toIntOrNull() ?: return null
            return LessonVersion(number, uzbek)
        }
    }
}

private const val UZ = ".uz"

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
