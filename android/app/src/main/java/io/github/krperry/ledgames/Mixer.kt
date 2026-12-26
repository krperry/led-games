package io.github.krperry.ledgames

import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioManager
import android.media.AudioTrack
import android.os.Process
import java.nio.ByteBuffer
import java.nio.ByteOrder

/** Plays the sounds of a game, many at once and with as little delay as the
 *  phone allows. Sounds are 16-bit stereo at 44100. */
class Mixer(private val context: Context) {
    private class Voice {
        var data: ShortArray? = null
        var place = 0.0
        var loops = 0
        var left = 1f
        var right = 1f
    }

    private val sounds = HashMap<Int, ShortArray>()
    private var next = 1
    private val voices = Array(64) { Voice() }
    private val lock = Any()
    @Volatile private var thread: Thread? = null
    @Volatile private var paused = false

    fun open(): Boolean {
        if (thread != null) return true
        val track = try { makeTrack() } catch (e: Exception) { return false }
        if (track.state != AudioTrack.STATE_INITIALIZED) return false
        thread = Thread({ run(track) }, "mixer").apply { start() }
        return true
    }

    private var rate = 48000
    private var burst = 192

    private fun makeTrack(): AudioTrack {
        val manager = context.getSystemService(AudioManager::class.java)
        rate = manager.getProperty(AudioManager.PROPERTY_OUTPUT_SAMPLE_RATE)
            ?.toIntOrNull() ?: 48000
        burst = (manager.getProperty(
            AudioManager.PROPERTY_OUTPUT_FRAMES_PER_BUFFER)?.toIntOrNull()
            ?: 192).coerceIn(48, 1024)
        val track = AudioTrack.Builder()
            .setAudioAttributes(AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_GAME)
                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                .build())
            .setAudioFormat(AudioFormat.Builder()
                .setSampleRate(rate)
                .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                .setChannelMask(AudioFormat.CHANNEL_OUT_STEREO).build())
            .setPerformanceMode(AudioTrack.PERFORMANCE_MODE_LOW_LATENCY)
            .setTransferMode(AudioTrack.MODE_STREAM)
            .setBufferSizeInBytes(AudioTrack.getMinBufferSize(rate,
                AudioFormat.CHANNEL_OUT_STEREO,
                AudioFormat.ENCODING_PCM_16BIT))
            .build()
        track.setBufferSizeInFrames(burst * 2)
        return track
    }

    private fun run(first: AudioTrack) {
        Process.setThreadPriority(Process.THREAD_PRIORITY_URGENT_AUDIO)
        var track = first
        val mix = FloatArray(burst * 2)
        val out = ShortArray(burst * 2)
        var gaps = 0
        track.play()
        while (thread === Thread.currentThread()) {
            if (paused) {
                track.pause()
                while (paused && thread != null) Thread.sleep(20)
                track.play()
            }
            mix.fill(0f)
            synchronized(lock) { voices.forEach { add(it, mix) } }
            for (i in mix.indices)
                out[i] = mix[i].coerceIn(-32768f, 32767f).toInt().toShort()
            if (track.write(out, 0, out.size) < 0) {
                // The headphones went away, or something like that.
                track.release()
                Thread.sleep(100)
                track = try { makeTrack() } catch (e: Exception) { continue }
                track.play()
                gaps = 0
            }
            // A phone that cannot keep up gets a little more time.
            val now = track.underrunCount
            if (now > gaps) {
                gaps = now
                val size = track.bufferSizeInFrames
                if (size < burst * 8) track.setBufferSizeInFrames(size + burst)
            }
        }
        track.release()
    }

    /** Adds the next piece of one sound, brought to the rate of the phone. */
    private fun add(voice: Voice, mix: FloatArray) {
        val data = voice.data ?: return
        val frames = data.size / 2
        val step = 44100.0 / rate
        var place = voice.place
        for (i in 0 until mix.size / 2) {
            while (place >= frames) {
                if (voice.loops == 0 || frames == 0) {
                    voice.data = null
                    return
                }
                if (voice.loops > 0) voice.loops--
                place -= frames
            }
            val at = place.toInt()
            val after = if (at + 1 < frames) at + 1
                else if (voice.loops != 0) 0 else at
            val part = (place - at).toFloat()
            mix[i * 2] += voice.left * (data[at * 2] * (1 - part)
                + data[after * 2] * part)
            mix[i * 2 + 1] += voice.right * (data[at * 2 + 1] * (1 - part)
                + data[after * 2 + 1] * part)
            place += step
        }
        voice.place = place
    }

    fun make(bytes: ByteArray): Int {
        val data = ShortArray(bytes.size / 2)
        ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN).asShortBuffer()
            .get(data)
        synchronized(lock) {
            sounds[next] = data
            return next++
        }
    }

    fun free(number: Int) { synchronized(lock) { sounds.remove(number) } }

    fun play(channel: Int, number: Int, loops: Int, left: Float,
             right: Float) = synchronized(lock) {
        val voice = voices[channel]
        voice.data = sounds[number]
        voice.place = 0.0
        voice.loops = loops
        voice.left = left
        voice.right = right
    }

    fun stop(channel: Int) = synchronized(lock) {
        voices[channel].data = null
    }

    fun volume(channel: Int, left: Float, right: Float) = synchronized(lock) {
        voices[channel].left = left
        voices[channel].right = right
    }

    fun busy(channel: Int): Boolean = synchronized(lock) {
        voices[channel].data != null
    }

    fun pause(on: Boolean) { paused = on }

    fun close() { thread = null }
}
