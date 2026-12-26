package com.blinksoft.ledgames

import android.content.Intent
import android.content.pm.ActivityInfo
import android.os.Bundle
import android.os.SystemClock
import android.provider.Settings
import android.view.Surface
import com.chaquo.python.PyObject

/** The menu of all games. */
class MenuActivity : GameScreen() {
    private var before: Int? = null      // how the screen was locked

    override fun onCreate(saved: Bundle?) {
        super.onCreate(saved)
        before = lockedAt()
    }

    override fun play(runner: PyObject, root: String, data: String) =
        runner.callAttr("run_menu", host, root, data).toInt()

    override fun ended(result: Int) = turnBack()

    // ---- the way the phone was turned --------------------------------------
    /** The rotation the player locked, or null if the screen turns freely. */
    private fun lockedAt(): Int? {
        fun setting(name: String, usual: Int) =
            Settings.System.getInt(contentResolver, name, usual)
        return if (setting(Settings.System.ACCELEROMETER_ROTATION, 1) == 1)
            null
        else setting(Settings.System.USER_ROTATION, Surface.ROTATION_0)
    }

    /** With the rotation locked, some phones stay sideways after the app. So
     *  turn the screen upright first, if it was, and close after that. */
    private fun turnBack() {
        val upright = before == Surface.ROTATION_0
        if (!upright || turned()) return finishAndRemoveTask()
        requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_PORTRAIT
        closeWhenTurned(SystemClock.uptimeMillis() + 1500)
    }

    private fun turned() =
        host.view.display?.rotation == Surface.ROTATION_0

    private fun closeWhenTurned(latest: Long) {
        // Android needs a moment more to lock the screen the new way.
        if (turned() || SystemClock.uptimeMillis() > latest)
            host.view.postDelayed({ finishAndRemoveTask() }, 300)
        else host.view.postDelayed({ closeWhenTurned(latest) }, 50)
    }

    override fun startGame(folder: String) {
        gameOpen = true
        @Suppress("DEPRECATION")
        startActivityForResult(Intent(this, GameActivity::class.java)
            .putExtra("folder", folder), 1)
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(request: Int, result: Int, data: Intent?) {
        // Anything else means that the game broke off.
        gameOpen = false
        host.result = if (result == RESULT_OK) 0 else 1
        host.send("N")                   // wakes up the menu
    }
}
