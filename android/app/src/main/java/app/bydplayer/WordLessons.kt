package app.bydplayer

import android.content.Context
import android.net.Uri
import org.json.JSONObject

/**
 * A Word lesson found in the picked folder: `Words_NN.mp3` with its transcript `Words_NN.json`
 * beside it (spec "Word lessons" §6, §8). [number] is the Word lesson's own running number,
 * apart from the 1-90 course numbers. Title, word count and length come from the JSON.
 */
data class WordLesson(
    val number: Int,
    val title: String,
    val words: Int,
    val durationMs: Long,
    val mp3: Uri,
    val json: Uri,
) {
    val version get() = LessonVersion.word(number)
}

/** A Word lesson file name read: its number and whether it is the transcript (json) or the audio (mp3). */
data class WordFile(val number: Int, val json: Boolean)

// Words_12.mp3 and Words_12.json. The course regex (LESSON_FILE) doesn't match these.
private val WORDS_FILE = Regex("""^Words_(\d{1,3})\.(mp3|json)$""", RegexOption.IGNORE_CASE)

/** Reads a Word lesson file name, or returns null if it isn't one. */
fun parseWordFileName(name: String): WordFile? {
    val m = WORDS_FILE.matchEntire(name.trim()) ?: return null
    return WordFile(m.groupValues[1].toInt(), json = m.groupValues[2].equals("json", ignoreCase = true))
}

/** The transcript id and Attempts folder of Word lesson [number]: "Words_12". */
fun wordLessonId(number: Int) = "Words_%02d".format(number)

/** What the lesson list shows of a Word lesson, read from its transcript JSON. */
data class WordLessonInfo(val title: String, val words: Int, val durationMs: Long)

fun parseWordLessonInfo(json: String, number: Int): WordLessonInfo {
    val o = JSONObject(json)
    val segments = o.optJSONArray("segments")
    val lastEnd = segments?.takeIf { it.length() > 0 }?.getJSONObject(segments.length() - 1)?.optDouble("end") ?: 0.0
    return WordLessonInfo(
        title = o.optString("title").ifBlank { "%02d · Words".format(number) },
        words = o.optInt("words"),
        durationMs = (o.optDouble("duration", lastEnd) * 1000).toLong(),
    )
}

/**
 * Where each Word lesson's transcript is, as the last scan of the folder found it. Word lesson
 * transcripts are read from the folder (course ones are app assets), so the player and the
 * recorder look the file up here.
 */
object WordTranscripts {
    @Volatile
    private var byNumber: Map<Int, Uri> = emptyMap()

    fun update(lessons: List<WordLesson>) {
        byNumber = lessons.associate { it.number to it.json }
    }

    fun load(context: Context, number: Int): List<Segment>? {
        val uri = byNumber[number] ?: return null
        return runCatching {
            context.contentResolver.openInputStream(uri)!!.bufferedReader().use { parseTranscript(it.readText()) }
        }.getOrNull()
    }
}
