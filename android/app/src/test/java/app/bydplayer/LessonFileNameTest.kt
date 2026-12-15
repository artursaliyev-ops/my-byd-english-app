package app.bydplayer

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Assert.assertNull
import org.junit.Test

class LessonFileNameTest {
    @Test fun levelsMapToCourseNumbers() {
        assertEquals(LessonFile(Level.I, 1, uzbek = false), parseLessonFileName("Pimsleur_I_01.mp3"))
        assertEquals(LessonFile(Level.I, 30, uzbek = false), parseLessonFileName("Pimsleur_I_30.mp3"))
        assertEquals(LessonFile(Level.II, 31, uzbek = false), parseLessonFileName("Pimsleur_II_01.mp3"))
        assertEquals(LessonFile(Level.III, 90, uzbek = false), parseLessonFileName("pimsleur_iii_30.MP3"))
    }

    @Test fun uzbekFilesAreTheSameLessonsUzbekVersion() {
        assertEquals(LessonFile(Level.I, 1, uzbek = true), parseLessonFileName("Pimsleur_I_01.uz.mp3"))
        assertEquals(LessonFile(Level.III, 90, uzbek = true), parseLessonFileName("pimsleur_iii_30.UZ.mp3"))
        assertNull(parseLessonFileName("Pimsleur_I_01.ru.mp3"))
        assertNull(parseLessonFileName("Pimsleur_I_01.uz.json"))
    }

    @Test fun ignoresOtherFiles() {
        assertNull(parseLessonFileName("Pimsleur_Reading_Lesson_01.mp3"))
        assertNull(parseLessonFileName("Pimsleur_I_01.doc"))
        assertNull(parseLessonFileName("Pimsleur_IIII_01.mp3"))
        assertNull(parseLessonFileName("Pimsleur_I_31.mp3"))
        assertNull(parseLessonFileName("Pimsleur_I_00.mp3"))
        assertNull(parseLessonFileName("._Pimsleur_I_01.mp3"))
    }

    @Test fun narratorPicksTheVersionWithRussianAsFallback() {
        assertTrue(playsUzbek(Narrator.Uzbek, hasRussian = true, hasUzbek = true))
        assertFalse(playsUzbek(Narrator.Russian, hasRussian = true, hasUzbek = true))
        assertFalse(playsUzbek(Narrator.Uzbek, hasRussian = true, hasUzbek = false))
        assertTrue(playsUzbek(Narrator.Russian, hasRussian = false, hasUzbek = true))
    }

    @Test fun mediaIdCarriesTheVersion() {
        assertEquals("1", LessonVersion(1, uzbek = false).mediaId)
        assertEquals("1.uz", LessonVersion(1, uzbek = true).mediaId)
        assertEquals(LessonVersion(90, uzbek = true), LessonVersion.of("90.uz"))
        assertEquals(LessonVersion(31, uzbek = false), LessonVersion.of("31"))
        assertNull(LessonVersion.of("x.uz"))
        assertNull(LessonVersion.of(null))
        assertEquals("I_01.uz", LessonVersion(1, uzbek = true).transcriptId)
        assertEquals("III_30", LessonVersion(90, uzbek = false).transcriptId)
    }
}
