package app.bydplayer

import android.content.Context
import android.net.Uri
import android.util.Log
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.animation.animateColorAsState
import androidx.compose.foundation.background
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.layout.height
import androidx.compose.material3.LocalContentColor
import androidx.compose.foundation.border
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

private const val TAG = "BydLibrary"

sealed interface LibraryUi {
    data object NoFolder : LibraryUi
    data object AccessLost : LibraryUi
    data object Scanning : LibraryUi
    data class Failed(val message: String) : LibraryUi
    data class Ready(val scan: LibraryScan) : LibraryUi
}

/**
 * The picked folder, its scan and the completed marks. Held by the app (not the library
 * screen) so the scan survives a trip to the player and resume can look lessons up in it.
 * Completed marks follow [LibraryStore], which the playback service also writes.
 */
class LibraryModel(context: Context, private val scope: CoroutineScope) {
    private val app = context.applicationContext
    val store = LibraryStore(app)

    var folder by mutableStateOf(store.folder())
        private set
    var ui by mutableStateOf(
        when {
            folder != null -> LibraryUi.Scanning
            store.folderAccessLost() -> LibraryUi.AccessLost
            else -> LibraryUi.NoFolder
        },
    )
        private set
    var completed by mutableStateOf(store.completed())
        private set
    var completedWords by mutableStateOf(store.completedWords())
        private set

    // Kept in a field: SharedPreferences holds change listeners weakly.
    private val completedListener = store.onCompletedChanged {
        completed = store.completed()
        completedWords = store.completedWords()
    }

    init {
        folder?.let(::rescan)
    }

    fun rescan() {
        folder?.let(::rescan)
    }

    private fun rescan(tree: Uri) {
        ui = LibraryUi.Scanning
        scope.launch {
            ui = withContext(Dispatchers.IO) {
                runCatching { scanLibrary(app, tree) }.fold(
                    { LibraryUi.Ready(it) },
                    {
                        Log.w(TAG, "Scan failed", it)
                        LibraryUi.Failed("Can't read the folder. Is the USB stick plugged in?")
                    },
                )
            }
        }
    }

    /** Keeps access to a newly picked folder and scans it. Fails if the grant can't be kept. */
    fun pick(uri: Uri): Result<Unit> = runCatching { store.setFolder(uri) }.onSuccess {
        folder = uri
        rescan(uri)
    }

    fun toggleDone(lesson: Lesson) = store.setCompleted(lesson.number, lesson.number !in completed)

    fun toggleDone(lesson: WordLesson) = store.setCompleted(lesson.version, lesson.number !in completedWords)
}

/**
 * First screen: asks for the lesson folder once (SAF tree picker, permission persisted),
 * then lists the I/II/III lessons and the Word lessons found there with completed marks.
 * Tap a lesson to play it; long-press to toggle its completed mark.
 */
