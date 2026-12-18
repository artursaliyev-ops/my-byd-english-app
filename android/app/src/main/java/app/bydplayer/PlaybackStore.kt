package app.bydplayer

import android.content.Context
import androidx.core.content.edit

/** Where to resume (lesson version + position in it) and the chosen speed. Written by [PlaybackService]. */
class PlaybackStore(context: Context) {
    private val prefs = context.applicationContext.getSharedPreferences("playback", Context.MODE_PRIVATE)

    data class Resume(val lesson: LessonVersion, val positionMs: Long)

    fun resume(): Resume? {
        val number = prefs.getInt(KEY_LESSON, 0).takeIf { it > 0 } ?: return null
        val lesson = if (prefs.getBoolean(KEY_WORDS, false)) LessonVersion.word(number) else LessonVersion(number, prefs.getBoolean(KEY_UZBEK, false))
        return Resume(lesson, prefs.getLong(KEY_POSITION, 0L))
    }

    fun saveResume(lesson: LessonVersion, positionMs: Long) {
        prefs.edit {
            putInt(KEY_LESSON, lesson.number).putBoolean(KEY_UZBEK, lesson.uzbek).putBoolean(KEY_WORDS, lesson.words).putLong(KEY_POSITION, positionMs.coerceAtLeast(0L))
        }
    }

    fun speed(): Float = prefs.getFloat(KEY_SPEED, 1f)

    fun saveSpeed(speed: Float) {
        prefs.edit { putFloat(KEY_SPEED, speed) }
    }

    private companion object {
        const val KEY_LESSON = "lesson"
        const val KEY_UZBEK = "uzbek"
        const val KEY_WORDS = "words"
        const val KEY_POSITION = "position_ms"
        const val KEY_SPEED = "speed"
    }
}
