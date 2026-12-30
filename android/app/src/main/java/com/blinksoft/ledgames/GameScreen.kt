package com.blinksoft.ledgames

import android.app.Activity
import android.content.Intent
import android.media.AudioManager
import android.os.Build
import android.os.Bundle
import android.os.Process
import android.view.KeyEvent
import android.view.MotionEvent
import android.view.View
import android.view.WindowInsets
import android.view.WindowInsetsController
import android.widget.FrameLayout
import android.window.OnBackInvokedDispatcher
import com.chaquo.python.PyObject
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import java.io.File
import java.util.zip.ZipInputStream

/** What the menu and the games have in common: a full screen, and a thread
 *  that runs Python. */
abstract class GameScreen : Activity() {
    protected lateinit var host: Host
    private val name = TouchHelper.name()
    private var away = false             // the phone was closed, or another app
    protected var gameOpen = false       // over this screen

    /** Runs until the menu or the game ends. Gives 0 if all went well. */
    abstract fun play(runner: PyObject, root: String, data: String): Int

    /** After play() has ended. */
    abstract fun ended(result: Int)

    /** Where the games that this screen starts are played. */
    protected open val stage: Class<out GameScreen>? = null

    fun startGame(folder: String, card: String) {
        gameOpen = true
        @Suppress("DEPRECATION")
        startActivityForResult(Intent(this, stage!!)
            .putExtra("folder", folder).putExtra("card", card), 1)
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(request: Int, result: Int, data: Intent?) {
        // Anything else means that the game broke off.
        gameOpen = false
        host.result = if (result == RESULT_OK) 0 else 1
        host.send("N")                   // wakes up the menu
    }

    override fun onCreate(saved: Bundle?) {
        super.onCreate(saved)
        volumeControlStream = AudioManager.STREAM_MUSIC
        host = Host(this)
        val frame = FrameLayout(this)
        frame.addView(host.view)
        makeRoom(frame)
        setContentView(frame)
        host.view.requestFocus()
        fillScreen()
        if (Build.VERSION.SDK_INT >= 33)
            onBackInvokedDispatcher.registerOnBackInvokedCallback(
                OnBackInvokedDispatcher.PRIORITY_DEFAULT) { host.send("B") }
        // A big stack: Python goes deep in some places.
        Thread(null, ::work, "python", 16L * 1024 * 1024).start()
    }

    private fun work() {
        var result = 1
        try {
            val root = unpack()
            if (!Python.isStarted())
                Python.start(AndroidPlatform(applicationContext))
            result = play(Python.getInstance().getModule("ledphone.runner"),
                root.path, File(filesDir, "scores").path)
        } catch (problem: Throwable) {
            android.util.Log.e("LEDGames", "stopped", problem)
        }
        runOnUiThread { ended(result) }
    }

    /** The games are in one zip. Take it apart once for each version. */
    private fun unpack(): File {
        val version = assets.open("games.version").reader().use { it.readText() }
        val target = File(filesDir, "games")
        val mark = File(target, "version")
        if (mark.exists() && mark.readText() == version) return target
        target.deleteRecursively()
        ZipInputStream(assets.open("games.zip").buffered()).use { zip ->
            while (true) {
                val entry = zip.nextEntry ?: break
                val file = File(target, entry.name)
                check(file.canonicalPath.startsWith(target.canonicalPath))
                file.parentFile!!.mkdirs()
                file.outputStream().use { zip.copyTo(it) }
            }
        }
        mark.writeText(version)
        return target
    }

    // ---- the window ------------------------------------------------------
    /** Only the status bar goes away. If the navigation bar went too, Android
     *  would show a box about it that a blind player cannot find. */
    private fun fillScreen() {
        if (Build.VERSION.SDK_INT >= 30) {
            @Suppress("DEPRECATION")
            window.setDecorFitsSystemWindows(false)
            window.insetsController?.apply {
                hide(WindowInsets.Type.statusBars())
                systemBarsBehavior = WindowInsetsController
                    .BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
            }
        } else {
            @Suppress("DEPRECATION")
            window.decorView.systemUiVisibility =
                View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY or
                View.SYSTEM_UI_FLAG_FULLSCREEN
        }
    }

    /** The picture and the gestures stay beside Android's three buttons. */
    private fun makeRoom(frame: View) {
        if (Build.VERSION.SDK_INT < 30) return
        frame.setOnApplyWindowInsetsListener { _, insets ->
            val bar = insets.getInsets(WindowInsets.Type.tappableElement()
                and WindowInsets.Type.statusBars().inv())
            val buttons = insets.getInsets(WindowInsets.Type.navigationBars())
            if (bar.left + bar.right + bar.bottom > 0) frame.setPadding(
                buttons.left, 0, buttons.right, buttons.bottom)
            else frame.setPadding(0, 0, 0, 0)
            insets
        }
    }

    override fun onWindowFocusChanged(focus: Boolean) {
        super.onWindowFocusChanged(focus)
        TouchHelper.tell(this, name, focus)
        if (focus) fillScreen() else {
            host.pads.forget()
            host.send("F")
        }
    }

    override fun onStart() {
        super.onStart()
        host.sleep(false)
        if (away && !gameOpen) host.send("W")
        away = false
    }

    override fun onStop() {
        super.onStop()
        away = true
        if (!isFinishing) {
            host.send("F")
            host.sleep(true)
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        host.close()
        // Python keeps its modules, so the next start needs a new process.
        if (isFinishing) Process.killProcess(Process.myPid())
    }

    // ---- keys ------------------------------------------------------------
    override fun dispatchKeyEvent(event: KeyEvent): Boolean =
        host.pads.key(event) || host.view.key(event)
            || super.dispatchKeyEvent(event)

    override fun dispatchGenericMotionEvent(event: MotionEvent): Boolean =
        host.pads.motion(event) || super.dispatchGenericMotionEvent(event)

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() = host.send("B")
}