@Composable
fun LibraryScreen(
    model: LibraryModel,
    nowPlaying: LessonVersion?,
    narrator: Narrator,
    onOpenPlayer: () -> Unit,
    onOpenSettings: () -> Unit,
    onPlayWords: (lesson: WordLesson, all: List<WordLesson>) -> Unit,
    onPlay: (lesson: Lesson, all: List<Lesson>) -> Unit,
) {
    val folder = model.folder
    val completed = model.completed
    var pickerError by remember { mutableStateOf<String?>(null) }
    val rescan = { model.rescan() }

    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        model.pick(uri)
            .onSuccess { pickerError = null }
            .onFailure {
                Log.w(TAG, "Can't keep access to $uri", it)
                pickerError = "This folder can't be used. Pick a folder inside the drive, not the drive itself."
            }
    }
    val pickFolder = {
        runCatching { picker.launch(null) }.onFailure {
            // The car's picker reaches its SD card (ticket "Check that the folder picker reaches a
            // USB stick on the car"); no fallback is planned if a head unit has none.
            Log.w(TAG, "Picker failed to open", it)
            pickerError = "The folder picker isn't available on this device."
        }
        Unit
    }

    when (val state = model.ui) {
        LibraryUi.NoFolder -> Message(
            title = "Choose your lesson folder",
            body = "Copy the Pimsleur I, II and III mp3 files into a folder on the USB stick or this device, " +
                "then choose that folder. The drive itself can't be chosen, so use a folder inside it.",
            action = "Choose folder",
            onAction = pickFolder,
            error = pickerError,
        )
        LibraryUi.AccessLost -> Message(
            title = "Folder access was lost",
            body = "Choose the lesson folder again to keep listening.",
            action = "Choose folder",
            onAction = pickFolder,
            error = pickerError,
        )
        LibraryUi.Scanning -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
            Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(24.dp)) {
                CircularProgressIndicator(Modifier.padding(8.dp))
                Text("Looking for lessons…", style = MaterialTheme.typography.titleLarge)
            }
        }
        is LibraryUi.Failed -> Message(
            title = "Lessons unavailable",
            body = state.message,
            action = "Try again",
            onAction = rescan,
            secondary = "Choose another folder",
            onSecondary = pickFolder,
            error = pickerError,
        )
        is LibraryUi.Ready -> if (state.scan.isEmpty) {
            Message(
                title = "No lessons in this folder",
                body = "Looked in ${folder?.let(::treeLabel)} for files named like Pimsleur_I_01.mp3 or Words_01.mp3 and found none.",
                action = "Choose another folder",
                onAction = pickFolder,
                secondary = "Scan again",
                onSecondary = rescan,
                error = pickerError,
            )
        } else {
            LessonList(
                scan = state.scan,
                folderLabel = folder?.let(::treeLabel).orEmpty(),
                completed = completed,
                completedWords = model.completedWords,
                nowPlaying = nowPlaying,
                narrator = narrator,
                onChangeFolder = pickFolder,
                onPlay = { onPlay(it, state.scan.lessons) },
                onPlayWords = { onPlayWords(it, state.scan.wordLessons) },
                onToggleWordDone = model::toggleDone,
                onOpenPlayer = onOpenPlayer,
                onOpenSettings = onOpenSettings,
                onToggleDone = model::toggleDone,
            )
        }
    }
}

@Composable
private fun LessonList(
    scan: LibraryScan,
    folderLabel: String,
    completed: Set<Int>,
    completedWords: Set<Int>,
    nowPlaying: LessonVersion?,
    narrator: Narrator,
    onChangeFolder: () -> Unit,
    onOpenPlayer: () -> Unit,
    onOpenSettings: () -> Unit,
    onPlay: (Lesson) -> Unit,
    onToggleDone: (Lesson) -> Unit,
    onPlayWords: (WordLesson) -> Unit,
    onToggleWordDone: (WordLesson) -> Unit,
) {
    // Open on Words while a Word lesson plays (or when there are only Word lessons), else on the
    // level of the first unfinished lesson.
    var levelIndex by remember {
        val firstOpen = scan.lessons.firstOrNull { it.number !in completed } ?: scan.lessons.firstOrNull()
        mutableIntStateOf(if (nowPlaying?.words == true || firstOpen == null) WORDS_TAB else firstOpen.level.ordinal)
    }
    val playingCourse = nowPlaying?.takeIf { !it.words }?.number
    val playingWords = nowPlaying?.takeIf { it.words }?.number

    Column(Modifier.fillMaxSize().padding(horizontal = 40.dp, vertical = 24.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("Pimsleur English", style = MaterialTheme.typography.headlineMedium)
                Text(
                    "${scan.lessons.size} of 90 lessons in $folderLabel · ${completed.count { n -> scan.lessons.any { it.number == n } }} completed" +
                        " · Long-press a lesson to mark it done",
                    style = MaterialTheme.typography.bodyLarge,
                    color = Ui6.colors.textSecondary,
                )
            }
            if (nowPlaying != null) {
                GlassButton(onClick = onOpenPlayer, modifier = Modifier.heightIn(min = 72.dp), blue = true) {
                    GlassLabel(if (playingWords != null) "▶  Words $playingWords" else "▶  Lesson $playingCourse")
                }
                Spacer(Modifier.widthIn(min = 16.dp))
            }
            GlassButton(onClick = onChangeFolder, modifier = Modifier.heightIn(min = 72.dp)) { GlassLabel("Change folder") }
            Spacer(Modifier.widthIn(min = 16.dp))
            GlassButton(onClick = onOpenSettings, modifier = Modifier.size(72.dp), shape = CircleShape, contentPadding = 0.dp) {
                Icon(PlayerIcons.Settings, contentDescription = "Settings", modifier = Modifier.size(40.dp))
            }
        }
        Spacer(Modifier.heightIn(min = 16.dp))
        Segmented(
            count = Level.entries.size + 1,
            selected = levelIndex,
            onSelect = { levelIndex = it },
            modifier = Modifier.fillMaxWidth().height(80.dp),
        ) { i ->
            val label = if (i == WORDS_TAB) {
                val done = scan.wordLessons.count { it.number in completedWords }
                "Words   $done/${scan.wordLessons.size}"
            } else {
                val l = Level.entries[i]
                val inLevel = scan.byLevel(l)
                val done = inLevel.count { it.number in completed }
                "${l.label}   $done/${inLevel.size}"
            }
            Text(label, style = MaterialTheme.typography.titleLarge, color = LocalContentColor.current)
        }
        if (levelIndex == WORDS_TAB) {
            WordLessonList(scan.wordLessons, completedWords, playingWords, onPlayWords, onToggleWordDone)
            return@Column
        }
        val level = Level.entries[levelIndex]
        val byNumber = scan.byLevel(level).associateBy { it.number }
        // With Uzbek chosen and Uzbek files in the folder, a lesson that has none plays in Russian: mark it.
        val markRussian = narrator == Narrator.Uzbek && scan.lessons.any { it.uzUri != null }
        LazyVerticalGrid(
            columns = GridCells.Adaptive(minSize = 150.dp),
            contentPadding = PaddingValues(vertical = 24.dp),
            horizontalArrangement = Arrangement.spacedBy(Ui6.Gap),
            verticalArrangement = Arrangement.spacedBy(Ui6.Gap),
            modifier = Modifier.fillMaxSize(),
        ) {
            items((level.first..level.last).toList(), key = { it }) { number ->
                LessonTile(
                    number = number,
                    lesson = byNumber[number],
                    done = number in completed,
                    playing = playingCourse == number,
                    russian = markRussian && byNumber[number]?.let { !it.playsUzbek(narrator) } == true,
                    onPlay = onPlay,
                    onToggleDone = onToggleDone,
                )
            }
        }
    }
}

