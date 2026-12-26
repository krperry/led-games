package io.github.krperry.ledgames

import android.accessibilityservice.AccessibilityServiceInfo
import android.content.Context
import android.content.pm.ApplicationInfo
import android.media.AudioAttributes
import android.os.Bundle
import android.provider.Settings
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.util.Log
import android.view.accessibility.AccessibilityManager
import java.util.Locale

/** Speaks with the engine, voice and speed of Android's settings, until the
 *  player chooses another voice or speed. */
class Speech(private val context: Context) {
    private val manager =
        context.getSystemService(AccessibilityManager::class.java)
    private val memory =
        context.getSharedPreferences("phone", Context.MODE_PRIVATE)
    private val testing = context.applicationInfo.flags and
        ApplicationInfo.FLAG_DEBUGGABLE != 0     // then speech is logged
    private var ready = false
    private var waiting: String? = null
    private var number = 0
    @Volatile private var talking = ""

    private val voice: TextToSpeech = TextToSpeech(context.applicationContext) {
        synchronized(this) {
            ready = it == TextToSpeech.SUCCESS
            if (ready) prepare()
            waiting?.let { text -> speak(text, true) }
            waiting = null
        }
    }

    private fun prepare() {
        apply()
        voice.setAudioAttributes(AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_GAME)
            .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
        voice.setOnUtteranceProgressListener(
            object : UtteranceProgressListener() {
                override fun onStart(id: String) {}
                override fun onDone(id: String) = done(id)
                override fun onStop(id: String, interrupted: Boolean) =
                    done(id)
                @Deprecated("Deprecated in Java")
                override fun onError(id: String) = done(id)
                private fun done(id: String) {
                    if (id == talking) talking = ""
                }
            })
    }

    /** Is TalkBack on, so that it takes the touches for itself? */
    fun readerOn(): Boolean {
        val on = manager.isEnabled && manager.isTouchExplorationEnabled
        if (on && !memory.getBoolean("reader", false))
            memory.edit().putBoolean("reader", true).apply()
        return on
    }

    /** Does TalkBack keep the touches, as our touch helper is off? */
    fun readerInTheWay(): Boolean = readerOn() &&
        manager.getEnabledAccessibilityServiceList(
            AccessibilityServiceInfo.FEEDBACK_ALL_MASK).none {
            it.resolveInfo.serviceInfo.packageName == context.packageName }

    // ---- our own voice ---------------------------------------------------
    private var wanted = ""
    private var named = false            // did we ask for a certain voice?
    private var speed = 0f               // 0: as in Android's settings

    @Synchronized
    fun use(name: String, times: Float) {
        wanted = name
        speed = times
        if (ready) apply()
    }

    /** The speed in Android's settings: 1 is normal. */
    fun usualSpeed(): Float = try {
        Settings.Secure.getInt(context.contentResolver,
            Settings.Secure.TTS_DEFAULT_RATE, 100) / 100f
    } catch (_: SecurityException) { 1f }

    private fun apply() {
        voice.setSpeechRate(if (speed > 0) speed else usualSpeed())
        val found = if (wanted == "") null
            else voice.voices?.find { it.name == wanted }
        // The engine picks its own voice, as for TalkBack, if we name none.
        // Its "default voice" by name can be another one.
        if (found != null) voice.voice = found
        else if (named) voice.language = Locale.getDefault()
        named = found != null
        if (testing) Log.i("LEDGames", "speech: ${voice.defaultEngine}, "
            + "${voice.voice?.name}, ${if (speed > 0) speed else usualSpeed()}")
    }

    /** The voices on this phone for its language: a name for the computer, a
     *  tab, and one for people. The own country comes first. */
    @Synchronized
    fun voices(): String {
        if (!ready) return ""
        val home = Locale.getDefault()
        val counts = mutableMapOf<String, Int>()
        return (voice.voices ?: emptySet()).filter {
            it.locale.language == home.language
                && !it.isNetworkConnectionRequired
                && !it.name.endsWith("-language")
                && it.features?.contains(
                    TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED) != true
        }.sortedWith(compareBy({ it.locale.country != home.country },
            { it.locale.displayCountry }, { it.name })).joinToString("\n") {
            val country = it.locale.displayCountry
            val n = counts.merge(country, 1, Int::plus)
            "${it.name}\t$country, voice $n"
        }
    }

    /** Was TalkBack ever on? Then this player needs the menus spoken. */
    fun usesReader(): Boolean = readerOn() || memory.getBoolean("reader", false)

    @Synchronized
    fun say(text: String, interrupt: Boolean) {
        if (text.isBlank()) return
        if (testing) Log.i("LEDGames", "say: $text")
        if (ready) speak(text, interrupt)
        else waiting = text
    }

    private fun speak(text: String, interrupt: Boolean) {
        val id = "${++number}"
        talking = id
        voice.speak(text, if (interrupt) TextToSpeech.QUEUE_FLUSH
            else TextToSpeech.QUEUE_ADD, Bundle(), id)
    }

    @Synchronized
    fun hush() {
        waiting = null
        talking = ""
        if (ready) voice.stop()
    }

    fun speaking(): Boolean = talking != ""

    fun close() {
        voice.shutdown()
    }
}
