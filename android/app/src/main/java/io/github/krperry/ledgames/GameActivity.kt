package io.github.krperry.ledgames

import com.chaquo.python.PyObject

/** One game, in a process of its own. */
class GameActivity : GameScreen() {
    override fun play(runner: PyObject, root: String, data: String) =
        runner.callAttr("run_game", host, root, data,
            intent.getStringExtra("folder")).toInt()

    override fun ended(result: Int) {
        setResult(if (result == 0) RESULT_OK else RESULT_FIRST_USER)
        finish()
    }
}