/** The fourth segment after I · II · III. */
private val WORDS_TAB = Level.entries.size

/** Word lessons as rows, newest first: "12 · 1.5 Grammar 1", word count, length, ✓ when done. */
@Composable
private fun WordLessonList(
    lessons: List<WordLesson>,
    completed: Set<Int>,
    playing: Int?,
    onPlay: (WordLesson) -> Unit,
    onToggleDone: (WordLesson) -> Unit,
) {
    if (lessons.isEmpty()) {
        Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
            Text("No Word lessons yet", style = MaterialTheme.typography.titleLarge, color = Ui6.colors.textSecondary)
        }
        return
    }
    LazyColumn(
        contentPadding = PaddingValues(vertical = 24.dp),
        verticalArrangement = Arrangement.spacedBy(Ui6.Gap),
        modifier = Modifier.fillMaxSize(),
    ) {
        items(lessons, key = { it.number }) { lesson ->
            WordLessonRow(lesson, done = lesson.number in completed, playing = playing == lesson.number, onPlay, onToggleDone)
        }
    }
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun WordLessonRow(
    lesson: WordLesson,
    done: Boolean,
    playing: Boolean,
    onPlay: (WordLesson) -> Unit,
    onToggleDone: (WordLesson) -> Unit,
) {
    val t = Ui6.colors
    val shape = RoundedCornerShape(Ui6.Radius)
    val source = remember { MutableInteractionSource() }
    val pressed by source.collectIsPressedAsState()
    val fill by animateColorAsState(
        if (pressed) t.glassPressed else t.glass,
        Ui6.tween(if (pressed) Ui6.PRESS_IN_MS else Ui6.PRESS_OUT_MS),
        label = "row fill",
    )
    Row(
        Modifier
            .fillMaxWidth()
            .heightIn(min = 96.dp)
            .background(fill, shape)
            .border(if (playing) 3.dp else 0.dp, if (playing) t.blue else Color.Transparent, shape)
            .combinedClickable(
                interactionSource = source,
                indication = null,
                onClick = { onPlay(lesson) },
                onLongClick = { onToggleDone(lesson) },
            )
            .padding(horizontal = 28.dp, vertical = 16.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(24.dp),
    ) {
        Text(lesson.title, Modifier.weight(1f), fontSize = 30.sp, fontWeight = FontWeight.SemiBold, maxLines = 1)
        val state = when {
            playing -> "▶ playing · "
            done -> "done · "
            else -> ""
        }
        Text(
            "$state${lesson.words} words · ${formatTime(lesson.durationMs)}",
            style = MaterialTheme.typography.titleLarge,
            color = if (playing) t.text else t.textSecondary,
        )
        Text(
            "✓",
            fontSize = 32.sp,
            fontWeight = FontWeight.Bold,
            color = if (done) t.done else Color.Transparent,
        )
    }
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun LessonTile(
    number: Int,
    lesson: Lesson?,
    done: Boolean,
    playing: Boolean,
    russian: Boolean,
    onPlay: (Lesson) -> Unit,
    onToggleDone: (Lesson) -> Unit,
) {
    val t = Ui6.colors
    val shape = RoundedCornerShape(Ui6.Radius)
    val base = Modifier.aspectRatio(1.25f).fillMaxWidth()
    val source = remember { MutableInteractionSource() }
    val pressed by source.collectIsPressedAsState()
    val fill by animateColorAsState(
        if (pressed) t.glassPressed else t.glass,
        Ui6.tween(if (pressed) Ui6.PRESS_IN_MS else Ui6.PRESS_OUT_MS),
        label = "tile fill",
    )
    val tile = when {
        // Missing: no fill, a faint outline (spec §4).
        lesson == null -> base.border(2.dp, t.missingOutline, shape)
        else -> base
            .background(fill, shape)
            .border(if (playing) 3.dp else 0.dp, if (playing) t.blue else Color.Transparent, shape)
            .combinedClickable(
                interactionSource = source,
                indication = null,
                onClick = { onPlay(lesson) },
                onLongClick = { onToggleDone(lesson) },
            )
    }
    Box(tile.padding(12.dp)) {
        Text(
            number.toString(),
            modifier = Modifier.align(Alignment.Center),
            fontSize = 44.sp,
            fontWeight = FontWeight.SemiBold,
            color = if (lesson == null) t.textDisabled else t.text,
        )
        when {
            lesson == null -> Caption("missing", Modifier.align(Alignment.BottomCenter), t.textDisabled)
            playing -> Caption("▶ playing", Modifier.align(Alignment.BottomCenter), t.text)
            done -> Caption("done", Modifier.align(Alignment.BottomCenter), t.textSecondary)
        }
        if (russian) Caption("RU", Modifier.align(Alignment.TopStart), t.textSecondary)
        if (done) {
            Text("✓", Modifier.align(Alignment.TopEnd), fontSize = 32.sp, fontWeight = FontWeight.Bold, color = t.done)
        }
    }
}

@Composable
private fun Caption(text: String, modifier: Modifier, color: Color) {
    Text(text, modifier, style = MaterialTheme.typography.bodyLarge, color = color)
}

@Composable
private fun Message(
    title: String,
    body: String,
    action: String,
    onAction: () -> Unit,
    secondary: String? = null,
    onSecondary: () -> Unit = {},
    error: String? = null,
) {
    Box(Modifier.fillMaxSize().padding(48.dp), contentAlignment = Alignment.Center) {
        Column(
            Modifier.widthIn(max = 900.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(24.dp),
        ) {
            Text(title, style = MaterialTheme.typography.headlineMedium, textAlign = TextAlign.Center)
            Text(body, style = MaterialTheme.typography.bodyLarge, color = Ui6.colors.textSecondary, textAlign = TextAlign.Center)
            // Errors read white with a warning sign: red is hard to read on glass (spec §4).
            error?.let { Text("⚠  $it", style = MaterialTheme.typography.bodyLarge, color = Ui6.colors.text, textAlign = TextAlign.Center) }
            Row(horizontalArrangement = Arrangement.spacedBy(24.dp)) {
                GlassButton(onClick = onAction, modifier = Modifier.heightIn(min = 80.dp).widthIn(min = 280.dp), blue = true) {
                    GlassLabel(action)
                }
                if (secondary != null) {
                    GlassButton(onClick = onSecondary, modifier = Modifier.heightIn(min = 80.dp).widthIn(min = 280.dp)) {
                        GlassLabel(secondary)
                    }
                }
            }
        }
    }
}

