package app.bydplayer

import android.content.Context
import android.net.Uri
import android.provider.DocumentsContract

/** Pimsleur level I, II or III. Each holds 30 lessons; lesson numbers run 1-90 across them. */
enum class Level(val roman: String, val first: Int) {
    I("I", 1), II("II", 31), III("III", 61);

    val last get() = first + LESSONS_PER_LEVEL - 1
    val label get() = "$roman  ($first–$last)"
}

const val LESSONS_PER_LEVEL = 30

/**
 * One lesson found in the picked folder: its Russian mp3, its Uzbek one (`.uz.mp3`), or both.
 * [number] is the 1-90 course number.
 */
data class Lesson(val level: Level, val number: Int, val ruUri: Uri?, val uzUri: Uri?) {
    val title get() = "Lesson $number"

    /** Uzbek when the narrator setting asks for it and the file is there, or when it is the only file. */
    fun playsUzbek(narrator: Narrator) = playsUzbek(narrator, hasRussian = ruUri != null, hasUzbek = uzUri != null)

    fun version(narrator: Narrator) = LessonVersion(number, playsUzbek(narrator))

    fun uri(uzbek: Boolean): Uri = if (uzbek) uzUri!! else ruUri!!
}

/** Uzbek when the narrator setting asks for it and the file is there, or when it is the only file. */
fun playsUzbek(narrator: Narrator, hasRussian: Boolean, hasUzbek: Boolean) =
    hasUzbek && (narrator == Narrator.Uzbek || !hasRussian)

/** A lesson file name read: its level, 1-90 course number, and whether it is the Uzbek version. */
data class LessonFile(val level: Level, val number: Int, val uzbek: Boolean)

/** [wordLessons]: newest (highest number) first. */
data class LibraryScan(val lessons: List<Lesson>, val duplicates: Int, val wordLessons: List<WordLesson> = emptyList()) {
    fun byLevel(level: Level) = lessons.filter { it.level == level }

    val isEmpty get() = lessons.isEmpty() && wordLessons.isEmpty()
}

// Pimsleur_I_01.mp3 .. Pimsleur_III_30.mp3, and the Uzbek Pimsleur_I_01.uz.mp3 beside them.
// The number in the file is 1-30 within the level.
// Reading Lessons (Pimsleur_Reading_Lesson_NN.mp3) are out of scope and don't match.
private val LESSON_FILE = Regex("""^Pimsleur_(I{1,3})_(\d{1,2})(\.uz)?\.mp3$""", RegexOption.IGNORE_CASE)

/** Reads a lesson file name, or returns null if it isn't one. */
fun parseLessonFileName(name: String): LessonFile? {
    val m = LESSON_FILE.matchEntire(name.trim()) ?: return null
    val level = Level.valueOf(m.groupValues[1].uppercase())
    val inLevel = m.groupValues[2].toInt()
    if (inLevel !in 1..LESSONS_PER_LEVEL) return null
    return LessonFile(level, level.first + inLevel - 1, uzbek = m.groupValues[3].isNotEmpty())
}

/**
 * Walks the picked SAF tree (a few levels deep, so the user can pick either the course
 * folder or one of its I/II/III subfolders) and collects the lesson mp3s, sorted 1-90. A lesson's
 * Russian and Uzbek files make one lesson, not a duplicate. Word lessons (`Words_NN.mp3`) are
 * collected too, each only when its `Words_NN.json` sits beside it; their JSON is read for the title.
 * Throws if the tree can't be listed (permission lost, USB stick removed).
 */
fun scanLibrary(context: Context, tree: Uri): LibraryScan {
    val ru = mutableMapOf<Int, Uri>()
    val uz = mutableMapOf<Int, Uri>()
    val levels = mutableMapOf<Int, Level>()
    val wordMp3 = mutableMapOf<Int, Pair<String, Uri>>()
    val wordJson = mutableMapOf<Pair<String, Int>, Uri>()
    var duplicates = 0
    var visited = 0
    fun walk(docId: String, depth: Int) {
        val children = DocumentsContract.buildChildDocumentsUriUsingTree(tree, docId)
        val cursor = context.contentResolver.query(
            children,
            arrayOf(
                DocumentsContract.Document.COLUMN_DOCUMENT_ID,
                DocumentsContract.Document.COLUMN_DISPLAY_NAME,
                DocumentsContract.Document.COLUMN_MIME_TYPE,
            ),
            null, null, null,
        ) ?: error("Folder can't be listed")
        cursor.use { c ->
            while (c.moveToNext() && visited < 5000) {
                visited++
                val id = c.getString(0)
                val name = c.getString(1) ?: continue
                if (c.getString(2) == DocumentsContract.Document.MIME_TYPE_DIR) {
                    if (depth < 4) walk(id, depth + 1)
                    continue
                }
                val word = parseWordFileName(name)
                if (word != null) {
                    val uri = DocumentsContract.buildDocumentUriUsingTree(tree, id)
                    when {
                        word.json -> wordJson[docId to word.number] = uri
                        word.number in wordMp3 -> duplicates++
                        else -> wordMp3[word.number] = docId to uri
                    }
                    continue
                }
                val file = parseLessonFileName(name) ?: continue
                val found = if (file.uzbek) uz else ru
                if (file.number in found) {
                    duplicates++
                } else {
                    found[file.number] = DocumentsContract.buildDocumentUriUsingTree(tree, id)
                    levels[file.number] = file.level
                }
            }
        }
    }
    walk(DocumentsContract.getTreeDocumentId(tree), 0)
    val lessons = levels.keys.sorted().map { n -> Lesson(levels.getValue(n), n, ru[n], uz[n]) }
    val words = wordMp3.mapNotNull { (n, found) ->
        val (folder, mp3) = found
        val json = wordJson[folder to n] ?: return@mapNotNull null
        val info = runCatching {
            context.contentResolver.openInputStream(json)!!.bufferedReader().use { parseWordLessonInfo(it.readText(), n) }
        }.getOrNull() ?: return@mapNotNull null
        WordLesson(n, info.title, info.words, info.durationMs, mp3, json)
    }.sortedByDescending { it.number }
    WordTranscripts.update(words)
    return LibraryScan(lessons, duplicates, words)
}

/** Human-readable folder name for a tree URI, e.g. "Music/Pimsleur_I". */
fun treeLabel(tree: Uri): String =
    runCatching { DocumentsContract.getTreeDocumentId(tree).substringAfter(':').ifEmpty { "/" } }
        .getOrDefault(tree.toString())
