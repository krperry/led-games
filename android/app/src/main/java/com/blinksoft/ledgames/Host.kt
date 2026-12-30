package com.blinksoft.ledgames

import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.VibrationEffect
import android.os.Vibrator
import java.util.concurrent.locks.ReentrantLock
import kotlin.concurrent.withLock

/** What the Python side may ask of the phone. phone.py calls it host. */
class Host(private val screen: GameScreen) {
    private val events = StringBuilder()
    private val lock = ReentrantLock()
    private val changed = lock.newCondition()
    private var asleep = false

    val view = GameView(screen, ::send)
    private val holding = Holding(view)
    private val artist = Artist(view::show)
    private val mixer = Mixer(screen)
    private val speech = Speech(screen)
    val pads = Pads(screen, ::send)
    @Volatile var result = -1            // of the game that was started

    // ---- events ----------------------------------------------------------
    fun send(event: String) = lock.withLock {
        events.append(event).append('\n')
        changed.signalAll()
    }

    fun take(): String = lock.withLock {
        val found = events.toString()
        events.setLength(0)
        found
    }

    /** Wait for something to happen, but not longer than this. */
    fun rest(milliseconds: Int) = lock.withLock {
        if (events.isEmpty()) changed.awaitNanos(milliseconds * 1_000_000L)
        // Nobody sees or hears the app: do not use the battery. The game has
        // had its chance to stop, as this comes some time after "F".
        while (asleep && events.isEmpty()) changed.await()
    }

    /** The app has left the screen, or come back. */
    fun sleep(on: Boolean) {
        mixer.pause(on)
        holding.watch(!on)
        lock.withLock {
            asleep = on
            changed.signalAll()
        }
    }

    // ---- the picture -----------------------------------------------------
    fun draw(commands: ByteArray, words: String) =
        artist.draw(commands, words)
    fun measure(size: Int, bold: Boolean, text: String) =
        artist.measure(size, bold, text)
    fun lineHeight(size: Int, bold: Boolean) = artist.lineHeight(size, bold)
    fun showKeys(json: String) = view.showKeys(json)

    // ---- sound -----------------------------------------------------------
    fun openSound() = mixer.open()
    fun newSound(data: ByteArray) = mixer.make(data)
    fun freeSound(number: Int) = mixer.free(number)
    fun play(channel: Int, number: Int, loops: Int, left: Float,
             right: Float) = mixer.play(channel, number, loops, left, right)
    fun stop(channel: Int) = mixer.stop(channel)
    fun setVolume(channel: Int, left: Float, right: Float) =
        mixer.volume(channel, left, right)
    fun busy(channel: Int) = mixer.busy(channel)

    // ---- speech ----------------------------------------------------------
    fun say(text: String, interrupt: Boolean) = speech.say(text, interrupt)
    fun hush() = speech.hush()
    fun speaking() = speech.speaking()
    fun talkBackOn() = speech.readerOn()
    fun talkBackInTheWay() = speech.readerInTheWay()
    fun usesReader() = speech.usesReader()
    fun voices() = speech.voices()
    fun usualSpeed() = speech.usualSpeed()
    fun setVoice(name: String, speed: Float) = speech.use(name, speed)

    // ---- the rest --------------------------------------------------------
    fun vibrate() {
        val motor = screen.getSystemService(Vibrator::class.java)
        if (Build.VERSION.SDK_INT >= 29) motor.vibrate(
            VibrationEffect.createPredefined(VibrationEffect.EFFECT_TICK))
        else motor.vibrate(VibrationEffect.createOneShot(12, 120))
    }

    /** Shake a controller. False if it cannot. */
    fun rumble(pad: Int, low: Float, high: Float, milliseconds: Int) =
        pads.rumble(pad, low, high, milliseconds)

    /** "up", or "left" or "right" if the phone is held upright. */
    fun upIs() = holding.up()

    /** card is the game to play at the Card Table, or empty. */
    fun startGame(folder: String, card: String) {
        result = -1
        screen.runOnUiThread { screen.startGame(folder, card) }
    }

    /** False if there is no email app. */
    fun openMail(address: String): Boolean = try {
        screen.startActivity(Intent(Intent.ACTION_SENDTO,
            Uri.parse("mailto:$address"))
            .putExtra(Intent.EXTRA_SUBJECT, "LED Games for Android"))
        true
    } catch (_: ActivityNotFoundException) { false }

    fun gameResult() = result

    fun close() {
        pads.close()
        holding.watch(false)
        mixer.close()
        speech.close()
    }
}
