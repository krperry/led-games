package io.github.krperry.ledgames

import android.content.Intent
import com.chaquo.python.PyObject

/** The menu of all games. */
class MenuActivity : GameScreen() {
    override fun play(runner: PyObject, root: String, data: String) =
        runner.callAttr("run_menu", host, root, data).toInt()

    override fun ended(result: Int) = finishAndRemoveTask()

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
