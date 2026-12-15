package app.bydplayer

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class TranscriptTest {
    @Test fun transcriptIdMapsCourseNumberToLevelFile() {
        assertEquals("I_01", transcriptId(1))
        assertEquals("I_30", transcriptId(30))
        assertEquals("II_01", transcriptId(31))
        assertEquals("III_30", transcriptId(90))
        assertNull(transcriptId(0))
        assertNull(transcriptId(91))
    }

    private val segs = listOf(
        Segment(4_000, 11_000, "a", false),
        Segment(11_000, 14_000, "b", true),
        Segment(15_000, 17_000, "c", true),
    )

    @Test fun beforeFirstSegmentNothingIsActive() {
        assertEquals(-1, activeSegmentIndex(segs, 0))
        assertEquals(-1, activeSegmentIndex(segs, 3_999))
        assertEquals(-1, activeSegmentIndex(emptyList(), 5_000))
    }

    @Test fun activeIsLastStartedSegment() {
        assertEquals(0, activeSegmentIndex(segs, 4_000))
        assertEquals(0, activeSegmentIndex(segs, 10_999))
        assertEquals(1, activeSegmentIndex(segs, 11_000))
        // In the pause between b and c, b stays lit.
        assertEquals(1, activeSegmentIndex(segs, 14_500))
        assertEquals(2, activeSegmentIndex(segs, 15_000))
        assertEquals(2, activeSegmentIndex(segs, 999_000))
    }

    @Test fun uzbekLinesAreMarked() {
        val s = parseTranscript("""{"segments":[{"start":0.1,"end":1,"text":"Tinglang.","lang":"uz"},{"start":1.5,"end":2,"text":"Hi.","lang":"en"}]}""")
        assertEquals(listOf(true, false), s.map { it.uzbek })
        assertEquals(listOf(false, true), s.map { it.english })
    }

    @Test fun switchingTheNarratorCarriesOnAtTheSameLine() {
        val ru = listOf(Segment(0, 8_000, "Слушайте.", false), Segment(9_000, 11_000, "Hello.", true), Segment(14_000, 20_000, "Скажите.", false))
        val uz = listOf(Segment(0, 5_000, "Tinglang.", false, true), Segment(6_000, 8_000, "Hello.", true), Segment(11_000, 14_000, "Ayting.", false, true))
        // Inside a narrator's line: that line's start.
        assertEquals(11_000, mapPosition(ru, uz, 16_000))
        assertEquals(0, mapPosition(uz, ru, 3_000))
        // Inside an English line or the pause after it: the same offset.
        assertEquals(7_000, mapPosition(ru, uz, 10_000))
        assertEquals(12_500, mapPosition(uz, ru, 9_500))
        assertEquals(10_900, mapPosition(ru, uz, 13_900))
        // Never past the next line's start, when the other version's pause is shorter.
        val uzShortPause = uz.toMutableList().also { it[2] = Segment(10_000, 13_000, "Ayting.", false, true) }
        assertEquals(9_999, mapPosition(ru, uzShortPause, 13_900))
    }
}
