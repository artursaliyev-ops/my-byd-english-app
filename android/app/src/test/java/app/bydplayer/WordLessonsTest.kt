package app.bydplayer

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class WordLessonsTest {
    @Test fun wordLessonFilesAreReadApartFromCourseFiles() {
        assertEquals(WordFile(12, json = false), parseWordFileName("Words_12.mp3"))
        assertEquals(WordFile(12, json = true), parseWordFileName("Words_12.json"))
        assertEquals(WordFile(7, json = false), parseWordFileName("words_07.MP3"))
        assertNull(parseWordFileName("Words_12.uz.mp3"))
        assertNull(parseWordFileName("Pimsleur_I_12.mp3"))
        assertNull(parseLessonFileName("Words_12.mp3"))
    }

    @Test fun wordLessonsHaveIdsApartFromCourseNumbers() {
        val w = LessonVersion.word(12)
        assertEquals("w12", w.mediaId)
        assertEquals("Words_12", w.transcriptId)
        assertEquals(w, LessonVersion.of("w12"))
        assertEquals(LessonVersion(12, uzbek = false), LessonVersion.of("12"))
        assertEquals(LessonVersion(12, uzbek = true), LessonVersion.of("12.uz"))
        assertTrue(w != LessonVersion(12, uzbek = true))
        assertNull(LessonVersion.of("wx"))
    }

    @Test fun listRowComesFromTheTranscript() {
        val json = """{"id":"Words_12","title":"12 · 1.5 Grammar 1","words":12,"duration":702.4,
            |"segments":[{"start":0.5,"end":2.0,"text":"Bu darsda 12 ta yangi soʻz oʻrganamiz.","lang":"uz"}]}""".trimMargin()
        assertEquals(WordLessonInfo("12 · 1.5 Grammar 1", 12, 702_400), parseWordLessonInfo(json, 12))
        assertEquals("07 · Words", parseWordLessonInfo("""{"segments":[]}""", 7).title)
    }

    @Test fun pausesInAWordLessonAnswerTheEnglishAfterThem() {
        val json = """{"segments":[
            |{"start":0.5,"end":1.5,"text":"Tinglang va takrorlang.","lang":"uz"},
            |{"start":2.1,"end":3.0,"text":"avoid","lang":"en"},
            |{"start":5.5,"end":6.0,"text":"avoid","lang":"en"},
            |{"start":6.6,"end":8.0,"text":"Men bundan qochaman.","lang":"uz"},
            |{"start":10.5,"end":12.0,"text":"I avoid it.","lang":"en"}]}""".trimMargin()
        val pauses = speakingPauses(parseTranscript(json))
        assertEquals(listOf(2, 4), pauses.map { it.compareIndex })
        assertTrue(pauses.all { it.kind == AttemptKind.Answer })
    }
}
